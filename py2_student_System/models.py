from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, Optional


@dataclass
class Student:
    """Simple representation of a student row."""

    id: Optional[int]
    name: str
    gender: str = ""
    age: Optional[int] = None
    class_name: str = ""
    phone: str = ""
    address: str = ""
    enrollment_date: str = ""

    def to_payload(self) -> Dict[str, Any]:
        """Return a dict suitable for DatabaseManager operations."""
        payload = asdict(self)
        if payload["id"] is None:
            payload.pop("id")
        return payload
