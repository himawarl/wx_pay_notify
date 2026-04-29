from __future__ import annotations

from wx_pay_notify.config import load_settings
from wx_pay_notify.core.bot import WxPayNotifyBot
from wx_pay_notify.core.runtime import ListenerRuntime
from wx_pay_notify.notify.client import HttpNotifier
from wx_pay_notify.ocr.paddle_engine import PaddleOcrEngine
from wx_pay_notify.ocr.screenshot import ScreenshotStore
from wx_pay_notify.storage.db import connect, initialize_database
from wx_pay_notify.storage.repositories import ChatRepository, MessageRepository
from wx_pay_notify.sync.wechat_pay_parser import WeChatPayParser
from wx_pay_notify.utils.logger import get_logger
from wx_pay_notify.wechat.listener import WeChatMessageReceiver

logger = get_logger(__name__)


def build_listener_runtime() -> ListenerRuntime:
    settings = load_settings()
    initialize_database(settings.db_path)
    connection = connect(settings.db_path)

    screenshot_store = ScreenshotStore(settings.screenshot_dir)
    logger.info(
        "listener config mode=%s target_chat=%s mixed_scan_limit=%s interval=%s",
        settings.listen_mode,
        settings.listen_chat,
        settings.mixed_scan_limit,
        settings.listen_interval,
    )
    receiver = WeChatMessageReceiver(
        mode=settings.listen_mode,
        target_chat=settings.listen_chat,
        mixed_scan_limit=settings.mixed_scan_limit,
        ocr_engine=PaddleOcrEngine(),
        screenshot_store=screenshot_store,
    )
    bot = WxPayNotifyBot(
        receiver=receiver,
        chat_repository=ChatRepository(connection),
        message_repository=MessageRepository(connection),
        parser=WeChatPayParser(),
        notifier=HttpNotifier(settings.post_url, api_token=settings.api_token),
        auto_notify=settings.auto_notify,
    )
    return ListenerRuntime(bot=bot, interval=settings.listen_interval)


def main() -> None:
    runtime = build_listener_runtime()
    runtime.run_forever()


if __name__ == "__main__":
    main()
