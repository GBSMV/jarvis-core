import json
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from jarvis.memory import MemoryStore


def test_save_get_and_update_memory(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")

    saved = store.save(
        "favorite_language",
        "Python",
        kind="preference",
        importance=4,
    )
    assert saved.key == "favorite_language"
    assert saved.kind == "preference"
    assert saved.source == "user_explicit"
    assert saved.importance == 4
    assert store.get("favorite_language").value == "Python"

    updated = store.save("favorite_language", "Python and Rust")
    current = store.get("favorite_language")
    assert updated.created_at == saved.created_at
    assert current.value == "Python and Rust"
    assert current.kind == "preference"
    assert current.importance == 4


def test_search_uses_multiple_terms_and_relevance(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    store.save("project", "Building JARVIS Core", kind="project", importance=4)
    store.save("assistant", "Building a personal assistant", kind="project", importance=3)
    store.save("sport", "Volleyball", kind="fact", importance=5)

    results = store.search("building JARVIS")
    assert [item.key for item in results] == ["project", "assistant"]
    assert store.search("JARVIS", kind="fact") == []


def test_search_hides_archived_and_expired_by_default(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    store.save("temporary", "Old reminder", expires_at=past)
    store.save("archived", "Old project")
    store.update("archived", status="archived")

    assert store.search("reminder") == []
    assert store.search("project") == []
    assert [item.key for item in store.search("reminder", include_expired=True)] == [
        "temporary"
    ]
    assert [item.key for item in store.search("project", include_archived=True)] == [
        "archived"
    ]


def test_update_archive_restore_and_clear_expiry(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    future = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    store.save("profile", "Old value", expires_at=future)

    updated = store.update(
        "profile",
        value="Corrected value",
        kind="fact",
        importance=5,
        expires_at=None,
    )
    assert updated.value == "Corrected value"
    assert updated.kind == "fact"
    assert updated.importance == 5
    assert updated.expires_at is None

    archived = store.update("profile", status="archived")
    assert archived.status == "archived"
    assert store.search("Corrected") == []

    restored = store.update("profile", status="active")
    assert restored.status == "active"
    assert len(store.search("Corrected")) == 1


def test_legacy_database_migrates_without_losing_data(tmp_path):
    database = tmp_path / "legacy.db"
    created = "2025-03-01T10:00:00+00:00"
    updated = "2025-03-02T11:30:00+00:00"
    with sqlite3.connect(database) as connection:
        connection.execute(
            """
            CREATE TABLE memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT NOT NULL UNIQUE,
                value TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "INSERT INTO memories(key, value, created_at, updated_at) VALUES (?, ?, ?, ?)",
            ("project", "JARVIS Core", created, updated),
        )
        connection.execute("PRAGMA user_version = 0")

    store = MemoryStore(database)
    item = store.get("project")

    assert item is not None
    assert item.value == "JARVIS Core"
    assert item.created_at == created
    assert item.updated_at == updated
    assert item.kind == "note"
    assert item.source == "legacy"
    assert item.importance == 3
    assert item.status == "active"
    assert item.expires_at is None

    with sqlite3.connect(database) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 2
        assert connection.execute("SELECT COUNT(*) FROM memories").fetchone()[0] == 1

    # Reopening an already migrated database must be safe and idempotent.
    again = MemoryStore(database)
    assert again.get("project").value == "JARVIS Core"


def test_export_contains_all_records_and_metadata(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    store.save("preference", "Portuguese", kind="preference", importance=5)
    store.save("old", "Archived item")
    store.update("old", status="archived")

    payload = json.loads(store.export_json())
    assert payload["schema_version"] == 2
    assert len(payload["memories"]) == 2
    exported = {item["key"]: item for item in payload["memories"]}
    assert exported["preference"]["kind"] == "preference"
    assert exported["preference"]["source"] == "user_explicit"
    assert exported["old"]["status"] == "archived"


def test_delete_and_reject_invalid_memory_fields(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    store.save("project", "Building JARVIS")

    assert store.delete("project") is True
    assert store.delete("project") is False

    with pytest.raises(ValueError, match="key"):
        store.save(" ", "value")
    with pytest.raises(ValueError, match="kind"):
        store.save("bad_kind", "value", kind="unknown")
    with pytest.raises(ValueError, match="between 1 and 5"):
        store.save("bad_importance", "value", importance=6)
    with pytest.raises(ValueError, match="timezone"):
        store.save("bad_expiry", "value", expires_at="2030-01-01T00:00:00")


def test_in_memory_database_survives_between_operations():
    store = MemoryStore(":memory:")
    saved = store.save("session", "in-memory SQLite works")
    assert store.get("session").value == saved.value
    assert store.search("SQLite")[0].key == "session"
    store.close()
