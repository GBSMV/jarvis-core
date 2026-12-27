import importlib

from fastapi.testclient import TestClient


def test_api_health_memory_and_chat(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DB_PATH", str(tmp_path / "api.db"))
    monkeypatch.delenv("JARVIS_API_KEY", raising=False)

    import jarvis.api as api_module

    api_module = importlib.reload(api_module)
    client = TestClient(api_module.app)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["mode"] == "simulated"

    saved = client.post("/memories", json={"key": "project", "value": "JARVIS Core"})
    assert saved.status_code == 200

    reply = client.post("/chat", json={"message": "/recall JARVIS"})
    assert reply.status_code == 200
    assert "JARVIS Core" in reply.json()["response"]

    deleted = client.delete("/memories/project")
    assert deleted.status_code == 200


def test_api_key_protects_write_and_chat_endpoints(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DB_PATH", str(tmp_path / "protected.db"))
    monkeypatch.setenv("JARVIS_API_KEY", "test-secret")

    import jarvis.api as api_module

    api_module = importlib.reload(api_module)
    client = TestClient(api_module.app)

    assert client.get("/health").status_code == 200
    assert client.post("/chat", json={"message": "Hello"}).status_code == 401

    response = client.post(
        "/chat",
        json={"message": "Hello"},
        headers={"X-API-Key": "test-secret"},
    )
    assert response.status_code == 200
