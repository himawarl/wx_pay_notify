from __future__ import annotations

from typing import Any


def build_payment_payload(parsed: dict[str, Any], *, message_no: str | None, source: str, message_time: str) -> dict[str, Any]:
    payload = dict(parsed)
    payload["message_no"] = message_no
    payload["message_time"] = message_time
    payload["source"] = source
    return payload
