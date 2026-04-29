from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Request

from wx_pay_notify.storage.repositories import ChatRepository

router = APIRouter()


@router.get("/api/chats")
def list_chats(request: Request):
    repository = ChatRepository(request.app.state.db)
    return {"items": [asdict(chat) for chat in repository.list_all()]}
