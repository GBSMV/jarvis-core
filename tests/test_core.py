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
