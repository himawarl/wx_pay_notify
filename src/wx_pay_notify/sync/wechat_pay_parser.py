from __future__ import annotations

import re
from typing import Any


def find_value_after_label(msg_list: list[str], label: str, default: str = "") -> str:
    for index, item in enumerate(msg_list or []):
        if item == label:
            return msg_list[index + 1] if index + 1 < len(msg_list) else default
    return default


def find_first_match(msg_list: list[str], pattern: str, default: str = "") -> str:
    for item in msg_list or []:
        if item and re.search(pattern, item):
            return item
    return default


class WeChatPayParser:
    def parse(self, texts: list[str]) -> dict[str, Any]:
        event = "收款到账通知" if "收款到账通知" in texts else (texts[0] if texts else "")
        amount_str = find_value_after_label(texts, "收款金额", "￥0")
        remark = find_value_after_label(texts, "付款方备注", "")
        payment_status_remark = find_value_after_label(texts, "备注", "")
        summary = find_value_after_label(texts, "汇总", "")
        if not summary:
            summary = find_first_match(texts, r"今日第\d+笔收款，共计￥[\d.]+", "")
        ledger = find_first_match(texts, r".*小账本.*", "")

        amount_match = re.search(r"￥\s*([\d.]+)", amount_str or "")
        count_match = re.search(r"第(\d+)笔", summary or "")
        total_match = re.search(r"共计￥\s*([\d.]+)", summary or "")

        return {
            "event": event,
            "currency": "CNY",
            "raw_text": "收到用户 [微信支付] 的消息: " + "|".join(texts) + " 。",
            "amount": float(amount_match.group(1)) if amount_match else 0.0,
            "today_count": int(count_match.group(1)) if count_match else 0,
            "today_total": float(total_match.group(1)) if total_match else 0.0,
            "remark": remark,
            "payment_status_remark": payment_status_remark,
            "ledger": ledger,
        }
