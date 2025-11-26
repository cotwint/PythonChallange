"""Thread-safe message routing utilities for the TCP server."""
from __future__ import annotations

import socket
import threading
from dataclasses import dataclass
from typing import Dict, List, Optional

from .exceptions import ConnectionClosedError
from .shared_types import ClientID


@dataclass
class _ClientRecord:
    """Internal bookkeeping for a connected client."""

    socket: socket.socket
    thread: threading.Thread


class MessageRouter:
    """Manage connected client sockets and provide broadcast helpers."""

    def __init__(self) -> None:
        self._clients: Dict[ClientID, _ClientRecord] = {}
        self._lock = threading.Lock()

    def register_client(
        self, client_id: ClientID, sock: socket.socket, thread: threading.Thread
    ) -> None:
        """Register a new client connection with its receive thread."""
        with self._lock:
            self._clients[client_id] = _ClientRecord(socket=sock, thread=thread)

    def remove_client(self, client_id: ClientID) -> Optional[_ClientRecord]:
        """Remove and return bookkeeping information for *client_id*."""
        with self._lock:
            return self._clients.pop(client_id, None)

    def list_clients(self) -> List[ClientID]:
        """Return the current set of connected client identifiers."""
        with self._lock:
            return list(self._clients.keys())

    def get_record(self, client_id: ClientID) -> Optional[_ClientRecord]:
        """Return the record for *client_id* without mutating internal state."""
        with self._lock:
            return self._clients.get(client_id)

    def send_to(self, client_id: ClientID, message: str) -> None:
        """Send *message* to a single client.

        Raises:
            ConnectionClosedError: If the client is no longer connected or a send
                operation fails.
        """

        record = self.get_record(client_id)
        if record is None:
            raise ConnectionClosedError(f"Client {client_id} is not connected")

        payload = message.encode("utf-8")
        try:
            record.socket.sendall(payload)
        except OSError as exc:
            raise ConnectionClosedError(f"Failed to send message to {client_id}") from exc

    def broadcast(self, message: str) -> List[ClientID]:
        """Send *message* to all clients.

        Returns a list of client identifiers that failed to receive the payload.
        """

        payload = message.encode("utf-8")
        failures: List[ClientID] = []
        with self._lock:
            snapshot = list(self._clients.items())
        for client_id, record in snapshot:
            try:
                record.socket.sendall(payload)
            except OSError:
                failures.append(client_id)
        return failures


__all__ = ["MessageRouter"]
