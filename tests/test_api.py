import importlib
import json
from io import BytesIO
from wsgiref.util import setup_testing_defaults


def call_api(
    api_module,
    method,
    path,
    payload=None,
    api_key=None,
    query_string="",
):
    body = b"" if payload is None else json.dumps(payload).encode("utf-8")
    environ = {}
    setup_testing_defaults(environ)
    environ.update(
        {
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "QUERY_STRING": query_string,
            "CONTENT_LENGTH": str(len(body)),
            "CONTENT_TYPE": "application/json",
            "wsgi.input": BytesIO(body),
        }
    )
    if api_key is not None:
        environ["HTTP_X_API_KEY"] = api_key

    captured = {}

    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = headers

    response = b"".join(api_module.app(environ, start_response))
    return int(captured["status"].split()[0]), json.loads(response.decode("utf-8"))


def test_api_health_memory_chat_and_conversation_history(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DB_PATH", str(tmp_path / "api.db"))
    monkeypatch.setenv(
        "JARVIS_CONVERSATIONS_DB_PATH", str(tmp_path / "conversations.db")
    )
    monkeypatch.delenv("JARVIS_API_KEY", raising=False)

    import jarvis.api as api_module

    api_module = importlib.reload(api_module)

    status, health = call_api(api_module, "GET", "/health")
    assert status == 200
    assert health["mode"] == "simulated"
    assert health["version"] == "0.3.0"
    assert health["conversation_history"] == "sqlite"

    status, saved = call_api(
        api_module,
        "POST",
        "/memories",
        {
            "key": "project",
            "value": "JARVIS Core",
            "kind": "project",
            "importance": 4,
        },
    )
    assert status == 200
    assert saved["saved"] is True
    assert saved["memory"]["kind"] == "project"
    assert saved["memory"]["importance"] == 4

    status, found = call_api(
        api_module, "GET", "/memories", query_string="q=JARVIS&kind=project"
    )
    assert status == 200
    assert found["count"] == 1
    assert found["memories"][0]["key"] == "project"

    status, detail = call_api(api_module, "GET", "/memories/project")
    assert status == 200
    assert detail["memory"]["value"] == "JARVIS Core"

    status, updated = call_api(
        api_module,
        "PATCH",
        "/memories/project",
        {"value": "Updated JARVIS Core", "status": "archived"},
    )
    assert status == 200
    assert updated["updated"] is True
    assert updated["memory"]["status"] == "archived"

    status, export = call_api(api_module, "GET", "/memories/export")
    assert status == 200
    assert export["schema_version"] == 2
    assert export["memories"][0]["status"] == "archived"

    status, first = call_api(
        api_module,
        "POST",
        "/chat",
        {"message": "/recall JARVIS", "conversation_id": "api-session"},
    )
    assert status == 200
    assert "Não encontrei" in first["response"]
    assert first["conversation_id"] == "api-session"

    status, second = call_api(
        api_module,
        "POST",
        "/chat",
        {"message": "Oi, JARVIS.", "conversation_id": "api-session"},
    )
    assert status == 200
    assert second["conversation_id"] == "api-session"

    status, transcript = call_api(api_module, "GET", "/conversations/api-session")
    assert status == 200
    assert transcript["count"] == 4
    assert [item["role"] for item in transcript["messages"]] == [
        "user",
        "assistant",
        "user",
        "assistant",
    ]

    status, listing = call_api(api_module, "GET", "/conversations")
    assert status == 200
    assert listing["count"] == 1
    assert listing["conversations"][0]["id"] == "api-session"

    status, deleted = call_api(api_module, "DELETE", "/conversations/api-session")
    assert status == 200
    assert deleted["deleted"] is True

    status, missing = call_api(api_module, "GET", "/conversations/api-session")
    assert status == 404
    assert missing["detail"] == "Conversation not found."

    status, deleted_memory = call_api(
        api_module, "DELETE", "/memories/project"
    )
    assert status == 200
    assert deleted_memory["deleted"] is True


def test_api_key_protects_write_and_chat_endpoints(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DB_PATH", str(tmp_path / "protected.db"))
    monkeypatch.setenv(
        "JARVIS_CONVERSATIONS_DB_PATH", str(tmp_path / "protected-conversations.db")
    )
    monkeypatch.setenv("JARVIS_API_KEY", "test-secret")

    import jarvis.api as api_module

    api_module = importlib.reload(api_module)

    status, _ = call_api(api_module, "GET", "/health")
    assert status == 401

    status, health = call_api(api_module, "GET", "/health", api_key="test-secret")
    assert status == 200
    assert health["status"] == "ok"

    status, _ = call_api(api_module, "POST", "/chat", {"message": "Hello"})
    assert status == 401

    status, reply = call_api(
        api_module,
        "POST",
        "/chat",
        {"message": "Hello"},
        api_key="test-secret",
    )
    assert status == 200
    assert reply["provider"] == "mock"
    assert reply["conversation_id"]


def test_api_rejects_invalid_payloads_and_unknown_routes(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DB_PATH", str(tmp_path / "validation.db"))
    monkeypatch.setenv(
        "JARVIS_CONVERSATIONS_DB_PATH", str(tmp_path / "validation-conversations.db")
    )
    monkeypatch.delenv("JARVIS_API_KEY", raising=False)

    import jarvis.api as api_module

    api_module = importlib.reload(api_module)

    status, error = call_api(api_module, "POST", "/chat", {"message": ""})
    assert status == 422
    assert "message" in error["detail"]

    status, error = call_api(
        api_module,
        "POST",
        "/chat",
        {"message": "oi", "conversation_id": "../outside"},
    )
    assert status == 422
    assert "conversation_id" in error["detail"]

    status, error = call_api(
        api_module,
        "POST",
        "/memories",
        {"key": "bad", "value": "value", "kind": "unknown"},
    )
    assert status == 422
    assert "kind" in error["detail"].lower()

    status, error = call_api(
        api_module,
        "PATCH",
        "/memories/missing",
        {"unexpected": "field"},
    )
    assert status == 422
    assert "unknown field" in error["detail"].lower()

    status, error = call_api(
        api_module, "GET", "/memories", query_string="include_archived=maybe"
    )
    assert status == 422

    status, error = call_api(api_module, "GET", "/not-a-route")
    assert status == 404
    assert error["detail"] == "Not found."
