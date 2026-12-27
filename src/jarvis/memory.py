"""SQLite-backed structured personal memory.

Writes are explicit, records remain user-controlled, and schema upgrades are
performed transactionally without discarding legacy rows.
"""

from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


SCHEMA_VERSION = 2
MEMORY_KINDS = frozenset(
    {"fact", "preference", "project", "episode", "procedure", "note"}
)
MEMORY_SOURCES = frozenset({"user_explicit", "user_approved", "legacy"})
MEMORY_STATUSES = frozenset({"active", "archived"})
_UNSET = object()


@dataclass(frozen=True, slots=True)
class Memory:
    id: int
    key: str
    value: str
    kind: str
    source: str
    importance: int
    status: str
    created_at: str
    updated_at: str
    last_accessed_at: str | None
    expires_at: str | None


class MemoryStore:
    """Persistent SQLite store for personal memories only."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self._uri = self.db_path == ":memory:"
        if self._uri:
            self._sqlite_path = f"file:jarvis_memory_{id(self)}?mode=memory&cache=shared"
            self._keeper = sqlite3.connect(self._sqlite_path, uri=True, timeout=5.0)
        else:
            Path(self.db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
            self._sqlite_path = self.db_path
            self._keeper = None
        self._initialize()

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
        """Release the keeper connection used by an in-memory database."""
        if self._keeper is not None:
            self._keeper.close()
            self._keeper = None

    def _initialize(self) -> None:
        """Create the current schema or migrate the v0.1 table in place."""
        with self._connection() as connection:
            # Make table creation, ALTERs, indexes and user_version one atomic change.
            connection.execute("BEGIN IMMEDIATE")
            version = int(connection.execute("PRAGMA user_version").fetchone()[0])
            if version > SCHEMA_VERSION:
                raise RuntimeError(
                    f"Database schema version {version} is newer than supported "
                    f"version {SCHEMA_VERSION}."
                )

            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT NOT NULL UNIQUE,
                    value TEXT NOT NULL,
                    kind TEXT NOT NULL DEFAULT 'note',
                    source TEXT NOT NULL DEFAULT 'legacy',
                    importance INTEGER NOT NULL DEFAULT 3,
                    status TEXT NOT NULL DEFAULT 'active',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_accessed_at TEXT,
                    expires_at TEXT
                )
                """
            )

            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(memories)").fetchall()
            }
            migrations = (
                ("kind", "ALTER TABLE memories ADD COLUMN kind TEXT NOT NULL DEFAULT 'note'"),
                ("source", "ALTER TABLE memories ADD COLUMN source TEXT NOT NULL DEFAULT 'legacy'"),
                ("importance", "ALTER TABLE memories ADD COLUMN importance INTEGER NOT NULL DEFAULT 3"),
                ("status", "ALTER TABLE memories ADD COLUMN status TEXT NOT NULL DEFAULT 'active'"),
                ("last_accessed_at", "ALTER TABLE memories ADD COLUMN last_accessed_at TEXT"),
                ("expires_at", "ALTER TABLE memories ADD COLUMN expires_at TEXT"),
            )
            for column, statement in migrations:
                if column not in columns:
                    connection.execute(statement)

            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_memories_status_updated "
                "ON memories(status, updated_at DESC)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_memories_kind "
                "ON memories(kind)"
            )
            connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _normalize_text(value: str) -> str:
        return unicodedata.normalize("NFKC", value).casefold()

    @classmethod
    def _tokens(cls, value: str) -> list[str]:
        normalized = cls._normalize_text(value)
        return list(dict.fromkeys(re.findall(r"\w+", normalized, flags=re.UNICODE)))

    @staticmethod
    def _safe_limit(limit: int) -> int:
        try:
            return max(1, min(int(limit), 200))
        except (TypeError, ValueError) as exc:
            raise ValueError("Limit must be an integer.") from exc

    @staticmethod
    def _validate_key_value(key: str, value: str) -> tuple[str, str]:
        if not isinstance(key, str) or not isinstance(value, str):
            raise ValueError("Memory key and value must be strings.")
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
    def _validate_kind(kind: str) -> str:
        if not isinstance(kind, str) or kind not in MEMORY_KINDS:
            allowed = ", ".join(sorted(MEMORY_KINDS))
            raise ValueError(f"Invalid memory kind. Use one of: {allowed}.")
        return kind

    @staticmethod
    def _validate_source(source: str) -> str:
        if not isinstance(source, str) or source not in MEMORY_SOURCES:
            raise ValueError("Invalid memory source.")
        return source

    @staticmethod
    def _validate_importance(importance: int) -> int:
        if isinstance(importance, bool) or not isinstance(importance, int):
            raise ValueError("Importance must be an integer from 1 to 5.")
        if not 1 <= importance <= 5:
            raise ValueError("Importance must be between 1 and 5.")
        return importance

    @staticmethod
    def _validate_status(status: str) -> str:
        if not isinstance(status, str) or status not in MEMORY_STATUSES:
            raise ValueError("Status must be 'active' or 'archived'.")
        return status

    @staticmethod
    def _validate_expiry(expires_at: str | None) -> str | None:
        if expires_at is None:
            return None
        if not isinstance(expires_at, str) or not expires_at.strip():
            raise ValueError("Expiry must be an ISO 8601 timestamp with a timezone.")
        try:
            parsed = datetime.fromisoformat(expires_at.strip().replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(
                "Expiry must be an ISO 8601 timestamp with a timezone."
            ) from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("Expiry timestamp must include a timezone.")
        return parsed.astimezone(timezone.utc).isoformat()

    @staticmethod
    def _from_row(row: sqlite3.Row, accessed_at: str | None = None) -> Memory:
        return Memory(
            id=int(row["id"]),
            key=row["key"],
            value=row["value"],
            kind=row["kind"],
            source=row["source"],
            importance=int(row["importance"]),
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            last_accessed_at=accessed_at or row["last_accessed_at"],
            expires_at=row["expires_at"],
        )

    @staticmethod
    def _touch(connection: sqlite3.Connection, rows: list[sqlite3.Row], now: str) -> None:
        if rows:
            connection.executemany(
                "UPDATE memories SET last_accessed_at = ? WHERE id = ?",
                [(now, int(row["id"])) for row in rows],
            )

    def save(
        self,
        key: str,
        value: str,
        *,
        kind: str | None = None,
        source: str = "user_explicit",
        importance: int | None = None,
        expires_at: str | None | object = _UNSET,
    ) -> Memory:
        """Create or update a memory while preserving omitted metadata."""
        key, value = self._validate_key_value(key, value)
        source = self._validate_source(source)
        if kind is not None:
            kind = self._validate_kind(kind)
        if importance is not None:
            importance = self._validate_importance(importance)
        if expires_at is not _UNSET:
            expires_at = self._validate_expiry(expires_at)  # type: ignore[arg-type]

        now = self._now()
        with self._connection() as connection:
            existing = connection.execute(
                "SELECT id FROM memories WHERE key = ?", (key,)
            ).fetchone()
            if existing is None:
                connection.execute(
                    """
                    INSERT INTO memories (
                        key, value, kind, source, importance, status,
                        created_at, updated_at, last_accessed_at, expires_at
                    )
                    VALUES (?, ?, ?, ?, ?, 'active', ?, ?, NULL, ?)
                    """,
                    (
                        key,
                        value,
                        kind or "note",
                        source,
                        importance if importance is not None else 3,
                        now,
                        now,
                        None if expires_at is _UNSET else expires_at,
                    ),
                )
            else:
                assignments = [
                    "value = ?",
                    "source = ?",
                    "status = 'active'",
                    "updated_at = ?",
                ]
                parameters: list[object] = [value, source, now]
                if kind is not None:
                    assignments.append("kind = ?")
                    parameters.append(kind)
                if importance is not None:
                    assignments.append("importance = ?")
                    parameters.append(importance)
                if expires_at is not _UNSET:
                    assignments.append("expires_at = ?")
                    parameters.append(expires_at)
                parameters.append(key)
                connection.execute(
                    f"UPDATE memories SET {', '.join(assignments)} WHERE key = ?",
                    parameters,
                )
            row = connection.execute(
                "SELECT * FROM memories WHERE key = ?", (key,)
            ).fetchone()
        return self._from_row(row)

    def get(self, key: str) -> Memory | None:
        """Fetch a memory by key, including archived or expired records."""
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM memories WHERE key = ?", (key.strip(),)
            ).fetchone()
            if row is None:
                return None
            now = self._now()
            connection.execute(
                "UPDATE memories SET last_accessed_at = ? WHERE id = ?",
                (now, int(row["id"])),
            )
        return self._from_row(row, accessed_at=now)

    def list_recent(
        self,
        limit: int = 50,
        *,
        kind: str | None = None,
        include_archived: bool = False,
        include_expired: bool = False,
    ) -> list[Memory]:
        safe_limit = self._safe_limit(limit)
        clauses: list[str] = []
        parameters: list[object] = []
        if not include_archived:
            clauses.append("status = 'active'")
        if not include_expired:
            clauses.append("(expires_at IS NULL OR expires_at > ?)")
            parameters.append(self._now())
        if kind is not None:
            clauses.append("kind = ?")
            parameters.append(self._validate_kind(kind))
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        parameters.append(safe_limit)

        with self._connection() as connection:
            rows = connection.execute(
                f"""
                SELECT * FROM memories
                {where}
                ORDER BY updated_at DESC, id DESC
                LIMIT ?
                """,
                parameters,
            ).fetchall()
            now = self._now()
            self._touch(connection, rows, now)
        return [self._from_row(row, accessed_at=now) for row in rows]

    def search(
        self,
        query: str,
        limit: int = 20,
        *,
        kind: str | None = None,
        include_archived: bool = False,
        include_expired: bool = False,
    ) -> list[Memory]:
        """Search by words and rank matches by relevance, importance and recency."""
        if not isinstance(query, str):
            raise ValueError("Search query must be a string.")
        terms = self._tokens(query)
        if not terms:
            return self.list_recent(
                limit,
                kind=kind,
                include_archived=include_archived,
                include_expired=include_expired,
            )

        safe_limit = self._safe_limit(limit)
        clauses: list[str] = []
        parameters: list[object] = []
        if not include_archived:
            clauses.append("status = 'active'")
        if not include_expired:
            clauses.append("(expires_at IS NULL OR expires_at > ?)")
            parameters.append(self._now())
        if kind is not None:
            clauses.append("kind = ?")
            parameters.append(self._validate_kind(kind))
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        with self._connection() as connection:
            rows = connection.execute(
                f"SELECT * FROM memories {where}", parameters
            ).fetchall()

            ranked: list[tuple[int, int, int, str, sqlite3.Row]] = []
            for row in rows:
                key_text = self._normalize_text(row["key"])
                value_text = self._normalize_text(row["value"])
                combined = f"{key_text} {value_text}"
                matches = sum(1 for term in terms if term in combined)
                if matches == 0:
                    continue
                key_matches = sum(1 for term in terms if term in key_text)
                ranked.append(
                    (matches, key_matches, int(row["importance"]), row["updated_at"], row)
                )

            ranked.sort(key=lambda item: item[:4], reverse=True)
            selected = [item[4] for item in ranked[:safe_limit]]
            now = self._now()
            self._touch(connection, selected, now)

        return [self._from_row(row, accessed_at=now) for row in selected]

    def update(
        self,
        key: str,
        *,
        value: str | None = None,
        kind: str | None = None,
        importance: int | None = None,
        status: str | None = None,
        expires_at: str | None | object = _UNSET,
    ) -> Memory | None:
        """Edit selected fields. Passing expires_at=None removes its expiry."""
        key = key.strip() if isinstance(key, str) else ""
        if not key:
            raise ValueError("Memory key cannot be empty.")
        assignments: list[str] = []
        parameters: list[object] = []

        if value is not None:
            _, value = self._validate_key_value(key, value)
            assignments.append("value = ?")
            parameters.append(value)
        if kind is not None:
            assignments.append("kind = ?")
            parameters.append(self._validate_kind(kind))
        if importance is not None:
            assignments.append("importance = ?")
            parameters.append(self._validate_importance(importance))
        if status is not None:
            assignments.append("status = ?")
            parameters.append(self._validate_status(status))
        if expires_at is not _UNSET:
            assignments.append("expires_at = ?")
            parameters.append(self._validate_expiry(expires_at))  # type: ignore[arg-type]

        if not assignments:
            raise ValueError("Provide at least one field to update.")

        assignments.append("updated_at = ?")
        parameters.append(self._now())
        parameters.append(key)
        with self._connection() as connection:
            cursor = connection.execute(
                f"UPDATE memories SET {', '.join(assignments)} WHERE key = ?",
                parameters,
            )
        return self.get(key) if cursor.rowcount else None

    def delete(self, key: str) -> bool:
        """Permanently delete a memory."""
        with self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM memories WHERE key = ?", (key.strip(),)
            )
        return cursor.rowcount > 0

    def export_payload(self) -> dict[str, object]:
        """Return every record, including archived and expired memories."""
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM memories ORDER BY created_at ASC, id ASC"
            ).fetchall()
        return {
            "schema_version": SCHEMA_VERSION,
            "exported_at": self._now(),
            "memories": [asdict(self._from_row(row)) for row in rows],
        }

    def export_json(self) -> str:
        """Serialize a complete, portable JSON backup without writing a file."""
        return json.dumps(self.export_payload(), ensure_ascii=False, indent=2)
