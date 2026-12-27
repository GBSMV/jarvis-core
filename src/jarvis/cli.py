"""Command-line entry point for JARVIS Core."""

from __future__ import annotations

import argparse

from jarvis.config import Settings
from jarvis.core import JarvisCore
from jarvis.memory import MemoryStore


def run_chat() -> None:
    settings = Settings.from_env()
    core = JarvisCore(MemoryStore(settings.db_path))
    print("JARVIS Core v0.1 — modo simulado")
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
    import uvicorn

    settings = Settings.from_env()
    uvicorn.run(
        "jarvis.api:app",
        host=settings.host,
        port=settings.port,
        reload=False,
        log_level="info",
    )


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
