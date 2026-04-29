from __future__ import annotations


def runtime_id_to_message_no(sender: str, runtime_id: list[int] | tuple[int, ...] | None) -> str:
    if not runtime_id:
        return sender
    last_element = runtime_id[-1]
    return f"{sender}:{hex(last_element & 0xFFFFFFFF)}"
