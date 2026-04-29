from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal

MessageType = Literal["text", "money", "unknown"]
NotifyStatus = Literal["pending", "success", "failed", "skipped"]


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@dataclass(frozen=True)
class ChatSession:
    id: int
    name: str
    message_count: int = 0
    last_message_at: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


@dataclass(frozen=True)
class CapturedMessage:
    chat_name: str
    sender: str
    message_type: MessageType
    content: str
    raw_text: str = ""
    raw_unread: str = ""
    message_no: str | None = None
    message_time: str = field(default_factory=now_text)
    screenshot_path: str | None = None
    ocr_texts: list[str] = field(default_factory=list)
    error_message: str = ""

    @property
    def keyword_text(self) -> str:
        return " ".join(
            part
            for part in [
                self.chat_name,
                self.sender,
                self.message_no or "",
                self.content,
                self.raw_text,
                " ".join(self.ocr_texts),
            ]
            if part
        )


@dataclass(frozen=True)
class MessageCreate:
    chat_id: int
    sender: str
    message_type: MessageType
    content: str
    message_no: str | None = None
    raw_text: str = ""
    raw_unread: str = ""
    keyword_text: str = ""
    amount: float | None = None
    today_count: int | None = None
    today_total: float | None = None
    remark: str = ""
    ledger: str = ""
    screenshot_path: str | None = None
    payload_json: str | None = None
    notify_status: NotifyStatus = "pending"
    notify_response: str = ""
    error_message: str = ""
    message_time: str = field(default_factory=now_text)

    @classmethod
    def from_capture(cls, capture: CapturedMessage, chat_id: int) -> "MessageCreate":
        notify_status: NotifyStatus = "failed" if capture.error_message else "pending"
        return cls(
            chat_id=chat_id,
            sender=capture.sender,
            message_type=capture.message_type,
            content=capture.content,
            message_no=capture.message_no,
            raw_text=capture.raw_text,
            raw_unread=capture.raw_unread,
            keyword_text=capture.keyword_text,
            screenshot_path=capture.screenshot_path,
            message_time=capture.message_time,
            notify_status=notify_status,
            error_message=capture.error_message,
        )


@dataclass(frozen=True)
class MessageRecord:
    id: int
    chat_id: int
    chat_name: str
    sender: str
    message_type: str
    content: str
    message_no: str | None
    raw_text: str
    raw_unread: str
    keyword_text: str
    amount: float | None
    today_count: int | None
    today_total: float | None
    remark: str
    ledger: str
    screenshot_path: str | None
    payload_json: str | None
    notify_status: str
    notify_response: str
    error_message: str
    message_time: str
    created_at: str

    @property
    def payload(self) -> dict[str, Any] | None:
        if not self.payload_json:
            return None
        return json.loads(self.payload_json)
