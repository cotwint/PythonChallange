"""Thread-safe communication service bridging server/client and UI layers."""
from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Callable, Optional, cast

from .client import Client
from .exceptions import CommunicationError, ConnectionClosedError, ServerNotRunningError
from .server import Server
from .shared_types import ClientID, ClientInfo, MessagePayload


@dataclass
class ServiceCallbacks:
    """Bundle of callbacks used to notify the UI layer."""

    on_message: Callable[[str, MessagePayload], None]
    on_status: Callable[[str], None]
    on_error: Callable[[str], None]


class CommunicationService:
    """Manage server/client lifecycle in a thread-safe manner for UI use."""

    def __init__(self, callbacks: ServiceCallbacks) -> None:
        self._callbacks = callbacks
        self._lock = threading.RLock()
        self._server: Optional[Server] = None
        self._client: Optional[Client] = None
        self._nickname: str = ""
        self._client_list: list[ClientInfo] = []

    # ------------------------------------------------------------------
    # Lifecycle management
    # ------------------------------------------------------------------
    def start_server(self, host: str, port: int) -> None:
        with self._lock:
            self.stop()
            self._server = Server(host, port, backlog=10)
            server = self._server

        server.on_client_connected = self._handle_client_connected
        server.on_client_disconnected = self._handle_client_disconnected
        server.on_message_received = self._handle_server_message

        server.start()
        self._callbacks.on_status(f"Server listening on {host}:{port}")
        self._nickname = "服务器"

    def start_client(self, host: str, port: int) -> None:
        with self._lock:
            self.stop()
            self._client = Client(host, port)
            client = self._client

        client.on_message_received = self._handle_client_message
        client.on_disconnected = lambda: self._callbacks.on_status("Client disconnected")

        client.connect()
        self._nickname = ""
        self._callbacks.on_status(f"Connected to {host}:{port}")
        self._callbacks.on_status("客户端模式下：发送到服务器，由服务器再分发")

    def stop(self) -> None:
        with self._lock:
            if self._server is not None:
                self._server.stop()
                self._server = None
            if self._client is not None:
                self._client.disconnect()
                self._client = None

    # ------------------------------------------------------------------
    # Messaging APIs
    # ------------------------------------------------------------------
    def send(self, target: Optional[ClientID], payload: MessagePayload, *, broadcast: bool = False) -> None:
        with self._lock:
            if self._server is not None:
                if broadcast:
                    self._server.broadcast(payload)
                    return
                if target is None:
                    raise CommunicationError("Target client_id required unless broadcasting")
                self._server.send_to(target, payload)
                return
            if self._client is not None:
                self._client.send(payload)
                return
            raise ServerNotRunningError("No active server or client session")

    def update_nickname(self, nickname: str, target: Optional[ClientID] = None) -> None:
        nickname = nickname.strip()
        if not nickname:
            raise CommunicationError("昵称不能为空")

        message: MessagePayload = {
            "type": "nickname_update",
            "payload": nickname,
            "meta": {
                "target": target,
                "broadcast": False,
            },
        }
        self.send(target, message, broadcast=False)
        if self._server is None:
            self._nickname = nickname

    def list_clients(self) -> list[ClientInfo]:
        with self._lock:
            if self._server is not None:
                return self._server._build_client_info_list()  # pylint: disable=protected-access
            return list(self._client_list)

    # ------------------------------------------------------------------
    # Internal callbacks
    # ------------------------------------------------------------------
    def _handle_client_connected(self, client_id: ClientID, address) -> None:  # pragma: no cover - UI callback
        self._callbacks.on_status(f"Client connected: {client_id} @{address}")

    def _handle_client_disconnected(self, client_id: ClientID) -> None:  # pragma: no cover - UI callback
        self._callbacks.on_status(f"Client disconnected: {client_id}")

    def _handle_server_message(self, client_id: ClientID, payload: MessagePayload) -> None:  # pragma: no cover
        self._callbacks.on_message(client_id, payload)
        self._maybe_update_client_list(payload)

    def _handle_client_message(self, payload: MessagePayload) -> None:  # pragma: no cover - UI callback
        self._callbacks.on_message("server", payload)
        self._maybe_update_client_list(payload)

    def _maybe_update_client_list(self, payload: MessagePayload) -> None:
        if not isinstance(payload, dict) or payload.get("type") != "client_list":
            return
        clients = payload.get("payload", {}).get("clients", [])
        if isinstance(clients, list):
            filtered: list[ClientInfo] = []
            for client in clients:
                if isinstance(client, dict) and "client_id" in client:
                    filtered.append(cast(ClientInfo, client))
            self._client_list = filtered

    # ------------------------------------------------------------------
    # Error helpers
    # ------------------------------------------------------------------
    def handle_error(self, message: str) -> None:  # pragma: no cover - UI callback
        self._callbacks.on_error(message)


__all__ = ["CommunicationService", "ServiceCallbacks"]
