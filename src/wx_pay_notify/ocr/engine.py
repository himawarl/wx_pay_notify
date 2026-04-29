from __future__ import annotations

from pathlib import Path
from typing import Protocol


class OcrEngine(Protocol):
    def read_texts(self, image_path: str | Path) -> list[str]:
        """Read text lines from an image."""


class NoopOcrEngine:
    def read_texts(self, image_path: str | Path) -> list[str]:
        return []
