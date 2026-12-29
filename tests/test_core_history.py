from jarvis.conversations import ConversationStore
from jarvis.core import JarvisCore
from jarvis.memory import MemoryStore


class HistoryAwareProvider:
    name = "history-test"

    def __init__(self):
        self.histories = []

    def generate_reply(self, message, memories):
        del memories
        return f"reply: {message}"

    def generate_reply_with_history(self, message, memories, history):
        del memories
        self.histories.append(list(history))
        if history:
            return f"Você disse antes: {history[-1].content}"
        return f"reply: {message}"


def test_core_persists_turns_and_supplies_previous_context(tmp_path):
    memory = MemoryStore(tmp_path / "memory.db")
    conversations = ConversationStore(tmp_path / "conversations.db")
    provider = HistoryAwareProvider()
    core = JarvisCore(memory, provider=provider, conversations=conversations)

    first = core.handle_message("Meu projeto se chama JARVIS.", conversation_id="gabriel")
    second = core.handle_message("Como eu chamei meu projeto?", conversation_id="gabriel")

    assert first.conversation_id == "gabriel"
    assert first.response == "reply: Meu projeto se chama JARVIS."
    assert second.conversation_id == "gabriel"
    assert second.response == "Você disse antes: reply: Meu projeto se chama JARVIS."
    assert len(provider.histories) == 2
    assert provider.histories[0] == []
    assert [item.role for item in provider.histories[1]] == ["user", "assistant"]
    assert len(conversations.get_messages("gabriel")) == 4


def test_provider_failure_does_not_store_an_incomplete_turn(tmp_path):
    from jarvis.provider import ProviderError

    class FailingProvider:
        name = "failing"

        def generate_reply(self, message, memories):
            raise ProviderError("indisponível")

    conversations = ConversationStore(tmp_path / "conversations.db")
    core = JarvisCore(
        MemoryStore(tmp_path / "memory.db"),
        provider=FailingProvider(),
        conversations=conversations,
    )

    result = core.handle_message("Oi", conversation_id="failure")

    assert result.action == "provider_error"
    assert conversations.get_messages("failure") == []
