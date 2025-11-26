"""Reusable helper utilities for integration-style socket tests."""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path
from typing import Callable, Optional

# Ensure src/ is discoverable when running ``pytest`` from repository root.
ROOT_DIR = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from communication.client import Client  # pylint: disable=wrong-import-position
from communication.server import Server  # pylint: disable=wrong-import-position


def create_event() -> threading.Event:
    """Return a clear threading.Event for cross-thread synchronization."""
    event = threading.Event()
    event.clear()
    return event


def wait_for_event(event: threading.Event, timeout: float = 1.5, *, message: str = "Event not set") -> None:
    """Block until *event* is set or raise ``TimeoutError``."""
    if not event.wait(timeout):
        raise TimeoutError(message)


def start_server_thread(host: str, port: int, *, server: Optional[Server] = None,
                        configure: Optional[Callable[[Server], None]] = None) -> Server:
    """Start a ``Server`` instance on a helper thread, creating one if needed."""
    server = server or Server(host, port)
    if configure:
        configure(server)

    thread = threading.Thread(target=server.start, name="ServerStartHelper", daemon=True)
    thread.start()
    # Give the accept loop a moment to bind the socket before clients connect.
    time.sleep(0.05)
    return server


def start_client_thread(host: str, port: int, *, client: Optional[Client] = None,
                        configure: Optional[Callable[[Client], None]] = None) -> Client:
    """Start a ``Client`` connection using a helper thread, creating one if needed."""
    client = client or Client(host, port)
    if configure:
        configure(client)

    thread = threading.Thread(target=client.connect, name="ClientConnectHelper", daemon=True)
    thread.start()
    # Allow the connection routine to finish before continuing.
    time.sleep(0.05)
    return client


def stop_server(server: Server) -> None:
    """Safely stop a ``Server`` instance."""
    server.stop()


def stop_client(client: Client) -> None:
    """Safely disconnect a ``Client`` instance."""
    client.disconnect()
