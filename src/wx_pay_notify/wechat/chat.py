from __future__ import annotations

import time

from wx_pay_notify.utils.logger import get_logger

logger = get_logger(__name__)

SESSION_LIST_NAME = "\u4f1a\u8bdd"
SEARCH_BOX_NAME = "\u641c\u7d22"


def open_chat(window, name: str) -> bool:
    if not window.Exists():
        return False

    window.SwitchToThisWindow()
    time.sleep(0.5)
    target = open_chat_by_name(window, name)
    if target and target.Exists():
        return True

    search_box = window.EditControl(Name=SEARCH_BOX_NAME)
    if not search_box.Exists():
        logger.warning("WeChat search box not found")
        return False

    search_box.Click()
    time.sleep(0.3)
    search_box.SendKeys("{Ctrl}a")
    search_box.SendKeys(name)
    time.sleep(1.0)
    search_box.SendKeys("{Enter}")
    time.sleep(1.0)
    return True


def open_chat_by_name(window, name: str):
    session_list = window.ListControl(Name=SESSION_LIST_NAME)
    if not session_list.Exists():
        return None

    target_item = session_list.ListItemControl(AutomationId=f"session_item_{name}")
    if not target_item.Exists():
        return None

    if not target_item.GetSelectionItemPattern().IsSelected:
        target_item.Click(simulateMove=False)
        time.sleep(0.5)
    return target_item


def clear_unread() -> None:
    import uiautomation as auto

    auto.SendKey("{Left}")
