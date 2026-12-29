"""Persistent chat transcripts, deliberately separate from personal memory."""

from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


CONVERSATION_SCHEMA_VERSION = 1
_CONVERSATION_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_MAX_USER_MESSAGE = 4_000
_MAX_ASSISTANT_MESSAGE = 24_000


@dataclass(frozen=True, slots=True)
class ConversationMessage:
    id: int
    conversation_id: str
    role: str
    content: str
    created_at: str


@dataclass(frozen=True, slots=True)
class ConversationSummary:
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int


class ConversationStore:
    """SQLite store for conversation turns; it never writes personal memories."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self._uri = self.db_path == ":memory:"
        if self._uri:
            self._sqlite_path = f"file:jarvis_conversations_{id(self)}?mode=memory&cache=shared"
            self._keeper = sqlite3.connect(self._sqlite_path, uri=True, timeout=5.0)
        else:
            Path(self.db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
            self._sqlite_path = self.db_path
            self._keeper = None
        self._initialize()

    @staticmethod
    def validate_id(conversation_id: str) -> str:
        if not isinstance(conversation_id, str) or not _CONVERSATION_ID.fullmatch(
            conversation_id
        ):
            raise ValueError(
                "conversation_id must contain 1-64 letters, numbers, dots, "
                "underscores or hyphens."
            )
        return conversation_id

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(
            self._sqlite_path, timeout=5.0, uri=self._uri
        )
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("PRAGMA busy_timeout = 5000")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def close(self) -> None:
        """Release the keeper connection for an in-memory database."""
        if self._keeper is not None:
            self._keeper.close()
            self._keeper = None

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS conversation_metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            version_row = connection.execute(
                "SELECT value FROM conversation_metadata WHERE key = 'schema_version'"
            ).fetchone()
            version = int(version_row["value"]) if version_row else 0
            if version > CONVERSATION_SCHEMA_VERSION:
                raise RuntimeError(
                    f"Conversation schema version {version} is newer than supported "
                    f"version {CONVERSATION_SCHEMA_VERSION}."
                )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS conversation_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL
                        REFERENCES conversations(id) ON DELETE CASCADE,
                    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_conversation_messages_recent "
                "ON conversation_messages(conversation_id, id DESC)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_conversations_updated "
                "ON conversations(updated_at DESC)"
            )
            connection.execute(
                """
                INSERT INTO conversation_metadata(key, value)
                VALUES ('schema_version', ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (str(CONVERSATION_SCHEMA_VERSION),),
            )

    def save_turn(
        self, conversation_id: str, user_message: str, assistant_message: str
    ) -> None:
        """Persist a complete turn atomically; failed model calls are not stored."""
        conversation_id = self.validate_id(conversation_id)
        if not isinstance(user_message, str) or not user_message.strip():
            raise ValueError("User message cannot be empty.")
        if len(user_message) > _MAX_USER_MESSAGE:
            raise ValueError("User message exceeds the conversation storage limit.")
        if not isinstance(assistant_message, str) or not assistant_message.strip():
            raise ValueError("Assistant message cannot be empty.")
        if len(assistant_message) > _MAX_ASSISTANT_MESSAGE:
            raise ValueError("Assistant message exceeds the conversation storage limit.")

        now = self._now()
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """
                INSERT OR IGNORE INTO conversations(id, created_at, updated_at)
                VALUES (?, ?, ?)
                """,
                (conversation_id, now, now),
            )
            connection.executemany(
                """
                INSERT INTO conversation_messages(
                    conversation_id, role, content, created_at
                ) VALUES (?, ?, ?, ?)
                """,
                [
                    (conversation_id, "user", user_message.strip(), now),
                    (conversation_id, "assistant", assistant_message.strip(), now),
                ],
            )
            connection.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )

    def get_messages(
        self, conversation_id: str, *, limit: int = 100
    ) -> list[ConversationMessage]:
        conversation_id = self.validate_id(conversation_id)
        try:
            safe_limit = max(1, min(int(limit), 200))
        except (TypeError, ValueError) as exc:
            raise ValueError("Message limit must be an integer.") from exc
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT id, conversation_id, role, content, created_at
                FROM conversation_messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (conversation_id, safe_limit),
            ).fetchall()
        return [
            ConversationMessage(
                id=row["id"],
                conversation_id=row["conversation_id"],
                role=row["role"],
                content=row["content"],
                created_at=row["created_at"],
            )
            for row in reversed(rows)
        ]

    def get_context(
        self,
        conversation_id: str,
        *,
        max_messages: int = 12,
        max_characters: int = 12_000,
    ) -> list[ConversationMessage]:
        """Return the newest complete messages that fit the model context budget."""
        messages = self.get_messages(conversation_id, limit=max_messages)
        selected: list[ConversationMessage] = []
        used = 0
        for message in reversed(messages):
            size = len(message.content)
            if used + size > max_characters:
                break
            selected.append(message)
            used += size
        return list(reversed(selected))

    def list_recent(self, *, limit: int = 50) -> list[ConversationSummary]:
        try:
            safe_limit = max(1, min(int(limit), 100))
        except (TypeError, ValueError) as exc:
            raise ValueError("Conversation limit must be an integer.") from exc
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    c.id,
                    c.created_at,
                    c.updated_at,
                    COALESCE(
                        (SELECT content FROM conversation_messages m
                         WHERE m.conversation_id = c.id AND m.role = 'user'
                         ORDER BY m.id ASC LIMIT 1),
                        ''
                    ) AS title,
                    (SELECT COUNT(*) FROM conversation_messages m
                     WHERE m.conversation_id = c.id) AS message_count
                FROM conversations c
                ORDER BY c.updated_at DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
        return [
            ConversationSummary(
                id=row["id"],
                title=row["title"][:80],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                message_count=row["message_count"],
            )
            for row in rows
        ]

    def exists(self, conversation_id: str) -> bool:
        conversation_id = self.validate_id(conversation_id)
        with self._connection() as connection:
            row = connection.execute(
                "SELECT 1 FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
        return row is not None

    def delete(self, conversation_id: str) -> bool:
        conversation_id = self.validate_id(conversation_id)
        with self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM conversations WHERE id = ?", (conversation_id,)
            )
            return cursor.rowcount > 0
