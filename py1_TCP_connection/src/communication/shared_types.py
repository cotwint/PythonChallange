"""Common type aliases shared across the communication package."""
from __future__ import annotations

from typing import Any, Dict, TypedDict, Union

ClientID = str
Message = Dict[str, Any]
MessagePayload = Union[str, Message]


class ClientInfo(TypedDict):
    client_id: ClientID
    nickname: str


class ClientListPayload(TypedDict):
    clients: list[ClientInfo]


__all__ = ["ClientID", "Message", "MessagePayload", "ClientInfo", "ClientListPayload"]
