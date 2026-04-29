from __future__ import annotations

import sys
import os
from pathlib import Path


def add_src_to_path() -> None:
    project_root = Path(__file__).resolve().parents[1]
    os.chdir(project_root)
    src_path = project_root / "src"
    if str(src_path) not in sys.path:
        sys.path.insert(0, str(src_path))
