import importlib
import json
from io import BytesIO
from wsgiref.util import setup_testing_defaults


def call_api(api_module, method, path, payload=None, api_key=None):
    body = b"" if payload is None else json.dumps(payload).encode("utf-8")
    environ = {}
    setup_testing_defaults(environ)
    environ.update(
        {
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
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


def test_api_health_memory_and_chat(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DB_PATH", str(tmp_path / "api.db"))
    monkeypatch.delenv("JARVIS_API_KEY", raising=False)

    import jarvis.api as api_module

    api_module = importlib.reload(api_module)

    status, health = call_api(api_module, "GET", "/health")
    assert status == 200
    assert health["mode"] == "simulated"

    status, saved = call_api(
        api_module,
        "POST",
        "/memories",
        {"key": "project", "value": "JARVIS Core"},
    )
    assert status == 200
    assert saved["saved"] is True

    status, reply = call_api(api_module, "POST", "/chat", {"message": "/recall JARVIS"})
    assert status == 200
    assert "JARVIS Core" in reply["response"]

    status, deleted = call_api(api_module, "DELETE", "/memories/project")
    assert status == 200
    assert deleted["deleted"] is True


def test_api_key_protects_write_and_chat_endpoints(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DB_PATH", str(tmp_path / "protected.db"))
    monkeypatch.setenv("JARVIS_API_KEY", "test-secret")

    import jarvis.api as api_module

    api_module = importlib.reload(api_module)

    status, health = call_api(api_module, "GET", "/health")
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


def test_api_rejects_invalid_payloads_and_unknown_routes(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DB_PATH", str(tmp_path / "validation.db"))
    monkeypatch.delenv("JARVIS_API_KEY", raising=False)

    import jarvis.api as api_module

    api_module = importlib.reload(api_module)

    status, error = call_api(api_module, "POST", "/chat", {"message": ""})
    assert status == 422
    assert "message" in error["detail"]

    status, error = call_api(api_module, "GET", "/not-a-route")
    assert status == 404
    assert error["detail"] == "Not found."
