from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from typing import Any

from wx_pay_notify.message.models import ChatSession, MessageCreate, MessageRecord


class ChatRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def get_or_create(self, name: str) -> ChatSession:
        row = self.connection.execute(
            "SELECT id, name, created_at, updated_at FROM chat_sessions WHERE name = ?",
            (name,),
        ).fetchone()
        if row:
            return ChatSession(id=row["id"], name=row["name"], created_at=row["created_at"], updated_at=row["updated_at"])

        cursor = self.connection.execute(
            "INSERT INTO chat_sessions (name) VALUES (?)",
            (name,),
        )
        self.connection.commit()
        return self.get_by_id(cursor.lastrowid)

    def get_by_id(self, chat_id: int) -> ChatSession:
        row = self.connection.execute(
            "SELECT id, name, created_at, updated_at FROM chat_sessions WHERE id = ?",
            (chat_id,),
        ).fetchone()
        if not row:
            raise LookupError(f"Chat session not found: {chat_id}")
        return ChatSession(id=row["id"], name=row["name"], created_at=row["created_at"], updated_at=row["updated_at"])

    def list_all(self) -> list[ChatSession]:
        rows = self.connection.execute(
            """
            SELECT
                c.id,
                c.name,
                c.created_at,
                c.updated_at,
                COUNT(m.id) AS message_count,
                MAX(m.message_time) AS last_message_at
            FROM chat_sessions c
            LEFT JOIN messages m ON m.chat_id = c.id
            GROUP BY c.id
            ORDER BY COALESCE(last_message_at, c.updated_at) DESC
            """
        ).fetchall()
        return [
            ChatSession(
                id=row["id"],
                name=row["name"],
                message_count=row["message_count"],
                last_message_at=row["last_message_at"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
            for row in rows
        ]


class MessageRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def create(self, message: MessageCreate) -> MessageRecord:
        cursor = self.connection.execute(
            """
            INSERT INTO messages (
                chat_id, message_no, sender, message_type, content, raw_text, raw_unread,
                keyword_text, amount, today_count, today_total, remark, ledger,
                screenshot_path, payload_json, notify_status, notify_response,
                error_message, message_time
            ) VALUES (
                :chat_id, :message_no, :sender, :message_type, :content, :raw_text, :raw_unread,
                :keyword_text, :amount, :today_count, :today_total, :remark, :ledger,
                :screenshot_path, :payload_json, :notify_status, :notify_response,
                :error_message, :message_time
            )
            """,
            asdict(message),
        )
        self.connection.execute(
            "UPDATE chat_sessions SET updated_at = datetime('now', 'localtime') WHERE id = ?",
            (message.chat_id,),
        )
        self.connection.commit()
        return self.get(cursor.lastrowid)

    def get(self, message_id: int) -> MessageRecord:
        row = self.connection.execute(
            """
            SELECT m.*, c.name AS chat_name
            FROM messages m
            JOIN chat_sessions c ON c.id = m.chat_id
            WHERE m.id = ?
            """,
            (message_id,),
        ).fetchone()
        if not row:
            raise LookupError(f"Message not found: {message_id}")
        return self._record(row)

    def list(
        self,
        *,
        chat_id: int | None = None,
        keyword: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        message_type: str | None = None,
        notify_status: str | None = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list[MessageRecord]:
        where: list[str] = []
        params: list[Any] = []

        if chat_id:
            where.append("m.chat_id = ?")
            params.append(chat_id)
        if keyword:
            where.append("m.keyword_text LIKE ?")
            params.append(f"%{keyword}%")
        if date_from:
            where.append("date(m.message_time) >= date(?)")
            params.append(date_from)
        if date_to:
            where.append("date(m.message_time) <= date(?)")
            params.append(date_to)
        if message_type:
            where.append("m.message_type = ?")
            params.append(message_type)
        if notify_status:
            where.append("m.notify_status = ?")
            params.append(notify_status)

        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        rows = self.connection.execute(
            f"""
            SELECT m.*, c.name AS chat_name
            FROM messages m
            JOIN chat_sessions c ON c.id = m.chat_id
            {where_sql}
            ORDER BY m.message_time DESC, m.id DESC
            LIMIT ? OFFSET ?
            """,
            (*params, limit, offset),
        ).fetchall()
        return [self._record(row) for row in rows]

    def list_failed(self) -> list[MessageRecord]:
        rows = self.connection.execute(
            """
            SELECT m.*, c.name AS chat_name
            FROM messages m
            JOIN chat_sessions c ON c.id = m.chat_id
            WHERE m.notify_status = 'failed'
            ORDER BY m.message_time ASC, m.id ASC
            """
        ).fetchall()
        return [self._record(row) for row in rows]

    def update_payment_parse(self, message_id: int, payload: dict[str, Any]) -> MessageRecord:
        keyword_parts = [
            payload.get("raw_text", ""),
            payload.get("remark", ""),
            payload.get("ledger", ""),
            payload.get("event", ""),
        ]
        self.connection.execute(
            """
            UPDATE messages
            SET
                amount = ?,
                today_count = ?,
                today_total = ?,
                remark = ?,
                ledger = ?,
                payload_json = ?,
                keyword_text = trim(keyword_text || ' ' || ?)
            WHERE id = ?
            """,
            (
                payload.get("amount"),
                payload.get("today_count"),
                payload.get("today_total"),
                payload.get("remark", ""),
                payload.get("ledger", ""),
                json.dumps(payload, ensure_ascii=False),
                " ".join(str(part) for part in keyword_parts if part),
                message_id,
            ),
        )
        self.connection.commit()
        return self.get(message_id)

    def mark_notify_result(self, message_id: int, status: str, response: Any = "", error_message: str = "") -> None:
        response_text = response if isinstance(response, str) else json.dumps(response, ensure_ascii=False)
        self.connection.execute(
            """
            UPDATE messages
            SET notify_status = ?, notify_response = ?, error_message = ?
            WHERE id = ?
            """,
            (status, response_text, error_message, message_id),
        )
        self.connection.commit()

    def _record(self, row: sqlite3.Row) -> MessageRecord:
        return MessageRecord(
            id=row["id"],
            chat_id=row["chat_id"],
            chat_name=row["chat_name"],
            sender=row["sender"],
            message_type=row["message_type"],
            content=row["content"],
            message_no=row["message_no"],
            raw_text=row["raw_text"],
            raw_unread=row["raw_unread"],
            keyword_text=row["keyword_text"],
            amount=row["amount"],
            today_count=row["today_count"],
            today_total=row["today_total"],
            remark=row["remark"],
            ledger=row["ledger"],
            screenshot_path=row["screenshot_path"],
            payload_json=row["payload_json"],
            notify_status=row["notify_status"],
            notify_response=row["notify_response"],
            error_message=row["error_message"],
            message_time=row["message_time"],
            created_at=row["created_at"],
        )
