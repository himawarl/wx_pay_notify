from __future__ import annotations

from wx_pay_notify.core.ports import MessageReceiver, Notifier, PaymentParser
from wx_pay_notify.message.models import CapturedMessage, MessageCreate, MessageRecord
from wx_pay_notify.storage.repositories import ChatRepository, MessageRepository
from wx_pay_notify.utils.logger import get_logger

logger = get_logger(__name__)


class WxPayNotifyBot:
    """Coordinates capture, persistence, parsing, and notification."""

    def __init__(
        self,
        *,
        receiver: MessageReceiver,
        chat_repository: ChatRepository,
        message_repository: MessageRepository,
        parser: PaymentParser,
        notifier: Notifier | None = None,
        auto_notify: bool = True,
    ) -> None:
        self.receiver = receiver
        self.chat_repository = chat_repository
        self.message_repository = message_repository
        self.parser = parser
        self.notifier = notifier
        self.auto_notify = auto_notify

    def run_once(self) -> list[MessageRecord]:
        saved: list[MessageRecord] = []
        captured_messages = self.receiver.collect()
        if captured_messages:
            logger.info("collected %s message(s)", len(captured_messages))
        for captured in captured_messages:
            saved.append(self.process(captured))
        return saved

    def process(self, captured: CapturedMessage) -> MessageRecord:
        logger.info(
            "processing message chat=%s sender=%s type=%s message_no=%s",
            captured.chat_name,
            captured.sender,
            captured.message_type,
            captured.message_no,
        )
        chat = self.chat_repository.get_or_create(captured.chat_name)
        record = self.message_repository.create(MessageCreate.from_capture(captured, chat.id))

        if captured.message_type == "money" and captured.ocr_texts:
            payload = self.parser.parse(captured.ocr_texts)
            payload["message_no"] = captured.message_no
            payload["message_time"] = captured.message_time
            payload["source"] = captured.sender or captured.chat_name
            record = self.message_repository.update_payment_parse(record.id, payload)
            logger.info(
                "payment parsed id=%s amount=%s today_count=%s today_total=%s",
                record.id,
                payload.get("amount"),
                payload.get("today_count"),
                payload.get("today_total"),
            )

            if self.auto_notify and self.notifier:
                self._notify(record, payload)
                record = self.message_repository.get(record.id)
        elif not self.auto_notify:
            self.message_repository.mark_notify_result(record.id, "skipped")
            record = self.message_repository.get(record.id)

        logger.info("message saved id=%s chat=%s type=%s", record.id, record.chat_name, record.message_type)
        return record

    def _notify(self, record: MessageRecord, payload: dict) -> None:
        if not self.notifier:
            self.message_repository.mark_notify_result(record.id, "skipped")
            return

        try:
            response = self.notifier.send(payload)
        except Exception as exc:  # noqa: BLE001 - keep listener alive
            logger.exception("notify failed for message id=%s", record.id)
            self.message_repository.mark_notify_result(record.id, "failed", error_message=str(exc))
            return

        self.message_repository.mark_notify_result(record.id, "success", response=response)
        logger.info("notify success for message id=%s", record.id)
