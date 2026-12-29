"""Command-line entry point for JARVIS Core."""

from __future__ import annotations

import argparse
from uuid import uuid4
from wsgiref.simple_server import make_server

from jarvis import __version__
from jarvis.config import Settings
from jarvis.conversations import ConversationStore
from jarvis.core import JarvisCore
from jarvis.memory import MemoryStore
from jarvis.provider import MockProvider, build_provider


def run_doctor() -> int:
    """Validate local provider configuration without making a network request."""
    print(f"JARVIS Doctor — Core v{__version__}")
    try:
        settings = Settings.from_env()
        provider = build_provider(settings)
    except ValueError as exc:
        print(f"Configuração inválida: {exc}")
        print("Nenhuma credencial foi exibida. Revise as variáveis de ambiente.")
        return 2

    if isinstance(provider, MockProvider):
        print("Provedor: mock (simulado)")
        print("Estado: núcleo pronto; nenhum modelo de linguagem está conectado.")
        print("Para usar IA real, configure um servidor local ou serviço compatível.")
        return 0

    print(f"Provedor: {provider.name}")
    print(f"Modelo: {settings.ai_model}")
    if settings.ai_api_key:
        print("Credencial: presente (conteúdo oculto)")
    elif provider.name == "llama.cpp":
        print("Credencial: não necessária (servidor local)")
    else:
        print("Credencial: ausente")
    endpoint_kind = "HTTP local" if provider.name == "llama.cpp" else "HTTPS/local"
    print(f"Endpoint: configuração {endpoint_kind} validada")
    print(
        "Estado: configuração local válida. Este diagnóstico não testa a rede, "
        "a disponibilidade do servidor ou do modelo."
    )
    return 0


def run_chat() -> None:
    settings = Settings.from_env()
    provider = build_provider(settings)
    conversations = ConversationStore(settings.conversations_db_path)
    core = JarvisCore(
        MemoryStore(settings.db_path),
        provider=provider,
        conversations=conversations,
    )
    conversation_id = "main"
    print(f"JARVIS Core v{__version__} — provedor: {provider.name}")
    print(
        "Digite /help para ver os comandos, /history para ver esta conversa, "
        "/new-chat para iniciar outra ou /exit para sair."
    )
    while True:
        try:
            message = input("\nVocê> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nEncerrando o JARVIS.")
            break
        if message.lower() in {"/exit", "/quit"}:
            print("Até a próxima.")
            break
        if message == "/new-chat":
            conversation_id = uuid4().hex
            print(f"Nova conversa iniciada: {conversation_id}")
            continue
        if message == "/history":
            history = conversations.get_messages(conversation_id, limit=40)
            if not history:
                print("JARVIS> Ainda não há mensagens nesta conversa.")
            else:
                for item in history:
                    speaker = "Você" if item.role == "user" else "JARVIS"
                    print(f"{speaker}> {item.content}")
            continue
        if message == "/conversations":
            items = conversations.list_recent(limit=20)
            if not items:
                print("JARVIS> Ainda não há conversas salvas.")
            else:
                for item in items:
                    title = item.title or "(sem título)"
                    print(
                        f"- {item.id} | {item.message_count} mensagens | "
                        f"{title}"
                    )
            continue
        if message.startswith("/use "):
            selected = message[len("/use ") :].strip()
            try:
                selected = conversations.validate_id(selected)
            except ValueError as exc:
                print(f"JARVIS> {exc}")
                continue
            if not conversations.exists(selected):
                print("JARVIS> Não encontrei essa conversa.")
                continue
            conversation_id = selected
            print(f"Conversa ativa: {conversation_id}")
            continue

        result = core.handle_message(message, conversation_id=conversation_id)
        print(f"JARVIS> {result.response}")


def run_server() -> None:
    from jarvis.api import app

    settings = Settings.from_env()
    address = f"http://{settings.host}:{settings.port}"
    print(f"JARVIS Core API em {address} (Ctrl+C para encerrar).")
    if settings.host not in {"localhost", "127.0.0.1", "::1"}:
        print(
            "ATENÇÃO: acesso pela rede local ativo; use apenas Wi-Fi confiável. "
            "HTTP não criptografa o tráfego."
        )
    else:
        print("Servidor WSGI simples para uso local e testes; mantenha-o em localhost.")
    with make_server(settings.host, settings.port, app) as server:
        server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(prog="jarvis", description="JARVIS Core")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("chat", help="start terminal conversation")
    subparsers.add_parser("serve", help="start the local HTTP API")
    subparsers.add_parser("doctor", help="validate provider configuration locally")
    args = parser.parse_args()

    if args.command == "chat":
        run_chat()
    elif args.command == "serve":
        run_server()
    elif args.command == "doctor":
        raise SystemExit(run_doctor())


if __name__ == "__main__":
    main()
