"""Language-model provider contract and a non-AI development provider."""

from __future__ import annotations

from typing import Protocol, Sequence

from jarvis.memory import Memory


class AIProvider(Protocol):
    name: str

    def generate_reply(self, message: str, memories: Sequence[Memory]) -> str:
        """Return an assistant response for a user message."""


class MockProvider:
    """Deterministic placeholder; this class is not a language model."""

    name = "mock"

    def generate_reply(self, message: str, memories: Sequence[Memory]) -> str:
        del memories
        return (
            f"Recebi sua mensagem: {message!r}\n\n"
            "O núcleo está funcionando, mas ainda estou no modo simulado: "
            "nenhum modelo de linguagem está conectado. "
            "Use /remember chave=valor para guardar algo ou /recall para consultar a memória."
        )
