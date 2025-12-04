"""Basic end-to-end TCP integration checks."""
from __future__ import annotations

import threading
import time

from tests.utils.test_helpers import create_event, stop_client, stop_server, wait_for_event

_ACTIVE_THREAD_NAMES = {
    "ServerStartHelper",
    "ClientConnectHelper",
    "ServerAcceptThread",
    "ServerRecvThread",
    "ClientRecvThread",
}


def _wait_for_threads_to_finish(timeout: float = 1.0) -> None:
    deadline = time.time() + timeout
    active = []
    while time.time() < deadline:
        active = [t for t in threading.enumerate() if t.name in _ACTIVE_THREAD_NAMES]
        if not active:
            return
        time.sleep(0.05)
    raise AssertionError(f"Threads still running: {[t.name for t in active]}")


def test_server_client_round_trip(server_launcher, client_launcher):
    server_connected = create_event()
    server_received = create_event()
    client_received = create_event()
    messages = {"server": [], "client": []}

    def configure_server(server):
        def on_connected(_client_id, _addr):
            server_connected.set()

        def on_message(_client_id, msg):
            messages["server"].append(msg)
            server_received.set()

        server.on_client_connected = on_connected
        server.on_message_received = on_message

    def configure_client(client):
        def on_message(msg):
            messages["client"].append(msg)
            client_received.set()

        client.on_message_received = on_message

    server = server_launcher(configure_server)
    client = client_launcher(configure_client)

    wait_for_event(server_connected, message="client never connected")

    client.send("hello server")
    wait_for_event(server_received, message="server never received message")
    assert messages["server"] == ["hello server"]

    server.send("hello client")
    wait_for_event(client_received, message="client never received response")
    assert messages["client"] == ["hello client"]

    stop_client(client)
    stop_server(server)
    _wait_for_threads_to_finish()


def test_connection_close_is_clean(server_launcher, client_launcher):
    connected = create_event()
    disconnected = create_event()

    def configure_client(client):
        client.on_disconnected = lambda: disconnected.set()

    def configure_server(server):
        server.on_client_connected = lambda *_: connected.set()

    server = server_launcher(configure_server)
    client = client_launcher(configure_client)

    wait_for_event(connected, message="client never connected")
    stop_server(server)
    wait_for_event(disconnected, timeout=1.0, message="client disconnect callback missing")

    stop_client(client)
    _wait_for_threads_to_finish()
