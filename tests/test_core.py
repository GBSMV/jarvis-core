import json

from jarvis.core import JarvisCore
from jarvis.memory import MemoryStore


def build_core(tmp_path):
    return JarvisCore(MemoryStore(tmp_path / "memory.db"))


def test_remember_and_recall(tmp_path):
    core = build_core(tmp_path)

    saved = core.handle_message("/remember project=JARVIS Core")
    assert saved.action == "memory_saved"

    recalled = core.handle_message("/recall JARVIS")
    assert recalled.action == "memory_recalled"
    assert len(recalled.memories) == 1
    assert "JARVIS Core" in recalled.response


def test_structured_remember_and_filtered_recall(tmp_path):
    core = build_core(tmp_path)

    saved = core.handle_message(
        "/remember --kind preference --importance 5 response_style=Português e informal"
    )
    assert saved.action == "memory_saved"
    assert saved.memories[0].kind == "preference"
    assert saved.memories[0].importance == 5

    recalled = core.handle_message("/recall --kind preference informal")
    assert recalled.action == "memory_recalled"
    assert len(recalled.memories) == 1
    assert recalled.memories[0].key == "response_style"


def test_edit_archive_list_and_restore_memory(tmp_path):
    core = build_core(tmp_path)
    core.handle_message("/remember --kind fact project=Old description")

    edited = core.handle_message("/edit project=Updated description")
    assert edited.action == "memory_updated"
    assert edited.memories[0].value == "Updated description"

    archived = core.handle_message("/archive project")
    assert archived.action == "memory_archived"
    assert core.handle_message("/recall Updated").memories == []

    all_items = core.handle_message("/memories --all")
    assert all_items.action == "memory_listed"
    assert all_items.memories[0].status == "archived"

    restored = core.handle_message("/restore project")
    assert restored.action == "memory_restored"
    assert len(core.handle_message("/recall Updated").memories) == 1


def test_export_command_creates_json_backup_without_overwriting(tmp_path):
    core = build_core(tmp_path)
    core.handle_message("/remember --kind project jarvis=Core")
    destination = tmp_path / "backup.json"

    exported = core.handle_message(f'/export "{destination}"')
    assert exported.action == "memory_exported"
    payload = json.loads(destination.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 2
    assert payload["memories"][0]["key"] == "jarvis"

    repeated = core.handle_message(f'/export "{destination}"')
    assert repeated.action == "error"
    assert "já existe" in repeated.response


def test_forget_memory(tmp_path):
    core = build_core(tmp_path)
    core.handle_message("/remember project=JARVIS Core")

    deleted = core.handle_message("/forget project")
    assert deleted.action == "memory_deleted"
    assert core.memory.get("project") is None


def test_regular_message_discloses_simulated_provider(tmp_path):
    core = build_core(tmp_path)

    result = core.handle_message("Olá, JARVIS")

    assert result.provider == "mock"
    assert "modo simulado" in result.response
    assert "nenhum modelo de linguagem" in result.response


def test_empty_message_is_rejected(tmp_path):
    result = build_core(tmp_path).handle_message("   ")
    assert result.action == "error"
