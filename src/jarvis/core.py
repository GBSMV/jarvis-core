"""Conversation orchestration and explicit personal-memory commands."""

from __future__ import annotations

import re
import shlex
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

from jarvis.conversations import ConversationMessage, ConversationStore
from jarvis.memory import Memory, MemoryStore
from jarvis.provider import AIProvider, MockProvider, ProviderError


@dataclass(frozen=True, slots=True)
class ChatResult:
    response: str
    action: str = "reply"
    memories: list[Memory] = field(default_factory=list)
    provider: str = "mock"
    conversation_id: str | None = None


def _take_option(payload: str, name: str) -> tuple[str, str | None]:
    """Remove one --name value option while preserving the rest of the text."""
    pattern = rf"(?:^|\s)--{re.escape(name)}(?:=|\s+)([^\s]+)"
    match = re.search(pattern, payload)
    if not match:
        return payload, None
    remaining = (payload[: match.start()] + " " + payload[match.end() :]).strip()
    return remaining, match.group(1)


def _memory_options(payload: str) -> tuple[str, dict[str, object]]:
    options: dict[str, object] = {}
    for name in ("kind", "importance", "expires-at"):
        payload, value = _take_option(payload, name)
        if value is None:
            continue
        if name == "importance":
            try:
                options["importance"] = int(value)
            except ValueError as exc:
                raise ValueError("--importance must be an integer from 1 to 5.") from exc
        elif name == "expires-at":
            options["expires_at"] = value
        else:
            options["kind"] = value
    return payload.strip(), options


class JarvisCore:
    def __init__(
        self,
        memory: MemoryStore,
        provider: AIProvider | None = None,
        conversations: ConversationStore | None = None,
    ) -> None:
        self.memory = memory
        self.provider = provider or MockProvider()
        self.conversations = conversations

    def handle_message(
        self, message: str, *, conversation_id: str | None = None
    ) -> ChatResult:
        text = message.strip() if isinstance(message, str) else ""
        if not text:
            return ChatResult("Manda uma mensagem com algum conteúdo.", action="error")

        history: list[ConversationMessage] = []
        if self.conversations is not None and conversation_id is not None:
            try:
                conversation_id = self.conversations.validate_id(conversation_id)
                history = self.conversations.get_context(conversation_id)
            except ValueError as exc:
                return ChatResult(str(exc), action="error")

        result = self._handle_message(text, history)
        if (
            self.conversations is not None
            and conversation_id is not None
            and result.action != "error"
            and result.action != "provider_error"
        ):
            try:
                self.conversations.save_turn(
                    conversation_id, text, result.response
                )
            except (OSError, sqlite3.Error, ValueError):
                result = ChatResult(
                    response=(
                        result.response
                        + "\n\nAviso: não consegui salvar este turno no histórico."
                    ),
                    action="history_warning",
                    memories=result.memories,
                    provider=result.provider,
                )

        return ChatResult(
            response=result.response,
            action=result.action,
            memories=result.memories,
            provider=result.provider,
            conversation_id=conversation_id,
        )

    def _handle_message(
        self, text: str, history: list[ConversationMessage]
    ) -> ChatResult:
        if text == "/help":
            return ChatResult(
                "Comandos disponíveis:\n"
                "/remember [--kind tipo] [--importance 1-5] chave=valor — salvar/atualizar\n"
                "/recall [--kind tipo] [termo] — procurar lembranças ativas\n"
                "/memories [--all] [--kind tipo] — listar lembranças\n"
                "/edit chave=novo valor — corrigir uma lembrança\n"
                "/archive chave — arquivar sem apagar\n"
                "/restore chave — reativar uma lembrança\n"
                "/forget chave — apagar permanentemente\n"
                "/export caminho.json — exportar um backup JSON\n"
                "/help — mostrar esta ajuda",
                action="help",
            )

        if text.startswith("/remember "):
            payload = text[len("/remember ") :]
            try:
                payload, options = _memory_options(payload)
                key, separator, value = payload.partition("=")
                if not separator:
                    return ChatResult(
                        "Formato inválido. Use /remember [--kind tipo] chave=valor.",
                        action="error",
                    )
                item = self.memory.save(key, value, **options)
            except ValueError as exc:
                return ChatResult(str(exc), action="error")
            return ChatResult(
                f"Salvo na memória como “{item.key}” ({item.kind}, importância {item.importance}/5).",
                action="memory_saved",
                memories=[item],
            )

        if text == "/recall" or text.startswith("/recall "):
            payload = text[len("/recall") :].strip()
            try:
                payload, options = _memory_options(payload)
                if set(options) - {"kind"}:
                    raise ValueError("Use only --kind when filtering a memory search.")
                kind = options.get("kind")
                if kind is not None and not isinstance(kind, str):
                    raise ValueError("Invalid memory kind.")
                items = self.memory.search(payload, kind=kind)
            except ValueError as exc:
                return ChatResult(str(exc), action="error")
            if not items:
                response = "Não encontrei lembranças ativas correspondentes."
            else:
                lines = [
                    f"- [{item.kind} | importância {item.importance}/5] "
                    f"{item.key}: {item.value}"
                    for item in items
                ]
                response = "O que encontrei na memória:\n" + "\n".join(lines)
            return ChatResult(response, action="memory_recalled", memories=items)

        if text == "/memories" or text.startswith("/memories "):
            payload = text[len("/memories") :].strip()
            include_all = bool(re.search(r"(?:^|\s)--all(?:\s|$)", payload))
            payload = re.sub(r"(?:^|\s)--all(?=\s|$)", " ", payload).strip()
            try:
                payload, options = _memory_options(payload)
                if payload or set(options) - {"kind"}:
                    return ChatResult(
                        "Uso: /memories [--all] [--kind tipo].",
                        action="error",
                    )
                kind = options.get("kind")
                if kind is not None and not isinstance(kind, str):
                    raise ValueError("Invalid memory kind.")
                items = self.memory.list_recent(
                    kind=kind,
                    include_archived=include_all,
                    include_expired=include_all,
                )
            except ValueError as exc:
                return ChatResult(str(exc), action="error")
            if not items:
                response = "Não há lembranças para mostrar com esses filtros."
            else:
                lines = [
                    f"- [{item.status} | {item.kind} | {item.importance}/5] "
                    f"{item.key}: {item.value}"
                    for item in items
                ]
                response = "Lembranças:\n" + "\n".join(lines)
            return ChatResult(response, action="memory_listed", memories=items)

        if text.startswith("/edit "):
            payload = text[len("/edit ") :]
            try:
                payload, options = _memory_options(payload)
                key, separator, value = payload.partition("=")
                if not separator:
                    return ChatResult(
                        "Formato inválido. Use /edit chave=novo valor.",
                        action="error",
                    )
                item = self.memory.update(key, value=value, **options)
            except ValueError as exc:
                return ChatResult(str(exc), action="error")
            if item is None:
                return ChatResult(
                    f"Não encontrei a chave “{key.strip()}”.",
                    action="memory_not_found",
                )
            return ChatResult(
                f"Lembrança “{item.key}” atualizada.",
                action="memory_updated",
                memories=[item],
            )

        if text.startswith("/archive "):
            key = text[len("/archive ") :].strip()
            if not key:
                return ChatResult("Informe a chave: /archive chave.", action="error")
            item = self.memory.update(key, status="archived")
            if item is None:
                return ChatResult(
                    f"Não encontrei a chave “{key}”.", action="memory_not_found"
                )
            return ChatResult(
                f"Arquivei “{key}”. Ela não será usada como contexto ativo.",
                action="memory_archived",
                memories=[item],
            )

        if text.startswith("/restore "):
            key = text[len("/restore ") :].strip()
            if not key:
                return ChatResult("Informe a chave: /restore chave.", action="error")
            item = self.memory.update(key, status="active")
            if item is None:
                return ChatResult(
                    f"Não encontrei a chave “{key}”.", action="memory_not_found"
                )
            return ChatResult(
                f"Reativei “{key}”.", action="memory_restored", memories=[item]
            )

        if text.startswith("/forget "):
            key = text[len("/forget ") :].strip()
            if not key:
                return ChatResult("Informe a chave: /forget chave.", action="error")
            deleted = self.memory.delete(key)
            response = (
                f"Apaguei permanentemente a lembrança “{key}”."
                if deleted
                else f"Não encontrei a chave “{key}”."
            )
            return ChatResult(
                response,
                action="memory_deleted" if deleted else "memory_not_found",
            )

        if text.startswith("/export"):
            try:
                parts = shlex.split(text)
            except ValueError as exc:
                return ChatResult(f"Não consegui ler o caminho: {exc}", action="error")
            if len(parts) != 2 or parts[0] != "/export":
                return ChatResult(
                    "Informe o destino: /export caminho.json.",
                    action="error",
                )
            try:
                destination = Path(parts[1]).expanduser()
                destination.parent.mkdir(parents=True, exist_ok=True)
                with destination.open("x", encoding="utf-8") as output:
                    output.write(self.memory.export_json())
                    output.write("\n")
            except FileExistsError:
                return ChatResult(
                    "O arquivo já existe. Escolha outro nome para não sobrescrever o backup.",
                    action="error",
                )
            except OSError as exc:
                return ChatResult(f"Não consegui exportar o backup: {exc}", action="error")
            return ChatResult(
                f"Backup exportado para {destination.resolve()}.",
                action="memory_exported",
            )

        relevant_memories = self.memory.search(text, limit=5)
        try:
            generate_with_history = getattr(
                self.provider, "generate_reply_with_history", None
            )
            if callable(generate_with_history):
                response = generate_with_history(text, relevant_memories, history)
            else:
                # Keep compatibility with third-party providers implementing v0.3.
                response = self.provider.generate_reply(text, relevant_memories)
        except ProviderError as exc:
            return ChatResult(
                response=f"Não consegui consultar o modelo de IA: {exc}",
                action="provider_error",
                provider=self.provider.name,
            )
        return ChatResult(response=response, provider=self.provider.name)
