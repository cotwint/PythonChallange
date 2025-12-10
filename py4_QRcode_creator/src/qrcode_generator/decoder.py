from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

from PIL import Image

try:  # optional dependency wrappers for lint friendliness
    from PIL import ImageGrab
except ImportError:  # pragma: no cover
    ImageGrab = None  # type: ignore

import cv2
import numpy as np


@dataclass
class DecodedResult:
    data: str
    type: str


def decode_from_image(image: Image.Image) -> list[DecodedResult]:
    # 将 PIL Image 转为 OpenCV 格式
    img = np.array(image.convert('RGB'))
    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    detector = cv2.QRCodeDetector()
    data, points, _ = detector.detectAndDecode(img)
    if data:
        return [DecodedResult(data=data, type="QRCODE")]
    return []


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
