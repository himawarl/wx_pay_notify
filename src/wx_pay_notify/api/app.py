from __future__ import annotations

from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from wx_pay_notify.api.routes import chats, messages, wechat
from wx_pay_notify.config import load_settings
from wx_pay_notify.storage.db import connect, initialize_database
from wx_pay_notify.utils.logger import get_logger
from wx_pay_notify.wechat.window import WeChatWindowManager

logger = get_logger(__name__)


def create_app() -> FastAPI:
    settings = load_settings()
    initialize_database(settings.db_path)

    app = FastAPI(title="Wx Pay Notify")
    app.state.settings = settings
    app.state.db = connect(settings.db_path)
    app.state.wechat_window_manager = WeChatWindowManager()

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        response = await call_next(request)
        logger.info("%s %s -> %s", request.method, request.url.path, response.status_code)
        return response

    @app.on_event("startup")
    def log_startup() -> None:
        logger.info("web app started db=%s", settings.db_path)
        logger.info("open http://%s:%s/messages", settings.web_host, settings.web_port)

    static_dir = Path(__file__).resolve().parents[1] / "web" / "static"
    app.mount("/static", StaticFiles(directory=static_dir), name="static")
    app.include_router(chats.router)
    app.include_router(messages.router)
    app.include_router(wechat.router)
    return app


def main() -> None:
    settings = load_settings()
    uvicorn.run(
        "wx_pay_notify.api.app:create_app",
        factory=True,
        host=settings.web_host,
        port=settings.web_port,
        reload=False,
    )


if __name__ == "__main__":
    main()
