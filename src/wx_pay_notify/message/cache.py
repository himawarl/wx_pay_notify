from __future__ import annotations

from threading import Lock


class ProcessedMessageCache:
    def __init__(self) -> None:
        self._lock = Lock()
        self._latest_by_chat: dict[str, str] = {}

    def get_latest(self, chat_name: str) -> str | None:
        with self._lock:
            return self._latest_by_chat.get(chat_name)

    def update_latest(self, chat_name: str, message_no: str | None) -> None:
        if not message_no:
            return
        with self._lock:
            self._latest_by_chat[chat_name] = message_no

    def has_seen_latest(self, chat_name: str, message_no: str | None) -> bool:
        if not message_no:
            return False
        with self._lock:
            return self._latest_by_chat.get(chat_name) == message_no
