from __future__ import annotations

from typing import Any, Protocol

from wx_pay_notify.message.models import CapturedMessage


class MessageReceiver(Protocol):
    def collect(self) -> list[CapturedMessage]:
        """Collect new inbound messages from a source."""


class MessageSender(Protocol):
    def send_text(self, chat_name: str, content: str) -> bool:
        """Send a text message to a chat target."""


class PaymentParser(Protocol):
    def parse(self, texts: list[str]) -> dict[str, Any]:
        """Parse OCR text lines into a payment payload."""


class Notifier(Protocol):
    def send(self, payload: dict[str, Any]) -> Any:
        """Send a parsed payload to an external system."""
