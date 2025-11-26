"""TCP server implementation supporting multiple concurrent clients."""
from __future__ import annotations

import json
import socket
import threading
import uuid
from typing import Callable, Dict, List, Optional, Tuple

from .exceptions import (
    CommunicationError,
    ConnectionClosedError,
    ServerAlreadyRunningError,
    ServerNotRunningError,
)
from .message_router import MessageRouter
from .shared_types import ClientID, ClientInfo, MessagePayload

ClientAddress = Tuple[str, int]
ClientConnectedCallback = Callable[[ClientID, ClientAddress], None]
ClientDisconnectedCallback = Callable[[ClientID], None]
MessageCallback = Callable[[ClientID, MessagePayload], None]


class Server:
    """Multi-client TCP server with per-client receive threads."""

    def __init__(self, host: str, port: int, backlog: int = 5) -> None:
        self.host = host
        self.port = port
        self.backlog = max(1, backlog)

        # Public callbacks assignable by consumers
        self.on_client_connected: Optional[ClientConnectedCallback] = None
        self.on_message_received: Optional[MessageCallback] = None
        self.on_client_disconnected: Optional[ClientDisconnectedCallback] = None

        # Internal state
        self._server_socket: Optional[socket.socket] = None
        self._accept_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._router = MessageRouter()
        self._client_addresses: Dict[ClientID, ClientAddress] = {}
        self._client_nicknames: Dict[ClientID, str] = {}
        self._client_nickname_lock = threading.Lock()
        self._addr_lock = threading.Lock()

    # ------------------------------------------------------------------
    # Lifecycle management
    # ------------------------------------------------------------------
    def start(self) -> None:
        """Start listening for incoming client connections."""
        if self._server_socket is not None:
            raise ServerAlreadyRunningError("Server already running")

        self._stop_event.clear()
        self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server_socket.bind((self.host, self.port))
        self._server_socket.listen(self.backlog)

        self._accept_thread = threading.Thread(
            target=self._accept_loop,
            name="ServerAcceptThread",
            daemon=True,
        )
        self._accept_thread.start()

    def stop(self) -> None:
        """Stop the server, close sockets, and terminate helper threads."""
        self._stop_event.set()

        if self._server_socket is not None:
            try:
                self._server_socket.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            finally:
                self._server_socket.close()
            self._server_socket = None

        # Proactively disconnect all clients
        for client_id in self._router.list_clients():
            self._handle_client_disconnection(client_id)

        if self._accept_thread and self._accept_thread.is_alive():
            self._accept_thread.join(timeout=1)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def send_to(self, client_id: ClientID, msg: MessagePayload) -> None:
        """Send *msg* to a specific client."""

        if self._server_socket is None:
            raise ServerNotRunningError("Server is not running")

        payload = self._serialize_message(msg)
        try:
            self._router.send_to(client_id, payload)
        except ConnectionClosedError:
            self._handle_client_disconnection(client_id)
            raise

    def broadcast(self, msg: MessagePayload) -> List[ClientID]:
        """Broadcast *msg* to every connected client.

        Returns:
            A list of client ids that failed to receive the payload.
        """

        if self._server_socket is None:
            raise ServerNotRunningError("Server is not running")

        payload = self._serialize_message(msg)
        failures = self._router.broadcast(payload)
        for client_id in failures:
            self._handle_client_disconnection(client_id)
        return failures

    def send(self, msg: MessagePayload) -> None:
        """Backward compatible helper that targets a single connected client."""

        if self._server_socket is None:
            raise ServerNotRunningError("Server is not running")

        clients = self.get_clients()
        if not clients:
            raise ConnectionClosedError("No clients connected")
        if len(clients) > 1:
            raise CommunicationError(
                "Multiple clients connected; use send_to(client_id, msg) instead."
            )
        self.send_to(clients[0], msg)

    def get_clients(self) -> List[ClientID]:
        """Return the current set of connected client identifiers."""

        return self._router.list_clients()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _accept_loop(self) -> None:
        assert self._server_socket is not None
        self._server_socket.settimeout(0.5)
        while not self._stop_event.is_set():
            try:
                client_sock, client_addr = self._server_socket.accept()
            except socket.timeout:
                continue
            except OSError:
                break

            client_id = self._generate_client_id(client_addr)

            recv_thread = threading.Thread(
                target=self._client_recv_loop,
                name="ServerRecvThread",
                args=(client_id, client_sock),
                daemon=True,
            )

            self._router.register_client(client_id, client_sock, recv_thread)
            with self._addr_lock:
                self._client_addresses[client_id] = client_addr
            with self._client_nickname_lock:
                self._client_nicknames.setdefault(client_id, client_id)

            if self.on_client_connected:
                self._safe_invoke(self.on_client_connected, client_id, client_addr)

            recv_thread.start()
            self._broadcast_client_list()

    def _client_recv_loop(self, client_id: ClientID, client_sock: socket.socket) -> None:
        while not self._stop_event.is_set():
            try:
                data = client_sock.recv(4096)
                if not data:
                    break
                raw_message = data.decode("utf-8", errors="replace")
                payload = self._decode_message(raw_message)
                if self.on_message_received:
                    self._safe_invoke(self.on_message_received, client_id, payload)
                self._forward_from_client(client_id, payload)
            except OSError:
                break

        self._handle_client_disconnection(client_id)

    def _handle_client_disconnection(self, client_id: ClientID) -> None:
        record = self._router.remove_client(client_id)
        if record is None:
            return

        try:
            record.socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        finally:
            record.socket.close()

        with self._addr_lock:
            self._client_addresses.pop(client_id, None)
        with self._client_nickname_lock:
            self._client_nicknames.pop(client_id, None)

        if self.on_client_disconnected:
            self._safe_invoke(self.on_client_disconnected, client_id)

        self._broadcast_client_list()

    # Utility helpers ---------------------------------------------------
    @staticmethod
    def _serialize_message(msg: MessagePayload) -> str:
        if isinstance(msg, str):
            return msg
        return json.dumps(msg, separators=(",", ":"), ensure_ascii=False)

    @staticmethod
    def _decode_message(raw: str) -> MessagePayload:
        raw = raw.strip()
        if not raw:
            return ""
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return raw
        return parsed if isinstance(parsed, dict) else raw

    @staticmethod
    def _safe_invoke(callback: Callable, *args) -> None:
        try:
            callback(*args)
        except Exception:
            pass

    @staticmethod
    def _generate_client_id(addr: ClientAddress) -> ClientID:
        host, port = addr
        random_suffix = uuid.uuid4().hex[:8]
        return f"{host.replace('.', '-')}-{port}-{random_suffix}"

    def _forward_from_client(self, sender_id: ClientID, payload: MessagePayload) -> None:
        if not isinstance(payload, dict):
            return
        has_meta = isinstance(payload.get("meta"), dict)

        if payload.get("type") == "nickname_update" and has_meta:
            self._handle_nickname_update(sender_id, payload)
            return

        if not has_meta:
            return
        meta = payload["meta"]
        target_value = meta.get("target")
        target: Optional[ClientID] = target_value if isinstance(target_value, str) else None
        broadcast = bool(meta.get("broadcast", False)) or not target

        # Annotate sender for receivers, include nickname
        with self._client_nickname_lock:
            sender_nickname = self._client_nicknames.get(sender_id, sender_id)

        enriched = dict(payload)
        enriched_meta = dict(meta)
        enriched_meta["sender"] = sender_id
        enriched_meta["sender_nickname"] = sender_nickname
        enriched["meta"] = enriched_meta

        try:
            if broadcast:
                self.broadcast(enriched)
            elif target:
                self.send_to(target, enriched)
        except ConnectionClosedError:
            if target:
                self._handle_client_disconnection(target)
        except Exception:
            # Routing errors should not crash server threads
            pass

    def _handle_nickname_update(self, sender_id: ClientID, payload: MessagePayload) -> None:
        meta_obj = payload["meta"] if isinstance(payload, dict) and isinstance(payload.get("meta"), dict) else {}
        meta = meta_obj if isinstance(meta_obj, dict) else {}
        desired_target = meta.get("target")
        new_nickname = payload.get("payload") if isinstance(payload, dict) else None
        if not isinstance(new_nickname, str) or not new_nickname.strip():
            return

        target_id = sender_id
        if isinstance(desired_target, str):
            # Allow server mode controllers to update arbitrary clients
            target_id = desired_target

        with self._client_nickname_lock:
            if target_id in self._client_nicknames:
                self._client_nicknames[target_id] = new_nickname.strip()

        self._broadcast_client_list()

    def _broadcast_client_list(self) -> None:
        payload = {
            "type": "client_list",
            "payload": {
                "clients": self._build_client_info_list(),
            },
        }
        try:
            self.broadcast(payload)
        except Exception:
            # Silently ignore broadcast failures for system updates
            pass

    def _build_client_info_list(self) -> List[ClientInfo]:
        with self._client_nickname_lock:
            nicknames = dict(self._client_nicknames)
        return [
            {"client_id": client_id, "nickname": nicknames.get(client_id, client_id)}
            for client_id in self.get_clients()
        ]
