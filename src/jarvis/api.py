"""Small, dependency-free WSGI HTTP API for JARVIS Core."""

from __future__ import annotations

import json
import secrets
from dataclasses import asdict
from http import HTTPStatus
from typing import Any, Callable
from urllib.parse import parse_qs, unquote
from uuid import uuid4

from jarvis import __version__
from jarvis.config import Settings
from jarvis.conversations import ConversationStore
from jarvis.core import JarvisCore
from jarvis.memory import MemoryStore
from jarvis.provider import build_provider


settings = Settings.from_env()
memory_store = MemoryStore(settings.db_path)
conversation_store = ConversationStore(settings.conversations_db_path)
jarvis = JarvisCore(
    memory_store,
    provider=build_provider(settings),
    conversations=conversation_store,
)

_MAX_BODY_BYTES = 16_384
_JSON_HEADERS = [
    ("Content-Type", "application/json; charset=utf-8"),
    ("Cache-Control", "no-store"),
]


def _json_response(
    start_response: Callable[..., Any],
    status: HTTPStatus,
    payload: dict[str, Any],
    extra_headers: list[tuple[str, str]] | None = None,
) -> list[bytes]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = [*_JSON_HEADERS, ("Content-Length", str(len(body)))]
    if extra_headers:
        headers.extend(extra_headers)
    start_response(f"{status.value} {status.phrase}", headers)
    return [body]


def _error(
    start_response: Callable[..., Any],
    status: HTTPStatus,
    detail: str,
    extra_headers: list[tuple[str, str]] | None = None,
) -> list[bytes]:
    return _json_response(start_response, status, {"detail": detail}, extra_headers)


def _read_json(environ: dict[str, Any]) -> dict[str, Any]:
    raw_length = environ.get("CONTENT_LENGTH", "")
    try:
        content_length = int(raw_length or "0")
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid Content-Length header.") from exc

    if content_length < 0:
        raise ValueError("Invalid Content-Length header.")
    if content_length > _MAX_BODY_BYTES:
        raise OverflowError("Request body is too large.")

    stream = environ.get("wsgi.input")
    if stream is None:
        raise ValueError("Request body is missing.")
    raw_body = stream.read(content_length)
    if len(raw_body) != content_length:
        raise ValueError("Request body is incomplete.")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Request body must contain valid UTF-8 JSON.") from exc

    if not isinstance(payload, dict):
        raise ValueError("JSON body must be an object.")
    return payload


def _text_field(payload: dict[str, Any], name: str, maximum: int) -> str:
    value = payload.get(name)
    if not isinstance(value, str):
        raise ValueError(f"'{name}' must be a string.")
    if not 1 <= len(value) <= maximum:
        raise ValueError(f"'{name}' must contain between 1 and {maximum} characters.")
    return value


def _optional_bool(query: dict[str, list[str]], name: str) -> bool:
    value = query.get(name, ["false"])[0].strip().casefold()
    if value in {"1", "true", "yes"}:
        return True
    if value in {"0", "false", "no", ""}:
        return False
    raise ValueError(f"Query parameter '{name}' must be true or false.")


def _authorized(environ: dict[str, Any]) -> bool:
    expected = settings.api_key
    if expected is None:
        return True
    supplied = environ.get("HTTP_X_API_KEY")
    return isinstance(supplied, str) and secrets.compare_digest(supplied, expected)


def app(environ: dict[str, Any], start_response: Callable[..., Any]) -> list[bytes]:
    """WSGI application exposing the local JARVIS API."""
    method = str(environ.get("REQUEST_METHOD", "GET")).upper()
    path = str(environ.get("PATH_INFO", "/")) or "/"

    if not (method == "GET" and path == "/health") and not _authorized(environ):
        return _error(start_response, HTTPStatus.UNAUTHORIZED, "Invalid or missing API key.")

    if path == "/health":
        if method != "GET":
            return _error(
                start_response,
                HTTPStatus.METHOD_NOT_ALLOWED,
                "Method not allowed.",
                [("Allow", "GET")],
            )
        return _json_response(
            start_response,
            HTTPStatus.OK,
            {
                "status": "ok",
                "name": "JARVIS Core",
                "version": __version__,
                "provider": jarvis.provider.name,
                "mode": (\n                    "simulated" if jarvis.provider.name == "mock"\n                    else "local" if jarvis.provider.name == "llama.cpp"\n                    else "remote"\n                ),
                "conversation_history": "sqlite",
            },
        )

    if path == "/chat":
        if method != "POST":
            return _error(
                start_response,
                HTTPStatus.METHOD_NOT_ALLOWED,
                "Method not allowed.",
                [("Allow", "POST")],
            )
        try:
            payload = _read_json(environ)
            unknown = set(payload) - {"message", "conversation_id"}
            if unknown:
                raise ValueError("Unknown field(s): " + ", ".join(sorted(unknown)) + ".")
            message = _text_field(payload, "message", 4000)
            conversation_id = payload.get("conversation_id")
            if conversation_id is None:
                conversation_id = uuid4().hex
            else:
                if not isinstance(conversation_id, str):
                    raise ValueError("'conversation_id' must be a string.")
                conversation_id = ConversationStore.validate_id(conversation_id)
        except OverflowError as exc:
            return _error(start_response, HTTPStatus.REQUEST_ENTITY_TOO_LARGE, str(exc))
        except ValueError as exc:
            return _error(start_response, HTTPStatus.UNPROCESSABLE_ENTITY, str(exc))

        result = jarvis.handle_message(message, conversation_id=conversation_id)
        return _json_response(
            start_response,
            HTTPStatus.OK,
            {
                "response": result.response,
                "action": result.action,
                "provider": result.provider,
                "conversation_id": result.conversation_id,
                "memories": [asdict(item) for item in result.memories],
            },
        )

    if path == "/conversations":
        if method != "GET":
            return _error(
                start_response,
                HTTPStatus.METHOD_NOT_ALLOWED,
                "Method not allowed.",
                [("Allow", "GET")],
            )
        query = parse_qs(str(environ.get("QUERY_STRING", "")), keep_blank_values=True)
        try:
            limit = int(query.get("limit", ["50"])[0])
            items = conversation_store.list_recent(limit=limit)
        except ValueError as exc:
            return _error(start_response, HTTPStatus.UNPROCESSABLE_ENTITY, str(exc))
        return _json_response(
            start_response,
            HTTPStatus.OK,
            {"count": len(items), "conversations": [asdict(item) for item in items]},
        )

    conversation_prefix = "/conversations/"
    if path.startswith(conversation_prefix):
        conversation_id = unquote(path[len(conversation_prefix) :]).strip()
        try:
            conversation_id = ConversationStore.validate_id(conversation_id)
        except ValueError as exc:
            return _error(start_response, HTTPStatus.UNPROCESSABLE_ENTITY, str(exc))

        if method == "GET":
            if not conversation_store.exists(conversation_id):
                return _error(start_response, HTTPStatus.NOT_FOUND, "Conversation not found.")
            query = parse_qs(str(environ.get("QUERY_STRING", "")), keep_blank_values=True)
            try:
                limit = int(query.get("limit", ["100"])[0])
                messages = conversation_store.get_messages(conversation_id, limit=limit)
            except ValueError as exc:
                return _error(start_response, HTTPStatus.UNPROCESSABLE_ENTITY, str(exc))
            return _json_response(
                start_response,
                HTTPStatus.OK,
                {
                    "conversation_id": conversation_id,
                    "count": len(messages),
                    "messages": [asdict(item) for item in messages],
                },
            )

        if method == "DELETE":
            if not conversation_store.delete(conversation_id):
                return _error(start_response, HTTPStatus.NOT_FOUND, "Conversation not found.")
            return _json_response(
                start_response,
                HTTPStatus.OK,
                {"deleted": True, "conversation_id": conversation_id},
            )

        return _error(
            start_response,
            HTTPStatus.METHOD_NOT_ALLOWED,
            "Method not allowed.",
            [("Allow", "GET, DELETE")],
        )

    if path == "/memories/export":
        if method != "GET":
            return _error(
                start_response,
                HTTPStatus.METHOD_NOT_ALLOWED,
                "Method not allowed.",
                [("Allow", "GET")],
            )
        return _json_response(start_response, HTTPStatus.OK, memory_store.export_payload())

    if path == "/memories":
        if method == "GET":
            query = parse_qs(str(environ.get("QUERY_STRING", "")), keep_blank_values=True)
            search_text = query.get("q", [""])[0]
            kind = query.get("kind", [None])[0]
            try:
                limit = int(query.get("limit", ["50"])[0])
                include_archived = _optional_bool(query, "include_archived")
                include_expired = _optional_bool(query, "include_expired")
                if search_text.strip():
                    items = memory_store.search(
                        search_text,
                        limit=limit,
                        kind=kind,
                        include_archived=include_archived,
                        include_expired=include_expired,
                    )
                else:
                    items = memory_store.list_recent(
                        limit=limit,
                        kind=kind,
                        include_archived=include_archived,
                        include_expired=include_expired,
                    )
            except ValueError as exc:
                return _error(start_response, HTTPStatus.UNPROCESSABLE_ENTITY, str(exc))
            return _json_response(
                start_response,
                HTTPStatus.OK,
                {"count": len(items), "memories": [asdict(item) for item in items]},
            )

        if method == "POST":
            try:
                payload = _read_json(environ)
                allowed = {"key", "value", "kind", "importance", "expires_at"}
                unknown = set(payload) - allowed
                if unknown:
                    raise ValueError(
                        "Unknown field(s): " + ", ".join(sorted(unknown)) + "."
                    )
                key = _text_field(payload, "key", 100)
                value = _text_field(payload, "value", 2000)
                options: dict[str, Any] = {}
                if "kind" in payload:
                    if not isinstance(payload["kind"], str):
                        raise ValueError("'kind' must be a string.")
                    options["kind"] = payload["kind"]
                if "importance" in payload:
                    options["importance"] = payload["importance"]
                if "expires_at" in payload:
                    options["expires_at"] = payload["expires_at"]
                item = memory_store.save(key, value, **options)
            except OverflowError as exc:
                return _error(start_response, HTTPStatus.REQUEST_ENTITY_TOO_LARGE, str(exc))
            except ValueError as exc:
                return _error(start_response, HTTPStatus.UNPROCESSABLE_ENTITY, str(exc))
            return _json_response(
                start_response,
                HTTPStatus.OK,
                {"saved": True, "memory": asdict(item)},
            )
        return _error(
            start_response,
            HTTPStatus.METHOD_NOT_ALLOWED,
            "Method not allowed.",
            [("Allow", "GET, POST")],
        )

    memory_prefix = "/memories/"
    if path.startswith(memory_prefix):
        key = unquote(path[len(memory_prefix) :]).strip()
        if not key:
            return _error(start_response, HTTPStatus.NOT_FOUND, "Memory not found.")

        if method == "GET":
            item = memory_store.get(key)
            if item is None:
                return _error(start_response, HTTPStatus.NOT_FOUND, "Memory not found.")
            return _json_response(
                start_response, HTTPStatus.OK, {"memory": asdict(item)}
            )

        if method == "PATCH":
            try:
                payload = _read_json(environ)
                allowed = {"value", "kind", "importance", "status", "expires_at"}
                unknown = set(payload) - allowed
                if unknown:
                    raise ValueError(
                        "Unknown field(s): " + ", ".join(sorted(unknown)) + "."
                    )
                if not payload:
                    raise ValueError("Provide at least one field to update.")
                options: dict[str, Any] = {}
                if "value" in payload:
                    if not isinstance(payload["value"], str):
                        raise ValueError("'value' must be a string.")
                    options["value"] = payload["value"]
                if "kind" in payload:
                    if not isinstance(payload["kind"], str):
                        raise ValueError("'kind' must be a string.")
                    options["kind"] = payload["kind"]
                if "importance" in payload:
                    options["importance"] = payload["importance"]
                if "status" in payload:
                    if not isinstance(payload["status"], str):
                        raise ValueError("'status' must be a string.")
                    options["status"] = payload["status"]
                if "expires_at" in payload:
                    options["expires_at"] = payload["expires_at"]
                item = memory_store.update(key, **options)
            except OverflowError as exc:
                return _error(start_response, HTTPStatus.REQUEST_ENTITY_TOO_LARGE, str(exc))
            except ValueError as exc:
                return _error(start_response, HTTPStatus.UNPROCESSABLE_ENTITY, str(exc))
            if item is None:
                return _error(start_response, HTTPStatus.NOT_FOUND, "Memory not found.")
            return _json_response(
                start_response,
                HTTPStatus.OK,
                {"updated": True, "memory": asdict(item)},
            )

        if method == "DELETE":
            if not memory_store.delete(key):
                return _error(start_response, HTTPStatus.NOT_FOUND, "Memory not found.")
            return _json_response(start_response, HTTPStatus.OK, {"deleted": True})

        return _error(
            start_response,
            HTTPStatus.METHOD_NOT_ALLOWED,
            "Method not allowed.",
            [("Allow", "GET, PATCH, DELETE")],
        )

    return _error(start_response, HTTPStatus.NOT_FOUND, "Not found.")
