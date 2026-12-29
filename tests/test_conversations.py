import pytest

from jarvis.conversations import ConversationStore


def test_save_and_read_turns_in_order_and_after_reopen(tmp_path):
    database = tmp_path / "conversations.db"
    store = ConversationStore(database)

    store.save_turn("chat-1", "Oi, JARVIS.", "Olá! Como posso ajudar?")
    store.save_turn("chat-1", "Lembra do projeto?", "Sim, estamos construindo o JARVIS.")

    messages = store.get_messages("chat-1")
    assert [item.role for item in messages] == [
        "user",
        "assistant",
        "user",
        "assistant",
    ]
    assert messages[0].content == "Oi, JARVIS."
    assert messages[-1].content == "Sim, estamos construindo o JARVIS."

    reopened = ConversationStore(database)
    assert len(reopened.get_messages("chat-1")) == 4
    assert reopened.exists("chat-1")


def test_context_keeps_newest_complete_messages_within_budget(tmp_path):
    store = ConversationStore(tmp_path / "context.db")
    store.save_turn("ctx", "pergunta antiga", "resposta antiga")
    store.save_turn("ctx", "pergunta recente", "resposta recente")

    context = store.get_context("ctx", max_messages=4, max_characters=30)
    assert [item.content for item in context] == [
        "pergunta recente",
        "resposta recente",
    ]


def test_list_and_delete_conversations_cascade_messages(tmp_path):
    store = ConversationStore(tmp_path / "list.db")
    store.save_turn("first", "Primeira conversa", "Resposta 1")
    store.save_turn("second", "Segunda conversa", "Resposta 2")

    items = store.list_recent()
    assert {item.id for item in items} == {"first", "second"}
    assert all(item.message_count == 2 for item in items)

    assert store.delete("first") is True
    assert store.delete("first") is False
    assert store.get_messages("first") == []
    assert not store.exists("first")


def test_turn_validation_happens_before_writing(tmp_path):
    store = ConversationStore(tmp_path / "validation.db")

    with pytest.raises(ValueError, match="conversation_id"):
        store.save_turn("../unsafe", "Oi", "Olá")
    with pytest.raises(ValueError, match="cannot be empty"):
        store.save_turn("valid", " ", "Olá")
    with pytest.raises(ValueError, match="cannot be empty"):
        store.save_turn("valid", "Oi", " ")

    assert store.list_recent() == []


def test_in_memory_conversation_database_stays_available_between_operations():
    store = ConversationStore(":memory:")
    store.save_turn("temporary", "Oi", "Olá")
    assert len(store.get_messages("temporary")) == 2
    store.close()
