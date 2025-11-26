"""Server callback contract tests."""
from __future__ import annotations

from tests.utils.test_helpers import create_event, stop_client, stop_server, wait_for_event


def test_server_callbacks_fire(server_launcher, client_launcher):
    connect_event = create_event()
    message_event = create_event()
    disconnect_event = create_event()

    captured = {"addr": None, "message": None, "client_id": None, "disconnect": None}

    def configure_server(server):
        def on_connected(client_id, addr):
            captured["client_id"] = client_id
            captured["addr"] = addr
            connect_event.set()

        def on_message(client_id, message):
            assert client_id == captured["client_id"]
            captured["message"] = message
            message_event.set()

        def on_disconnected(client_id):
            captured["disconnect"] = client_id
            disconnect_event.set()

        server.on_client_connected = on_connected
        server.on_message_received = on_message
        server.on_client_disconnected = on_disconnected

    server = server_launcher(configure_server)
    client = client_launcher()

    wait_for_event(connect_event, message="server did not detect connection")

    payload = "message from client"
    client.send(payload)
    wait_for_event(message_event, message="server did not receive payload")
    assert captured["message"] == payload
    assert captured["addr"] is not None
    assert captured["client_id"] is not None

    stop_client(client)
    wait_for_event(disconnect_event, message="server did not detect disconnect")
    assert captured["disconnect"] == captured["client_id"]

    stop_server(server)
