"""Conversation orchestration and explicit memory commands."""

from __future__ import annotations

from dataclasses import dataclass, field

from jarvis.memory import Memory, MemoryStore
from jarvis.provider import AIProvider, MockProvider


@dataclass(frozen=True, slots=True)
class ChatResult:
    response: str
    action: str = "reply"
    memories: list[Memory] = field(default_factory=list)
    provider: str = "mock"


class JarvisCore:
    def __init__(
        self,
        memory: MemoryStore,
        provider: AIProvider | None = None,
    ) -> None:
        self.memory = memory
        self.provider = provider or MockProvider()

    def handle_message(self, message: str) -> ChatResult:
        text = message.strip()
        if not text:
            return ChatResult("Manda uma mensagem com algum conteúdo.", action="error")

        if text == "/help":
            return ChatResult(
                "Comandos disponíveis:\n"
                "/remember chave=valor — salvar uma lembrança\n"
                "/recall [termo] — procurar lembranças\n"
                "/forget chave — apagar uma lembrança\n"
                "/help — mostrar esta ajuda",
                action="help",
            )

        if text.startswith("/remember "):
            payload = text[len("/remember ") :]
            key, separator, value = payload.partition("=")
            if not separator:
                return ChatResult(
                    "Formato inválido. Use /remember chave=valor.",
                    action="error",
                )
            try:
                item = self.memory.save(key, value)
            except ValueError as exc:
                return ChatResult(str(exc), action="error")
            return ChatResult(
                f"Salvo na memória com a chave “{item.key}”.",
                action="memory_saved",
                memories=[item],
            )

        if text == "/recall" or text.startswith("/recall "):
            query = text[len("/recall") :].strip()
            items = self.memory.search(query)
            if not items:
                response = "Não encontrei lembranças correspondentes."
            else:
                lines = [f"- {item.key}: {item.value}" for item in items]
                response = "O que encontrei na memória:\n" + "\n".join(lines)
            return ChatResult(response, action="memory_recalled", memories=items)

        if text.startswith("/forget "):
            key = text[len("/forget ") :].strip()
            if not key:
                return ChatResult("Informe a chave: /forget chave.", action="error")
            deleted = self.memory.delete(key)
            response = (
                f"Apaguei a lembrança “{key}”."
                if deleted
                else f"Não encontrei a chave “{key}”."
            )
            return ChatResult(
                response,
                action="memory_deleted" if deleted else "memory_not_found",
            )

        relevant_memories = self.memory.search(text, limit=5)
        response = self.provider.generate_reply(text, relevant_memories)
        return ChatResult(response=response, provider=self.provider.name)
