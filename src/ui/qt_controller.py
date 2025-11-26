"""Qt controller that bridges PyQt signals to the communication service."""
from __future__ import annotations

import threading
import time
from typing import Optional

from PyQt5.QtCore import QObject, pyqtSignal

from communication.service import CommunicationService, ServiceCallbacks
from communication.shared_types import ClientID, ClientInfo, MessagePayload


class QtController(QObject):
    """Expose thread-safe signals for UI updates and wrap CommunicationService."""

    log_message = pyqtSignal(str)
    status_message = pyqtSignal(str)
    error_message = pyqtSignal(str)
    client_list_changed = pyqtSignal(list)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        callbacks = ServiceCallbacks(
            on_message=self._on_message_from_service,
            on_status=self._on_status_from_service,
            on_error=self._on_error_from_service,
        )
        self._service = CommunicationService(callbacks)
        self._lock = threading.RLock()
        self._mode = "client"

    # ------------------------------------------------------------------
    # Public API for UI layer
    # ------------------------------------------------------------------
    def start_server(self, host: str, port: int) -> None:
        self._mode = "server"
        self._dispatch(lambda: self._service.start_server(host, port))

    def start_client(self, host: str, port: int) -> None:
        self._mode = "client"
        self._dispatch(lambda: self._service.start_client(host, port))

    def stop(self) -> None:
        self._dispatch(self._service.stop)

    def send_message(self, text: str, *, target: Optional[ClientID] = None, broadcast: bool = False) -> None:
        payload: MessagePayload = {
            "type": "text",
            "payload": text,
            "timestamp": int(time.time()),
            "meta": {
                "target": target,
                "broadcast": broadcast,
            },
        }
        self._dispatch(lambda: self._service.send(target, payload, broadcast=broadcast))

    def refresh_clients(self) -> None:
        self._dispatch(self._emit_client_list)

    def update_nickname(self, nickname: str, target: Optional[ClientID] = None) -> None:
        self._dispatch(lambda: self._service.update_nickname(nickname, target))

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _dispatch(self, func) -> None:
        def wrapper() -> None:
            try:
                func()
            except Exception as exc:  # noqa: BLE001 - bubble up as UI error
                self.error_message.emit(str(exc))
            else:
                if func is self._emit_client_list:
                    return
        threading.Thread(target=wrapper, daemon=True).start()

    def _emit_client_list(self) -> None:
        clients = self._service.list_clients()
        self.client_list_changed.emit(clients)

    def _on_message_from_service(self, source: str, payload: MessagePayload) -> None:
        if isinstance(payload, dict) and payload.get("type") == "client_list":
            clients = payload.get("payload", {}).get("clients", [])
            self.client_list_changed.emit(list(clients))
            return

        pretty = payload if isinstance(payload, str) else payload.get("payload", payload)
        if isinstance(payload, dict):
            meta = payload.get("meta", {})
            sender = meta.get("sender_nickname") or meta.get("sender") or source
            target = meta.get("target")
            if isinstance(target, str):
                self.log_message.emit(f"[{sender} -> {target}] {pretty}")
                return
            broadcast = meta.get("broadcast", False)
            label = "所有人" if broadcast else source
            self.log_message.emit(f"[{sender} -> {label}] {pretty}")
            return
        self.log_message.emit(f"[{source}] {pretty}")

    def _on_status_from_service(self, text: str) -> None:
        self.status_message.emit(text)
        self.refresh_clients()

    def _on_error_from_service(self, text: str) -> None:
        self.error_message.emit(text)
