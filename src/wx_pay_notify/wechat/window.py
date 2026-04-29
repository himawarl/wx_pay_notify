from __future__ import annotations

import re
import time

from wx_pay_notify.utils.logger import get_logger

logger = get_logger(__name__)

SESSION_LIST_NAME = "\u4f1a\u8bdd"


class WeChatWindowManager:
    def __init__(self) -> None:
        self.window = None

    def load(self) -> bool:
        auto = self._auto()
        possible_classes = [
            "mmui::MainWindow",
            "Qt51514QWindowIcon",
            "Qt51515QWindowIcon",
            "WeChatMainWndForPC",
            "WeChatMainWnd",
            "WeChatLoginWndForPC",
        ]

        for class_name in possible_classes:
            window = auto.WindowControl(searchDepth=1, ClassName=class_name)
            if window.Exists():
                self.window = window
                logger.info("found WeChat window class=%s", class_name)
                break

        if not self.window or not self.window.Exists():
            window = auto.WindowControl(searchDepth=1, NameContains="\u5fae\u4fe1")
            if window.Exists():
                self.window = window

        if not self.window or not self.window.Exists():
            logger.warning("WeChat window not found")
            return False

        self.window.SwitchToThisWindow()
        time.sleep(0.4)
        if self.window.IsMinimize():
            self.window.Restore()
            time.sleep(0.8)
        self.window.SwitchToThisWindow()
        return True

    def get_window(self):
        return self.window

    def get_current_sessions(self, limit: int = 20) -> list[str]:
        if not self.window or not self.window.Exists():
            if not self.load():
                return []

        self.window.SwitchToThisWindow()
        session_list = self.window.ListControl(Name=SESSION_LIST_NAME)
        if not session_list.Exists():
            logger.warning("session list not found")
            return []

        names: list[str] = []
        for item in session_list.GetChildren()[:limit]:
            name = self._clean_session_name(item.Name or "", item.AutomationId or "")
            if name and name not in names:
                names.append(name)
        return names

    def _clean_session_name(self, raw_name: str, automation_id: str) -> str:
        if automation_id.startswith("session_item_"):
            return automation_id.replace("session_item_", "", 1).strip()

        name = raw_name.split("\n")[0]
        name = re.sub(r"\[(\d+\+?)\u6761\]", "", name)
        name = name.replace("\u6761\u65b0\u6d88\u606f", "").replace("\u672a\u8bfb", "")
        name = re.sub(r"[ \t]*\d+[+]?$", "", name)
        return name.strip()

    def _auto(self):
        import uiautomation as auto

        return auto
