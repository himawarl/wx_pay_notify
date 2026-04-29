from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_env_file(path: Path = Path(".env")) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _float_env(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None:
        return default
    return float(value)


def _int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    return int(value)


_load_env_file()


@dataclass(frozen=True)
class Settings:
    db_path: Path = Path(os.getenv("WX_NOTIFY_DB_PATH", "data/wx_pay_notify.db"))
    screenshot_dir: Path = Path(os.getenv("WX_NOTIFY_SCREENSHOT_DIR", "data/screenshots"))
    listen_mode: str = os.getenv("WX_NOTIFY_LISTEN_MODE", "dedicated")
    listen_chat: str = os.getenv("WX_NOTIFY_LISTEN_CHAT", "\u5fae\u4fe1\u652f\u4ed8")
    mixed_scan_limit: int = _int_env("WX_NOTIFY_MIXED_SCAN_LIMIT", 8)
    post_url: str = os.getenv("WX_NOTIFY_POST_URL", "http://localhost:8888/payInfo/receivePayInfo")
    api_token: str | None = os.getenv("WX_NOTIFY_API_TOKEN") or None
    web_host: str = os.getenv("WX_NOTIFY_WEB_HOST", "127.0.0.1")
    web_port: int = int(os.getenv("WX_NOTIFY_WEB_PORT", "8899"))
    listen_interval: float = _float_env("WX_NOTIFY_LISTEN_INTERVAL", 5.0)
    auto_notify: bool = _bool_env("WX_NOTIFY_AUTO_NOTIFY", True)


def load_settings() -> Settings:
    return Settings()
