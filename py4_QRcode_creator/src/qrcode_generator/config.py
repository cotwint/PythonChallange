from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any


CONFIG_PATH = Path("data/config.json")


@dataclass
class AppConfig:
    """User configurable settings persisted to disk."""

    theme: str = "dark"
    default_output_dir: str = "./output"
    default_format: str = "PNG"
    default_error_correction: str = "M"
    default_box_size: int = 10
    default_border: int = 4
    history_enabled: bool = True
    max_history_items: int = 100
    window_width: int = 1000
    window_height: int = 700


class ConfigManager:
    """Simple JSON backed config manager."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path or CONFIG_PATH
        self._config = AppConfig()

    @property
    def config(self) -> AppConfig:
        return self._config

    def load(self) -> AppConfig:
        if self._path.exists():
            try:
                data = json.loads(self._path.read_text(encoding="utf-8"))
                self._config = AppConfig(**data)
            except (json.JSONDecodeError, TypeError, ValueError):
                self._config = AppConfig()
        else:
            self.save()
        return self._config

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(asdict(self._config), indent=2)
        self._path.write_text(payload, encoding="utf-8")

    def reset(self) -> AppConfig:
        self._config = AppConfig()
        self.save()
        return self._config

    def update(self, **kwargs: Any) -> AppConfig:
        for key, value in kwargs.items():
            if hasattr(self._config, key):
                setattr(self._config, key, value)
        self.save()
        return self._config
