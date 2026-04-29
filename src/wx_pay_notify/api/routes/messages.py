from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from wx_pay_notify.notify.client import HttpNotifier
from wx_pay_notify.storage.repositories import ChatRepository, MessageRepository
from wx_pay_notify.utils.logger import get_logger

router = APIRouter()
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[2] / "web" / "templates")
logger = get_logger(__name__)


@router.get("/", include_in_schema=False)
def index():
    return RedirectResponse(url="/messages")


@router.get("/messages", response_class=HTMLResponse)
def messages_page(request: Request):
    chats = ChatRepository(request.app.state.db).list_all()
    return templates.TemplateResponse(
        request,
        "messages.html",
        {
            "chats": chats,
        },
    )


@router.get("/api/messages")
def list_messages(
    request: Request,
    chat_id: int | None = None,
    keyword: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    message_type: str | None = None,
    notify_status: str | None = None,
    limit: int = Query(default=200, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    repository = MessageRepository(request.app.state.db)
    items = repository.list(
        chat_id=chat_id,
        keyword=keyword,
        date_from=date_from,
        date_to=date_to,
        message_type=message_type if message_type != "all" else None,
        notify_status=notify_status if notify_status != "all" else None,
        limit=limit,
        offset=offset,
    )
    return {"items": [asdict(item) for item in items]}


@router.post("/api/messages/retry-failed")
def retry_failed_messages(request: Request):
    repository = MessageRepository(request.app.state.db)
    messages = repository.list_failed()
    result = {"total": len(messages), "success": 0, "failed": 0, "skipped": 0, "items": []}

    for message in messages:
        item_result = _retry_message(request, repository, message.id)
        result["items"].append(item_result)
        result[item_result["status"]] += 1

    return result


@router.post("/api/messages/{message_id}/retry")
def retry_message(request: Request, message_id: int):
    repository = MessageRepository(request.app.state.db)
    return _retry_message(request, repository, message_id)


@router.get("/api/messages/{message_id}")
def get_message(request: Request, message_id: int):
    repository = MessageRepository(request.app.state.db)
    try:
        message = repository.get(message_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    data = asdict(message)
    data["payload"] = message.payload
    return data


def _retry_message(request: Request, repository: MessageRepository, message_id: int) -> dict:
    try:
        message = repository.get(message_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if message.notify_status != "failed":
        return {"id": message.id, "status": "skipped", "reason": "message is not failed"}

    payload = message.payload
    if not payload:
        reason = "message has no payload_json, cannot retry notify"
        repository.mark_notify_result(message.id, "failed", error_message=reason)
        logger.warning("retry skipped id=%s reason=%s", message.id, reason)
        return {"id": message.id, "status": "skipped", "reason": reason}

    settings = request.app.state.settings
    notifier = HttpNotifier(settings.post_url, api_token=settings.api_token)
    try:
        response = notifier.send(payload)
    except Exception as exc:  # noqa: BLE001 - return retry result to UI
        repository.mark_notify_result(message.id, "failed", error_message=str(exc))
        logger.exception("retry notify failed id=%s", message.id)
        return {"id": message.id, "status": "failed", "reason": str(exc)}

    repository.mark_notify_result(message.id, "success", response=response)
    logger.info("retry notify success id=%s", message.id)
    return {"id": message.id, "status": "success"}
