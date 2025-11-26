"""Global pytest configuration for communication integration tests."""
from __future__ import annotations

import asyncio
import socket
import sys
import threading
import time
from pathlib import Path
from typing import Callable, Generator, Optional

import pytest

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from communication.client import Client
from communication.server import Server
from tests.utils.test_helpers import (
    create_event,
    start_client_thread,
    start_server_thread,
    stop_client,
    stop_server,
)

TEST_HOST = "127.0.0.1"


def _pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((TEST_HOST, 0))
        return sock.getsockname()[1]


TEST_PORT = _pick_free_port()


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(autouse=True)
def _thread_shutdown_guard() -> Generator[None, None, None]:
    """Ensure helper threads finish quickly to keep tests deterministic."""
    yield
    deadline = time.time() + 1.0
    while time.time() < deadline:
        active = [
            t
            for t in threading.enumerate()
            if t.is_alive() and t.name in {"ServerStartHelper", "ClientConnectHelper",
                                           "ServerAcceptThread", "ServerRecvThread", "ClientRecvThread"}
        ]
        if not active:
            break
        time.sleep(0.05)


@pytest.fixture()
def server_instance() -> Generator[Server, None, None]:
    server = Server(TEST_HOST, TEST_PORT)
    yield server
    stop_server(server)


@pytest.fixture()
def client_instance() -> Generator[Client, None, None]:
    client = Client(TEST_HOST, TEST_PORT)
    yield client
    stop_client(client)


@pytest.fixture()
def server_launcher() -> Callable[[Optional[Callable[[Server], None]]], Server]:
    """Provide a reusable callable to bootstrap servers with optional configuration."""
    def _launch(configure: Optional[Callable[[Server], None]] = None,
                *, server: Optional[Server] = None,
                host: str = TEST_HOST, port: int = TEST_PORT) -> Server:
        return start_server_thread(host, port, server=server, configure=configure)

    return _launch


@pytest.fixture()
def client_launcher() -> Callable[[Optional[Callable[[Client], None]]], Client]:
    """Provide a reusable callable to bootstrap clients with optional configuration."""
    def _launch(configure: Optional[Callable[[Client], None]] = None,
                *, client: Optional[Client] = None,
                host: str = TEST_HOST, port: int = TEST_PORT) -> Client:
        return start_client_thread(host, port, client=client, configure=configure)

    return _launch


@pytest.fixture()
def sync_event() -> threading.Event:
    """Convenience fixture exposing a cleared threading.Event."""
    return create_event()
