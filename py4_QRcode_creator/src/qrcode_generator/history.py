from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import json
from pathlib import Path
from typing import List

from .utils import ensure_dir


HISTORY_FILE = Path("data/history.json")


@dataclass
class HistoryItem:
    id: str
    content: str
    template_type: str
    created_at: datetime
    is_favorite: bool = False

    def to_serializable(self) -> dict:
        data = asdict(self)
        data["created_at"] = self.created_at.isoformat()
        return data

    @classmethod
    def from_dict(cls, payload: dict) -> "HistoryItem":
        payload = payload.copy()
        payload["created_at"] = datetime.fromisoformat(payload["created_at"])
        return cls(**payload)


class HistoryManager:
    def __init__(self, storage_path: Path | None = None, max_items: int = 100) -> None:
        self._path = storage_path or HISTORY_FILE
        self._max_items = max_items
        ensure_dir(self._path.parent)
        if not self._path.exists():
            self._path.write_text("[]", encoding="utf-8")

    def _read(self) -> list[HistoryItem]:
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            return [HistoryItem.from_dict(item) for item in data]
        except json.JSONDecodeError:
            return []

    def _write(self, items: list[HistoryItem]) -> None:
        trimmed = items[: self._max_items]
        payload = [item.to_serializable() for item in trimmed]
        self._path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def add(self, item: HistoryItem) -> None:
        items = self._read()
        items.insert(0, item)
        self._write(items)

    def get_all(self, limit: int = 50) -> list[HistoryItem]:
        return self._read()[:limit]

    def search(self, keyword: str) -> list[HistoryItem]:
        keyword_lower = keyword.lower()
        return [item for item in self._read() if keyword_lower in item.content.lower()]

    def delete(self, item_id: str) -> None:
        self._write([item for item in self._read() if item.id != item_id])

    def toggle_favorite(self, item_id: str) -> None:
        items = self._read()
        for item in items:
            if item.id == item_id:
                item.is_favorite = not item.is_favorite
                break
        self._write(items)

    def clear_all(self) -> None:
        self._write([])

    def favorites(self) -> List[HistoryItem]:
        return [item for item in self._read() if item.is_favorite]
