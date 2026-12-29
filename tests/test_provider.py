import json
from io import BytesIO
from urllib.error import HTTPError

import pytest

from jarvis.config import Settings
from jarvis.core import JarvisCore
from jarvis.memory import MemoryStore
from jarvis.provider import (
    MockProvider,
    OpenAICompatibleProvider,
    ProviderError,
    build_provider,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _limit=-1):
        return self.payload


def configured_settings(monkeypatch):
    monkeypatch.setenv("JARVIS_AI_PROVIDER", "openai-compatible")
    monkeypatch.setenv("JARVIS_AI_API_KEY", "test-secret")
    monkeypatch.setenv("JARVIS_AI_BASE_URL", "https://api.example.test/v1")
    monkeypatch.setenv("JARVIS_AI_MODEL", "example-model")
    return Settings.from_env()


def test_mock_provider_remains_default(monkeypatch):
    monkeypatch.delenv("JARVIS_AI_PROVIDER", raising=False)
    settings = Settings.from_env()
    assert settings.ai_provider == "mock"
    assert isinstance(build_provider(settings), MockProvider)


def test_openai_compatible_provider_sends_expected_request(monkeypatch, tmp_path):
    observed = {}

    def fake_urlopen(request, timeout):
        observed["url"] = request.full_url
        observed["authorization"] = request.get_header("Authorization")
        observed["timeout"] = timeout
        observed["payload"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse(
            json.dumps(
                {"choices": [{"message": {"content": "Olá! Sou o JARVIS."}}]}
            ).encode("utf-8")
        )

    monkeypatch.setattr("jarvis.provider.urlopen", fake_urlopen)
    settings = configured_settings(monkeypatch)
    provider = build_provider(settings)
    memory = MemoryStore(tmp_path / "memory.db")
    memory.save("preferred_language", "Português", kind="preference")

    answer = provider.generate_reply("Se apresente.", memory.search("Português"))

    assert answer == "Olá! Sou o JARVIS."
    assert observed["url"] == "https://api.example.test/v1/chat/completions"
    assert observed["authorization"] == "Bearer test-secret"
    assert observed["timeout"] == 30
    assert observed["payload"]["model"] == "example-model"
    assert observed["payload"]["max_completion_tokens"] == 700
    assert "max_tokens" not in observed["payload"]
    assert observed["payload"]["messages"][0]["role"] == "system"
    assert "Português" in observed["payload"]["messages"][1]["content"]


def test_provider_sanitizes_http_authentication_errors(monkeypatch):
    def fake_urlopen(_request, timeout):
        raise HTTPError(
            "https://api.example.test/v1/chat/completions",
            401,
            "unauthorized",
            None,
            BytesIO(b"secret response body"),
        )

    monkeypatch.setattr("jarvis.provider.urlopen", fake_urlopen)
    provider = OpenAICompatibleProvider(
        api_key="do-not-leak",
        base_url="https://api.example.test/v1",
        model="example-model",
    )

    with pytest.raises(ProviderError, match="credencial") as error:
        provider.generate_reply("Oi.", [])

    assert "do-not-leak" not in str(error.value)
    assert "secret response body" not in str(error.value)


def test_provider_rejects_malformed_response(monkeypatch):
    monkeypatch.setattr(
        "jarvis.provider.urlopen",
        lambda *_args, **_kwargs: FakeResponse(b'{"unexpected": true}'),
    )
    provider = OpenAICompatibleProvider(
        api_key="test-secret",
        base_url="https://api.example.test/v1",
        model="example-model",
    )
    with pytest.raises(ProviderError, match="formato inválido"):
        provider.generate_reply("Oi.", [])


def test_provider_error_is_reported_without_fake_success(tmp_path):
    class BrokenProvider:
        name = "broken"

        def generate_reply(self, _message, _memories):
            raise ProviderError("serviço indisponível")

    result = JarvisCore(MemoryStore(tmp_path / "memory.db"), BrokenProvider()).handle_message(
        "Olá, JARVIS"
    )
    assert result.action == "provider_error"
    assert result.provider == "broken"
    assert "serviço indisponível" in result.response


def test_remote_provider_requires_secrets_and_model(monkeypatch):
    monkeypatch.setenv("JARVIS_AI_PROVIDER", "openai-compatible")
    monkeypatch.delenv("JARVIS_AI_API_KEY", raising=False)
    monkeypatch.setenv("JARVIS_AI_BASE_URL", "https://api.example.test/v1")
    monkeypatch.setenv("JARVIS_AI_MODEL", "example-model")
    with pytest.raises(ValueError, match="JARVIS_AI_API_KEY"):
        Settings.from_env()


def test_non_https_remote_provider_url_is_rejected(monkeypatch):
    monkeypatch.setenv("JARVIS_AI_PROVIDER", "openai-compatible")
    monkeypatch.setenv("JARVIS_AI_API_KEY", "test-secret")
    monkeypatch.setenv("JARVIS_AI_BASE_URL", "http://api.example.test/v1")
    monkeypatch.setenv("JARVIS_AI_MODEL", "example-model")
    with pytest.raises(ValueError, match="HTTPS"):
        Settings.from_env()


def test_local_http_provider_url_is_allowed(monkeypatch):
    monkeypatch.setenv("JARVIS_AI_PROVIDER", "openai-compatible")
    monkeypatch.setenv("JARVIS_AI_API_KEY", "test-secret")
    monkeypatch.setenv("JARVIS_AI_BASE_URL", "http://localhost:1234/v1")
    monkeypatch.setenv("JARVIS_AI_MODEL", "local-model")
    assert Settings.from_env().ai_base_url == "http://localhost:1234/v1"


def test_provider_rejects_oversized_prompt():
    provider = OpenAICompatibleProvider(
        api_key="test-secret",
        base_url="https://api.example.test/v1",
        model="example-model",
    )
    with pytest.raises(ProviderError, match="limite de contexto"):
        provider.generate_reply("x" * 16_001, [])
