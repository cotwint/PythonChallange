"""Core communication package exposing TCP client and server classes."""

from .client import Client
from .exceptions import (
    CommunicationError,
    ConnectionClosedError,
    ServerAlreadyRunningError,
    ServerNotRunningError,
)
from .message_router import MessageRouter
from .server import Server
from .shared_types import ClientID, Message, MessagePayload

__all__ = [
    "Server",
    "Client",
    "MessageRouter",
    "CommunicationError",
    "ConnectionClosedError",
    "ServerAlreadyRunningError",
    "ServerNotRunningError",
    "ClientID",
    "Message",
    "MessagePayload",
]
