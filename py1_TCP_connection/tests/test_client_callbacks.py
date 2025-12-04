"""Client callback contract tests."""
from __future__ import annotations

from tests.utils.test_helpers import create_event, stop_client, stop_server, wait_for_event


def test_client_callbacks_fire(server_launcher, client_launcher):
    connected_event = create_event()
    message_event = create_event()
    disconnect_event = create_event()
    payload_holder = {"message": None}

    def configure_server(server):
        server.on_client_connected = lambda *_: connected_event.set()

    def configure_client(client):
        def on_message(msg):
            payload_holder["message"] = msg
            message_event.set()

        client.on_message_received = on_message
        client.on_disconnected = lambda: disconnect_event.set()

    server = server_launcher(configure_server)
    client = client_launcher(configure_client)

    wait_for_event(connected_event, message="client never connected to server")

    outbound = "server -> client"
    server.send(outbound)
    wait_for_event(message_event, message="client did not receive server payload")
    assert payload_holder["message"] == outbound

    stop_server(server)
    wait_for_event(disconnect_event, message="client disconnect callback never fired")

    stop_client(client)
