"""Validation of custom exception classes."""
from __future__ import annotations

import pytest

from communication.exceptions import ConnectionClosedError, ServerNotRunningError
from tests.utils.test_helpers import stop_server


def test_server_send_without_start_raises(server_instance):
    with pytest.raises(ServerNotRunningError):
        server_instance.send("data")


def test_server_send_without_client_raises_connection_closed(server_launcher):
    server = server_launcher()
    try:
        with pytest.raises(ConnectionClosedError):
            server.send("payload")
    finally:
        stop_server(server)


def test_client_send_without_connection_raises(client_instance):
    with pytest.raises(ConnectionClosedError):
        client_instance.send("payload")
