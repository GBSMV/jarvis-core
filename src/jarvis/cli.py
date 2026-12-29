"""Command-line entry point for JARVIS Core."""

from __future__ import annotations

import argparse
from wsgiref.simple_server import make_server

from jarvis import __version__
from jarvis.config import Settings
from jarvis.core import JarvisCore
from jarvis.memory import MemoryStore
from jarvis.provider import build_provider


def run_chat() -> None:
    settings = Settings.from_env()
    provider = build_provider(settings)
    core = JarvisCore(MemoryStore(settings.db_path), provider=provider)
    print(f"JARVIS Core v{__version__} — provedor: {provider.name}")
    print("Digite /help para ver os comandos ou /exit para sair.")
    while True:
        try:
            message = input("\nVocê> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nEncerrando o JARVIS.")
            break
        if message.lower() in {"/exit", "/quit"}:
            print("Até a próxima.")
            break
        result = core.handle_message(message)
        print(f"JARVIS> {result.response}")


def run_server() -> None:
    from jarvis.api import app

    settings = Settings.from_env()
    address = f"http://{settings.host}:{settings.port}"
    print(f"JARVIS Core API em {address} (Ctrl+C para encerrar).")
    print("Servidor WSGI simples para uso local e testes; mantenha-o em localhost.")
    with make_server(settings.host, settings.port, app) as server:
        server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(prog="jarvis", description="JARVIS Core")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("chat", help="start terminal conversation")
    subparsers.add_parser("serve", help="start the local HTTP API")
    args = parser.parse_args()

    if args.command == "chat":
        run_chat()
    elif args.command == "serve":
        run_server()


if __name__ == "__main__":
    main()
