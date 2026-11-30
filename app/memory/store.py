"""Local persistent conversation memory for MADINA AI."""
from __future__ import annotations
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

class ConversationMemory:
    """Store recent dialogue locally in SQLite so follow-ups retain context."""
    def __init__(self, database_path: str | Path, max_messages: int = 12) -> None:
        self.database_path = Path(database_path)
        self.max_messages = max(1, int(max_messages))
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS conversation_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open a short-lived connection and always close it after the transaction."""
        connection = sqlite3.connect(self.database_path, timeout=10)
        try:
            connection.execute("PRAGMA busy_timeout = 10000")
            with connection:
                yield connection
        finally:
            connection.close()

    def add_message(self, role: str, content: str) -> None:
        if role not in {"user", "assistant"}:
            raise ValueError("role faqat user yoki assistant bo'lishi mumkin")
        text = content.strip()
        if not text:
            return
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO conversation_messages (role, content) VALUES (?, ?)",
                (role, text[:12000]),
            )
            connection.execute("""
                DELETE FROM conversation_messages
                WHERE id NOT IN (
                    SELECT id FROM conversation_messages ORDER BY id DESC LIMIT ?
                )
            """, (self.max_messages,))

    def recent_messages(self, limit: int | None = None) -> list[dict[str, str]]:
        count = max(1, min(int(limit or self.max_messages), self.max_messages))
        with self._connect() as connection:
            rows = connection.execute("""
                SELECT role, content FROM (
                    SELECT id, role, content FROM conversation_messages
                    ORDER BY id DESC LIMIT ?
                ) ORDER BY id ASC
            """, (count,)).fetchall()
        return [{"role": role, "content": content} for role, content in rows]

    def clear(self) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM conversation_messages")
