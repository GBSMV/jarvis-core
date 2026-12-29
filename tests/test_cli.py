import pytest

from jarvis.cli import run_doctor


def clear_provider_environment(monkeypatch):
    for name in (
        "JARVIS_AI_PROVIDER",
        "JARVIS_AI_BASE_URL",
        "JARVIS_AI_MODEL",
        "JARVIS_AI_API_KEY",
        "JARVIS_AI_TIMEOUT_SECONDS",
        "JARVIS_AI_MAX_TOKENS",
    ):
        monkeypatch.delenv(name, raising=False)


def test_doctor_reports_mock_without_network_or_secrets(monkeypatch, capsys):
    clear_provider_environment(monkeypatch)

    assert run_doctor() == 0
    output = capsys.readouterr().out

    assert "mock (simulado)" in output
    assert "nenhum modelo" in output


def test_doctor_reports_valid_remote_config_without_printing_key(monkeypatch, capsys):
    clear_provider_environment(monkeypatch)
    monkeypatch.setenv("JARVIS_AI_PROVIDER", "openai-compatible")
    monkeypatch.setenv("JARVIS_AI_BASE_URL", "https://api.example.test/v1")
    monkeypatch.setenv("JARVIS_AI_MODEL", "example-model")
    monkeypatch.setenv("JARVIS_AI_API_KEY", "NEVER-PRINT-THIS-SECRET")

    assert run_doctor() == 0
    output = capsys.readouterr().out

    assert "example-model" in output
    assert "Credencial: presente (conteúdo oculto)" in output
    assert "NEVER-PRINT-THIS-SECRET" not in output
    assert "não testa a rede" in output


def test_doctor_returns_error_for_incomplete_remote_config(monkeypatch, capsys):
    clear_provider_environment(monkeypatch)
    monkeypatch.setenv("JARVIS_AI_PROVIDER", "openai-compatible")

    assert run_doctor() == 2
    output = capsys.readouterr().out
    assert "Configuração inválida" in output
    assert "JARVIS_AI_API_KEY" in output
