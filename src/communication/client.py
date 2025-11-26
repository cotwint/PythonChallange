"""TCP client implementation with threaded receive loop and callbacks."""
from __future__ import annotations

import json
import socket
import threading
from typing import Callable, Optional

from .exceptions import CommunicationError, ConnectionClosedError
from .shared_types import MessagePayload

MessageCallback = Callable[[MessagePayload], None]


class Client:
    """TCP client that connects to a Server instance."""

    def __init__(self, server_host: str, server_port: int) -> None:
        self.server_host = server_host
        self.server_port = server_port

        self.on_message_received: Optional[MessageCallback] = None
        self.on_disconnected: Optional[Callable[[], None]] = None

        self._socket: Optional[socket.socket] = None
        self._recv_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self.client_id: Optional[str] = None
        self.nickname: Optional[str] = None

    # ------------------------------------------------------------------
    # Lifecycle management
    # ------------------------------------------------------------------
    def connect(self) -> None:
        """Connect to the remote server and start the receive thread."""
        with self._lock:
            if self._socket is not None:
                return
            self._stop_event.clear()
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.connect((self.server_host, self.server_port))
        except OSError as exc:
            sock.close()
            raise CommunicationError("Failed to connect to server") from exc

        with self._lock:
            self._socket = sock

        self._recv_thread = threading.Thread(
            target=self._recv_loop,
            name="ClientRecvThread",
            daemon=True,
        )
        self._recv_thread.start()

    def disconnect(self) -> None:
        """Disconnect from the server and stop the receive thread."""
        self._stop_event.set()
        with self._lock:
            sock = self._socket
            self._socket = None
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            finally:
                sock.close()
        if self._recv_thread and self._recv_thread.is_alive():
            self._recv_thread.join(timeout=1)

    # ------------------------------------------------------------------
    # Communication
    # ------------------------------------------------------------------
    def send(self, msg: MessagePayload) -> None:
        """Send a UTF-8 encoded message or structured payload to the server."""
        with self._lock:
            if self._socket is None:
                raise ConnectionClosedError("Client is not connected")
            sock = self._socket
        assert sock is not None
        try:
            payload = self._serialize_message(msg)
            sock.sendall(payload.encode("utf-8"))
        except OSError as exc:
            self._handle_disconnect()
            raise ConnectionClosedError("Failed to send message") from exc

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _recv_loop(self) -> None:
        while not self._stop_event.is_set():
            with self._lock:
                sock = self._socket
            if sock is None:
                break
            try:
                data = sock.recv(4096)
                if not data:
                    break
                message = self._decode_message(data.decode("utf-8", errors="replace"))
                if self.on_message_received:
                    try:
                        self.on_message_received(message)
                    except Exception:
                        pass
            except OSError:
                break
        self._handle_disconnect()

    def _handle_disconnect(self) -> None:
        self._stop_event.set()
        with self._lock:
            sock = self._socket
            self._socket = None
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            finally:
                sock.close()
        if self.on_disconnected:
            try:
                self.on_disconnected()
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Serialization helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _serialize_message(msg: MessagePayload) -> str:
        if isinstance(msg, str):
            return msg
        return json.dumps(msg, separators=(",", ":"), ensure_ascii=False)

    @staticmethod
    def _decode_message(raw: str) -> MessagePayload:
        trimmed = raw.strip()
        if not trimmed:
            return ""
        try:
            parsed = json.loads(trimmed)
        except json.JSONDecodeError:
            return raw
        return parsed if isinstance(parsed, dict) else raw
