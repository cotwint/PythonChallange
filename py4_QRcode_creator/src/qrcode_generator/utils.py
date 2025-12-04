from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import uuid
from typing import Iterable, Iterator

try:  # optional dependency guard
    import pyperclip
except ImportError:  # pragma: no cover - optional
    pyperclip = None  # type: ignore


HEX_COLOR_PATTERN = re.compile(r"^#(?:[0-9a-fA-F]{3}){1,2}$")


def ensure_dir(path: str | Path) -> Path:
    directory = Path(path)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def is_valid_hex(color: str) -> bool:
    return bool(HEX_COLOR_PATTERN.match(color))


def generate_id() -> str:
    return uuid.uuid4().hex


def copy_to_clipboard(text: str) -> None:
    if not text:
        return
    if pyperclip is None:
        raise RuntimeError("pyperclip is not installed")
    pyperclip.copy(text)


@dataclass(frozen=True)
class DragDropFile:
    path: Path

    @property
    def suffix(self) -> str:
        return self.path.suffix.lower()

    def read_bytes(self) -> bytes:
        return self.path.read_bytes()


def chunked(iterable: Iterable, size: int) -> Iterator[list]:
    chunk: list = []
    for item in iterable:
        chunk.append(item)
        if len(chunk) == size:
            yield chunk
            chunk = []
    if chunk:
        yield chunk


def resolve_path(path: str | Path) -> Path:
    return Path(os.path.expanduser(path)).resolve()
