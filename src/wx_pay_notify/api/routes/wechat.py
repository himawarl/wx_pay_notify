from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from wx_pay_notify.config import Settings
from wx_pay_notify.wechat.sender import WeChatMessageSender
from wx_pay_notify.wechat.window import WeChatWindowManager

router = APIRouter()


class ListenConfigUpdate(BaseModel):
    mode: str = Field(pattern="^(dedicated|mixed)$")
    target_chat: str = ""
    mixed_scan_limit: int = Field(default=8, ge=1, le=50)


class SendMessageRequest(BaseModel):
    chat_name: str
    content: str


@router.get("/api/wechat/listen-config")
def get_listen_config(request: Request):
    runtime = getattr(request.app.state, "listener_runtime", None)
    receiver = getattr(getattr(runtime, "bot", None), "receiver", None)
    if receiver and hasattr(receiver, "get_config"):
        return receiver.get_config()

    settings: Settings = request.app.state.settings
    return {
        "mode": settings.listen_mode,
        "target_chat": settings.listen_chat,
        "mixed_scan_limit": settings.mixed_scan_limit,
    }


@router.post("/api/wechat/listen-config")
def update_listen_config(request: Request, payload: ListenConfigUpdate):
    settings: Settings = request.app.state.settings
    updated = replace(
        settings,
        listen_mode=payload.mode,
        listen_chat=payload.target_chat or settings.listen_chat,
        mixed_scan_limit=payload.mixed_scan_limit,
    )
    request.app.state.settings = updated
    _write_env_values(
        {
            "WX_NOTIFY_LISTEN_MODE": updated.listen_mode,
            "WX_NOTIFY_LISTEN_CHAT": updated.listen_chat,
            "WX_NOTIFY_MIXED_SCAN_LIMIT": str(updated.mixed_scan_limit),
        }
    )

    runtime = getattr(request.app.state, "listener_runtime", None)
    receiver = getattr(getattr(runtime, "bot", None), "receiver", None)
    live_updated = False
    if receiver and hasattr(receiver, "update_config"):
        receiver.update_config(
            mode=updated.listen_mode,
            target_chat=updated.listen_chat,
            mixed_scan_limit=updated.mixed_scan_limit,
        )
        live_updated = True

    return {
        "mode": updated.listen_mode,
        "target_chat": updated.listen_chat,
        "mixed_scan_limit": updated.mixed_scan_limit,
        "live_updated": live_updated,
    }


@router.get("/api/wechat/sessions")
def list_wechat_sessions(request: Request, limit: int = 20):
    manager = _window_manager(request)
    sessions = manager.get_current_sessions(limit=limit)
    return {"items": [{"name": name} for name in sessions]}


@router.post("/api/wechat/send")
def send_wechat_message(request: Request, payload: SendMessageRequest):
    chat_name = payload.chat_name.strip()
    content = payload.content.strip()
    if not chat_name:
        raise HTTPException(status_code=400, detail="chat_name is required")
    if not content:
        raise HTTPException(status_code=400, detail="content is required")

    sender = WeChatMessageSender(window_manager=_window_manager(request))
    if not sender.send_text(chat_name, content):
        raise HTTPException(status_code=500, detail="send message failed")
    return {"ok": True, "chat_name": chat_name}


def _window_manager(request: Request) -> WeChatWindowManager:
    runtime = getattr(request.app.state, "listener_runtime", None)
    receiver = getattr(getattr(runtime, "bot", None), "receiver", None)
    manager = getattr(receiver, "window_manager", None)
    if manager:
        return manager

    manager = getattr(request.app.state, "wechat_window_manager", None)
    if manager is None:
        manager = WeChatWindowManager()
        request.app.state.wechat_window_manager = manager
    return manager


def _write_env_values(values: dict[str, str], path: Path = Path(".env")) -> None:
    existing: dict[str, str] = {}
    order: list[str] = []
    if path.exists():
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            existing[key] = value.strip()
            order.append(key)

    existing.update(values)
    for key, value in values.items():
        os.environ[key] = value
        if key not in order:
            order.append(key)

    content = "\n".join(f"{key}={existing[key]}" for key in order if key in existing)
    path.write_text(content + "\n", encoding="utf-8")
