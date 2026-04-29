SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS chat_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL,
    message_no TEXT,
    sender TEXT NOT NULL,
    message_type TEXT NOT NULL DEFAULT 'unknown',
    content TEXT NOT NULL DEFAULT '',
    raw_text TEXT NOT NULL DEFAULT '',
    raw_unread TEXT NOT NULL DEFAULT '',
    keyword_text TEXT NOT NULL DEFAULT '',
    amount REAL,
    today_count INTEGER,
    today_total REAL,
    remark TEXT NOT NULL DEFAULT '',
    ledger TEXT NOT NULL DEFAULT '',
    screenshot_path TEXT,
    payload_json TEXT,
    notify_status TEXT NOT NULL DEFAULT 'pending',
    notify_response TEXT NOT NULL DEFAULT '',
    error_message TEXT NOT NULL DEFAULT '',
    message_time TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (chat_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_messages_chat_id ON messages(chat_id);
CREATE INDEX IF NOT EXISTS idx_messages_message_no ON messages(message_no);
CREATE INDEX IF NOT EXISTS idx_messages_type ON messages(message_type);
CREATE INDEX IF NOT EXISTS idx_messages_notify_status ON messages(notify_status);
CREATE INDEX IF NOT EXISTS idx_messages_message_time ON messages(message_time);
CREATE INDEX IF NOT EXISTS idx_messages_keyword_text ON messages(keyword_text);
"""
