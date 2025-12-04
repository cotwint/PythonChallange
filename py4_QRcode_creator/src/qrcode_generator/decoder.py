from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

from PIL import Image

try:  # optional dependency wrappers for lint friendliness
    from PIL import ImageGrab
except ImportError:  # pragma: no cover
    ImageGrab = None  # type: ignore

try:
    from pyzbar.pyzbar import decode as zbar_decode
except ImportError:  # pragma: no cover
    zbar_decode = None  # type: ignore


@dataclass
class DecodedResult:
    data: str
    type: str


def _ensure_decoder() -> None:
    if zbar_decode is None:
        raise RuntimeError("pyzbar is not installed or zbar shared library missing")


def decode_from_image(image: Image.Image) -> list[DecodedResult]:
    _ensure_decoder()
    results = zbar_decode(image)
    return [DecodedResult(data=res.data.decode("utf-8"), type=res.type) for res in results]


def decode_from_file(image_path: str | Path) -> list[DecodedResult]:
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(path)
    image = Image.open(path)
    return decode_from_image(image)


def decode_from_clipboard() -> list[DecodedResult]:
    if ImageGrab is None:
        raise RuntimeError("Pillow ImageGrab is unavailable on this platform")
    image = ImageGrab.grabclipboard()
    if image is None:
        raise ValueError("Clipboard does not contain image data")
    if isinstance(image, list):  # Windows may return list of file paths
        return decode_from_file(image[0])
    return decode_from_image(image)
