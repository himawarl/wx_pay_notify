from __future__ import annotations

import threading

import uvicorn

from _bootstrap import add_src_to_path

add_src_to_path()

from wx_pay_notify.api.app import create_app
from wx_pay_notify.app import build_listener_runtime
from wx_pay_notify.config import load_settings


def main() -> None:
    settings = load_settings()
    runtime = build_listener_runtime()
    app = create_app()
    app.state.listener_runtime = runtime
    listener_thread = threading.Thread(target=runtime.run_forever, daemon=True)
    listener_thread.start()
    uvicorn.run(app, host=settings.web_host, port=settings.web_port)


if __name__ == "__main__":
    main()
