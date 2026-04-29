from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path


class ScreenshotStore:
    def __init__(self, base_dir: str | Path) -> None:
        self.base_dir = Path(base_dir)

    def next_path(self, message_no: str) -> Path:
        month_dir = self.base_dir / datetime.now().strftime("%Y-%m")
        month_dir.mkdir(parents=True, exist_ok=True)
        safe_no = re.sub(r"[^a-zA-Z0-9_.-]+", "_", message_no)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        return month_dir / f"{safe_no}_{timestamp}.png"
