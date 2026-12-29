import json

import pytest

from jarvis.config import Settings
from jarvis.provider import LlamaCppProvider, build_provider


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _limit=-1):
        return self.payload


def configure_local(monkeypatch, base_url="http://127.0.0.1:8081/v1"):
    monkeypatch.setenv("JARVIS_AI_PROVIDER", "llama.cpp")
    monkeypatch.setenv("JARVIS_AI_BASE_URL", base_url)
    monkeypatch.setenv("JARVIS_AI_MODEL", "Qwen2.5-1.5B-Instruct")
    monkeypatch.delenv("JARVIS_AI_API_KEY", raising=False)


def test_llama_cpp_provider_is_local_and_needs_no_api_key(monkeypatch):
    configure_local(monkeypatch)
    settings = Settings.from_env()

    provider = build_provider(settings)

    assert isinstance(provider, LlamaCppProvider)
    assert provider.name == "llama.cpp"
    assert provider.api_key is None


@pytest.mark.parametrize(
    "url",
    [
        "https://127.0.0.1:8081/v1",
        "http://192.168.1.20:8081/v1",
        "http://example.com/v1",
    ],
)
def test_llama_cpp_provider_rejects_non_loopback_urls(monkeypatch, url):
    configure_local(monkeypatch, url)
    with pytest.raises(ValueError, match="local-only"):
        Settings.from_env()


def test_llama_cpp_provider_sends_chat_request_without_authorization(
    monkeypatch,
):
    observed = {}

    def fake_urlopen(request, timeout):
        observed["url"] = request.full_url
        observed["authorization"] = request.get_header("Authorization")
        observed["timeout"] = timeout
        observed["payload"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse(
            json.dumps(
                {"choices": [{"message": {"content": "Olá! Modelo local ativo."}}]}
            ).encode("utf-8")
        )

    monkeypatch.setattr("jarvis.provider.urlopen", fake_urlopen)
    configure_local(monkeypatch)
    provider = build_provider(Settings.from_env())

    answer = provider.generate_reply("Oi, JARVIS.", [])

    assert answer == "Olá! Modelo local ativo."
    assert observed["url"] == "http://127.0.0.1:8081/v1/chat/completions"
    assert observed["authorization"] is None
    assert observed["payload"]["model"] == "Qwen2.5-1.5B-Instruct"
    assert observed["payload"]["max_completion_tokens"] == 700
    assert observed["timeout"] == 30


def test_llama_cpp_provider_allows_optional_server_api_key(monkeypatch):
    monkeypatch.setenv("JARVIS_AI_PROVIDER", "llama.cpp")
    monkeypatch.setenv("JARVIS_AI_BASE_URL", "http://localhost:8081/v1")
    monkeypatch.setenv("JARVIS_AI_MODEL", "local-model")
    monkeypatch.setenv("JARVIS_AI_API_KEY", "local-server-secret")

    provider = build_provider(Settings.from_env())

    assert isinstance(provider, LlamaCppProvider)
    assert provider.api_key == "local-server-secret"
