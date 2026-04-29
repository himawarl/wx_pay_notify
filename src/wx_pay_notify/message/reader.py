from __future__ import annotations

from datetime import datetime
from pathlib import Path

from wx_pay_notify.message.ids import runtime_id_to_message_no
from wx_pay_notify.message.models import CapturedMessage
from wx_pay_notify.ocr.engine import OcrEngine
from wx_pay_notify.ocr.screenshot import ScreenshotStore
from wx_pay_notify.utils.logger import get_logger

logger = get_logger(__name__)


class WeChatUiMessageReader:
    """Convert a WeChat UIAutomation message control into a domain message."""

    money_card_class_name = "mmui::ChatAppReaderItemView"

    def __init__(self, ocr_engine: OcrEngine, screenshot_store: ScreenshotStore) -> None:
        self.ocr_engine = ocr_engine
        self.screenshot_store = screenshot_store

    def read_control(self, msg_item, chat_name: str, sender: str) -> CapturedMessage:
        message_no = runtime_id_to_message_no(sender, msg_item.GetRuntimeId())
        raw_unread = msg_item.Name or ""
        message_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if msg_item.ClassName == self.money_card_class_name:
            image_path = self._capture_money_card(msg_item, message_no)
            try:
                ocr_texts = self.ocr_engine.read_texts(image_path)
            except Exception as exc:  # noqa: BLE001 - keep listener alive and persist failure
                error_message = f"OCR failed: {exc}"
                logger.exception("OCR failed image=%s message_no=%s", image_path, message_no)
                return CapturedMessage(
                    chat_name=chat_name,
                    sender=sender,
                    message_no=message_no,
                    message_type="money",
                    content=error_message,
                    raw_text="",
                    raw_unread=raw_unread,
                    message_time=message_time,
                    screenshot_path=str(image_path),
                    ocr_texts=[],
                    error_message=error_message,
                )
            raw_text = "|".join(ocr_texts)
            return CapturedMessage(
                chat_name=chat_name,
                sender=sender,
                message_no=message_no,
                message_type="money",
                content=raw_text,
                raw_text=raw_text,
                raw_unread=raw_unread,
                message_time=message_time,
                screenshot_path=str(image_path),
                ocr_texts=ocr_texts,
            )

        return CapturedMessage(
            chat_name=chat_name,
            sender=sender,
            message_no=message_no,
            message_type="text",
            content=raw_unread,
            raw_text=raw_unread,
            raw_unread=raw_unread,
            message_time=message_time,
        )

    def _capture_money_card(self, msg_item, message_no: str) -> Path:
        image_path = self.screenshot_store.next_path(message_no)
        msg_item.CaptureToImage(str(image_path))
        return image_path
