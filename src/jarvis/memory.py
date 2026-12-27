"""SQLite-backed memory store. Memories are written only on explicit request."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


@dataclass(frozen=True, slots=True)
class Memory:
    key: str
    value: str
    created_at: str
    updated_at: str


class MemoryStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT NOT NULL UNIQUE,
                    value TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _validate(key: str, value: str) -> tuple[str, str]:
        normalized_key = key.strip()
        normalized_value = value.strip()
        if not normalized_key:
            raise ValueError("Memory key cannot be empty.")
        if not normalized_value:
            raise ValueError("Memory value cannot be empty.")
        if len(normalized_key) > 100:
            raise ValueError("Memory key cannot exceed 100 characters.")
        if len(normalized_value) > 2000:
            raise ValueError("Memory value cannot exceed 2000 characters.")
        return normalized_key, normalized_value

    @staticmethod
    def _from_row(row: sqlite3.Row) -> Memory:
        return Memory(
            key=row["key"],
            value=row["value"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def save(self, key: str, value: str) -> Memory:
        key, value = self._validate(key, value)
        now = self._now()
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO memories (key, value, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = excluded.updated_at
                """,
                (key, value, now, now),
            )
            row = connection.execute(
                "SELECT key, value, created_at, updated_at FROM memories WHERE key = ?",
                (key,),
            ).fetchone()
        return self._from_row(row)

    def get(self, key: str) -> Memory | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT key, value, created_at, updated_at FROM memories WHERE key = ?",
                (key.strip(),),
            ).fetchone()
        return self._from_row(row) if row else None

    def list_recent(self, limit: int = 50) -> list[Memory]:
        safe_limit = max(1, min(int(limit), 200))
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT key, value, created_at, updated_at
                FROM memories
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
        return [self._from_row(row) for row in rows]

    def search(self, query: str, limit: int = 20) -> list[Memory]:
        normalized_query = query.strip().lower()
        if not normalized_query:
            return self.list_recent(limit=limit)
        safe_limit = max(1, min(int(limit), 200))
        pattern = f"%{normalized_query}%"
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT key, value, created_at, updated_at
                FROM memories
                WHERE lower(key) LIKE ? OR lower(value) LIKE ?
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (pattern, pattern, safe_limit),
            ).fetchall()
        return [self._from_row(row) for row in rows]

    def delete(self, key: str) -> bool:
        with self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM memories WHERE key = ?",
                (key.strip(),),
            )
        return cursor.rowcount > 0
