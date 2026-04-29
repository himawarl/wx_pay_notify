from __future__ import annotations

import time

from wx_pay_notify.core.ports import MessageSender
from wx_pay_notify.wechat.chat import open_chat
from wx_pay_notify.wechat.clipboard import copy_files_to_clipboard
from wx_pay_notify.wechat.window import WeChatWindowManager


class WeChatMessageSender(MessageSender):
    def __init__(self, window_manager: WeChatWindowManager | None = None, signature: str = "") -> None:
        self.window_manager = window_manager or WeChatWindowManager()
        self.signature = signature

    def send_text(self, chat_name: str, content: str) -> bool:
        window = self._window()
        if not window or not open_chat(window, chat_name):
            return False

        import pyperclip

        text = content if not self.signature else f"{content}\n{self.signature}"
        pyperclip.copy(text)
        time.sleep(0.3)
        window.SendKeys("{Ctrl}v")
        time.sleep(0.3)
        window.SendKeys("{Enter}")
        pyperclip.copy("")
        return True

    def send_files(self, chat_name: str, file_paths: list[str]) -> bool:
        window = self._window()
        if not window or not open_chat(window, chat_name):
            return False
        if not copy_files_to_clipboard(file_paths):
            return False
        time.sleep(0.3)
        window.SendKeys("{Ctrl}v")
        time.sleep(2.0)
        window.SendKeys("{Enter}")
        return True

    def _window(self):
        if not self.window_manager.window and not self.window_manager.load():
            return None
        return self.window_manager.get_window()
