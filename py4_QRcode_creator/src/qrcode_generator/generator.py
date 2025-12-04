from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Final

import qrcode
from qrcode.constants import ERROR_CORRECT_H, ERROR_CORRECT_L, ERROR_CORRECT_M, ERROR_CORRECT_Q
from PIL import Image

from .config import AppConfig
from .utils import ensure_dir, resolve_path


class ErrorCorrection(Enum):
    L = "L"
    M = "M"
    Q = "Q"
    H = "H"

    @property
    def qrcode_constant(self) -> int:
        mapping: Final[dict["ErrorCorrection", int]] = {
            ErrorCorrection.L: ERROR_CORRECT_L,
            ErrorCorrection.M: ERROR_CORRECT_M,
            ErrorCorrection.Q: ERROR_CORRECT_Q,
            ErrorCorrection.H: ERROR_CORRECT_H,
        }
        return mapping[self]


@dataclass
class QRConfig:
    version: int | None = None
    error_correction: ErrorCorrection = ErrorCorrection.M
    box_size: int = 10
    border: int = 4
    fill_color: str = "#000000"
    back_color: str = "#FFFFFF"

    @classmethod
    def from_app_config(cls, config: AppConfig) -> "QRConfig":
        ec = ErrorCorrection(config.default_error_correction)
        return cls(
            error_correction=ec,
            box_size=config.default_box_size,
            border=config.default_border,
        )


class QRCodeGenerator:
    def __init__(self, qr_config: QRConfig | None = None) -> None:
        self.config = qr_config or QRConfig()

    def generate(self, data: str) -> Image.Image:
        if not data:
            raise ValueError("QR data must not be empty")

        qr = qrcode.QRCode(
            version=self.config.version,
            error_correction=self.config.error_correction.qrcode_constant,
            box_size=self.config.box_size,
            border=self.config.border,
        )
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(
            fill_color=self.config.fill_color,
            back_color=self.config.back_color,
        )
        return img.convert("RGB")

    def save(self, image: Image.Image, path: str, format: str = "PNG") -> Path:
        if image is None:
            raise ValueError("Image is not generated")
        resolved_path = resolve_path(path)
        ensure_dir(resolved_path.parent)
        image.save(resolved_path, format=format.upper())
        return resolved_path
