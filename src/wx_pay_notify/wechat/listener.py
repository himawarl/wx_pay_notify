from __future__ import annotations

import re
import time
from dataclasses import dataclass
from threading import RLock

from wx_pay_notify.core.ports import MessageReceiver
from wx_pay_notify.message.cache import ProcessedMessageCache
from wx_pay_notify.message.models import CapturedMessage
from wx_pay_notify.message.reader import WeChatUiMessageReader
from wx_pay_notify.ocr.engine import OcrEngine
from wx_pay_notify.ocr.screenshot import ScreenshotStore
from wx_pay_notify.utils.logger import get_logger
from wx_pay_notify.wechat.chat import clear_unread, open_chat_by_name
from wx_pay_notify.wechat.window import WeChatWindowManager

logger = get_logger(__name__)

SESSION_LIST_NAME = "\u4f1a\u8bdd"
MESSAGE_LIST_NAME = "\u6d88\u606f"
UNREAD_COUNT_PATTERN = re.compile(r"\[(\d+\+?)\u6761\]")


@dataclass(frozen=True)
class UnreadChat:
    name: str
    unread_count: int


class WeChatMessageReceiver(MessageReceiver):
    def __init__(
        self,
        *,
        target_chat: str,
        ocr_engine: OcrEngine,
        screenshot_store: ScreenshotStore,
        mode: str = "dedicated",
        mixed_scan_limit: int = 8,
        window_manager: WeChatWindowManager | None = None,
        cache: ProcessedMessageCache | None = None,
    ) -> None:
        self.target_chat = target_chat
        self.mode = self._normalize_mode(mode)
        self.mixed_scan_limit = max(mixed_scan_limit, 1)
        self._lock = RLock()
        self.window_manager = window_manager or WeChatWindowManager()
        self.cache = cache or ProcessedMessageCache()
        self.reader = WeChatUiMessageReader(ocr_engine=ocr_engine, screenshot_store=screenshot_store)
        self._target_item = None

    def collect(self) -> list[CapturedMessage]:
        window = self._window()
        if not window:
            return []

        with self._lock:
            mode = self.mode
            target_chat = self.target_chat
            mixed_scan_limit = self.mixed_scan_limit

        if mode == "mixed":
            return self._collect_mixed(window, mixed_scan_limit)
        return self._collect_dedicated(window, target_chat)

    def update_config(self, *, mode: str | None = None, target_chat: str | None = None, mixed_scan_limit: int | None = None) -> None:
        with self._lock:
            if mode is not None:
                self.mode = self._normalize_mode(mode)
            if target_chat is not None and target_chat != self.target_chat:
                self.target_chat = target_chat
                self._target_item = None
            if mixed_scan_limit is not None:
                self.mixed_scan_limit = max(mixed_scan_limit, 1)
            logger.info(
                "listener config updated mode=%s target_chat=%s mixed_scan_limit=%s",
                self.mode,
                self.target_chat,
                self.mixed_scan_limit,
            )

    def get_config(self) -> dict:
        with self._lock:
            return {
                "mode": self.mode,
                "target_chat": self.target_chat,
                "mixed_scan_limit": self.mixed_scan_limit,
            }

    def _collect_dedicated(self, window, target_chat: str) -> list[CapturedMessage]:
        target_item = self._target_item or open_chat_by_name(window, target_chat)
        if not target_item or not target_item.Exists():
            target_item = open_chat_by_name(window, target_chat)
        self._target_item = target_item

        unread_count = self._unread_count(target_item.Name if target_item else "")
        if unread_count <= 0:
            return []

        logger.info("dedicated unread detected chat=%s count=%s", target_chat, unread_count)
        return self._open_and_read_chat(window, target_chat, unread_count)

    def _collect_mixed(self, window, mixed_scan_limit: int) -> list[CapturedMessage]:
        candidates = self._get_unread_chats(window, limit=mixed_scan_limit)
        if not candidates:
            return []

        logger.info("mixed mode found %s unread chat(s): %s", len(candidates), [item.name for item in candidates])
        messages: list[CapturedMessage] = []
        for candidate in candidates:
            messages.extend(self._open_and_read_chat(window, candidate.name, candidate.unread_count))
        return messages

    def _open_and_read_chat(self, window, chat_name: str, unread_count: int) -> list[CapturedMessage]:
        if not open_chat_by_name(window, chat_name):
            logger.warning("failed to open chat=%s", chat_name)
            return []

        window.SwitchToThisWindow()
        time.sleep(0.5)
        messages = self._read_unread_messages(window, chat_name, unread_count)
        if messages:
            self.cache.update_latest(chat_name, messages[0].message_no)
            clear_unread()
            logger.info("read %s message(s) from chat=%s", len(messages), chat_name)
        return messages

    def _get_unread_chats(self, window, *, limit: int) -> list[UnreadChat]:
        session_list = window.ListControl(Name=SESSION_LIST_NAME)
        if not session_list.Exists(0):
            logger.warning("session list not found")
            return []

        unread_chats: list[UnreadChat] = []
        for item in session_list.GetChildren()[:limit]:
            automation_id = item.AutomationId or ""
            if "\u670d\u52a1\u53f7" in automation_id or "\u516c\u4f17\u53f7" in automation_id:
                continue

            unread_count = self._unread_count(item.Name or "")
            if unread_count <= 0:
                continue

            chat_name = self._chat_name(item.Name or "", automation_id)
            if not chat_name:
                continue

            unread_chats.append(UnreadChat(name=chat_name, unread_count=unread_count))
        return unread_chats

    def _window(self):
        window = self.window_manager.get_window()
        if window and window.Exists(0):
            return window
        if self.window_manager.load():
            return self.window_manager.get_window()
        return None

    def _unread_count(self, text: str) -> int:
        match = UNREAD_COUNT_PATTERN.search(text or "")
        if not match:
            return 0
        return int(match.group(1).replace("+", ""))

    def _chat_name(self, raw_name: str, automation_id: str) -> str:
        if automation_id.startswith("session_item_"):
            return automation_id.replace("session_item_", "", 1).strip()

        name = raw_name.split("\n")[0]
        name = UNREAD_COUNT_PATTERN.sub("", name)
        name = name.replace("\u6761\u65b0\u6d88\u606f", "").replace("\u672a\u8bfb", "")
        name = re.sub(r"[ \t]*\d+[+]?$", "", name)
        return name.strip()

    def _read_unread_messages(self, window, chat_name: str, unread_count: int) -> list[CapturedMessage]:
        msg_list = window.ListControl(Name=MESSAGE_LIST_NAME)
        if not msg_list.Exists(0):
            logger.warning("message list not found chat=%s", chat_name)
            return []

        controls = msg_list.GetChildren()
        messages: list[CapturedMessage] = []
        for msg_item in reversed(controls):
            if msg_item.ClassName == "mmui::ChatItemView" and not msg_item.AutomationId:
                continue
            if "send by Robot" in (msg_item.Name or ""):
                continue

            captured = self.reader.read_control(msg_item, chat_name, chat_name)
            if self.cache.has_seen_latest(chat_name, captured.message_no):
                break
            logger.info(
                "captured message chat=%s type=%s message_no=%s preview=%s",
                captured.chat_name,
                captured.message_type,
                captured.message_no,
                captured.content[:80],
            )
            messages.append(captured)
            if len(messages) >= unread_count:
                break

        return messages

    def _normalize_mode(self, mode: str) -> str:
        normalized = (mode or "dedicated").strip().lower()
        if normalized in {"mixed", "mix"}:
            return "mixed"
        if normalized not in {"dedicated", "single"}:
            logger.warning("unknown listen mode=%s, fallback to dedicated", mode)
        return "dedicated"
