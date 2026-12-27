from jarvis.memory import MemoryStore


def test_save_get_and_update_memory(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")

    saved = store.save("favorite_language", "Python")
    assert saved.key == "favorite_language"
    assert store.get("favorite_language").value == "Python"

    updated = store.save("favorite_language", "Python and Rust")
    assert updated.created_at == saved.created_at
    assert store.get("favorite_language").value == "Python and Rust"


def test_search_and_delete_memory(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    store.save("project", "Building JARVIS Core")
    store.save("sport", "Volleyball")

    results = store.search("jarvis")
    assert [item.key for item in results] == ["project"]

    assert store.delete("project") is True
    assert store.delete("project") is False
    assert store.search("jarvis") == []


def test_reject_empty_memory(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")

    try:
        store.save(" ", "value")
    except ValueError as exc:
        assert "key" in str(exc).lower()
    else:
        raise AssertionError("Expected empty key to be rejected.")
