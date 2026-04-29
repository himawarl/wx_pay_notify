from __future__ import annotations

import time
from dataclasses import dataclass

from wx_pay_notify.core.bot import WxPayNotifyBot
from wx_pay_notify.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ListenerRuntime:
    bot: WxPayNotifyBot
    interval: float = 5.0
    running: bool = False

    def run_forever(self) -> None:
        self.running = True
        logger.info("listener started interval=%s", self.interval)
        while self.running:
            try:
                self.bot.run_once()
            except KeyboardInterrupt:
                self.stop()
                raise
            except Exception:
                logger.exception("listener loop failed")
            time.sleep(self.interval)

    def stop(self) -> None:
        logger.info("listener stopping")
        self.running = False
