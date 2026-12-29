"""Small, dependency-free settings loader."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit


_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def _is_private_lan_ipv4(value: str) -> bool:
    """Accept only RFC1918 IPv4 addresses for an explicitly selected LAN interface."""
    parts = value.split(".")
    if len(parts) != 4:
        return False
    try:
        octets = [int(part) for part in parts]
    except ValueError:
        return False
    if any(part < 0 or part > 255 for part in octets):
        return False
    return (
        octets[0] == 10
        or (octets[0] == 172 and 16 <= octets[1] <= 31)
        or (octets[0] == 192 and octets[1] == 168)
    )


@dataclass(frozen=True, slots=True)
class Settings:
    db_path: Path
    conversations_db_path: Path
    host: str
    port: int
    api_key: str | None
    ai_provider: str
    ai_base_url: str | None
    ai_model: str | None
    ai_api_key: str | None
    ai_timeout_seconds: int
    ai_max_tokens: int

    @classmethod
    def from_env(cls) -> "Settings":
        raw_port = os.getenv("JARVIS_PORT", "8000")
        try:
            port = int(raw_port)
        except ValueError as exc:
            raise ValueError("JARVIS_PORT must be an integer.") from exc
        if not 1 <= port <= 65535:
            raise ValueError("JARVIS_PORT must be between 1 and 65535.")

        provider = os.getenv("JARVIS_AI_PROVIDER", "mock").strip().casefold()
        if provider not in {"mock", "openai-compatible", "llama.cpp"}:
            raise ValueError(
                "JARVIS_AI_PROVIDER must be 'mock', 'openai-compatible' or 'llama.cpp'."
            )

        raw_timeout = os.getenv("JARVIS_AI_TIMEOUT_SECONDS", "30")
        try:
            timeout_seconds = int(raw_timeout)
        except ValueError as exc:
            raise ValueError("JARVIS_AI_TIMEOUT_SECONDS must be an integer.") from exc
        if not 5 <= timeout_seconds <= 180:
            raise ValueError("JARVIS_AI_TIMEOUT_SECONDS must be between 5 and 180.")

        raw_max_tokens = os.getenv("JARVIS_AI_MAX_TOKENS", "700")
        try:
            max_tokens = int(raw_max_tokens)
        except ValueError as exc:
            raise ValueError("JARVIS_AI_MAX_TOKENS must be an integer.") from exc
        if not 1 <= max_tokens <= 4000:
            raise ValueError("JARVIS_AI_MAX_TOKENS must be between 1 and 4000.")

        raw_key = os.getenv("JARVIS_API_KEY", "").strip()
        raw_host = os.getenv("JARVIS_HOST", "127.0.0.1").strip() or "127.0.0.1"
        is_loopback_host = raw_host in _LOCAL_HOSTS
        if not is_loopback_host and not _is_private_lan_ipv4(raw_host):
            raise ValueError(
                "JARVIS_HOST must be localhost or a private RFC1918 IPv4 address; "
                "wildcard and public addresses are not allowed."
            )
        if not is_loopback_host and len(raw_key) < 32:
            raise ValueError(
                "JARVIS_API_KEY must contain at least 32 characters when binding "
                "the Core to a private LAN address."
            )
        raw_ai_key = os.getenv("JARVIS_AI_API_KEY", "").strip()
        raw_base_url = os.getenv("JARVIS_AI_BASE_URL", "").strip().rstrip("/")
        raw_model = os.getenv("JARVIS_AI_MODEL", "").strip()

        if provider in {"openai-compatible", "llama.cpp"}:
            if provider == "openai-compatible" and not raw_ai_key:
                raise ValueError(
                    "JARVIS_AI_API_KEY is required when JARVIS_AI_PROVIDER is openai-compatible."
                )
            if not raw_model:
                raise ValueError(
                    "JARVIS_AI_MODEL is required for the selected HTTP provider."
                )
            if not raw_base_url:
                raise ValueError(
                    "JARVIS_AI_BASE_URL is required for the selected HTTP provider."
                )

            parsed = urlsplit(raw_base_url)
            if (
                parsed.scheme not in {"https", "http"}
                or not parsed.hostname
                or parsed.username is not None
                or parsed.password is not None
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError("JARVIS_AI_BASE_URL must be a valid HTTP(S) URL.")

            if provider == "llama.cpp":
                if parsed.scheme != "http" or parsed.hostname.casefold() not in _LOCAL_HOSTS:
                    raise ValueError(
                        "The llama.cpp provider is local-only; use HTTP with localhost, 127.0.0.1 or ::1."
                    )
            elif parsed.scheme == "http" and parsed.hostname.casefold() not in _LOCAL_HOSTS:
                raise ValueError(
                    "HTTP is allowed only for localhost; use HTTPS for remote providers."
                )

        return cls(
            db_path=Path(os.getenv("JARVIS_DB_PATH", "data/jarvis.db")),
            conversations_db_path=Path(
                os.getenv("JARVIS_CONVERSATIONS_DB_PATH", "data/conversations.db")
            ),
            host=raw_host,
            port=port,
            api_key=raw_key or None,
            ai_provider=provider,
            ai_base_url=raw_base_url or None,
            ai_model=raw_model or None,
            ai_api_key=raw_ai_key or None,
            ai_timeout_seconds=timeout_seconds,
            ai_max_tokens=max_tokens,
        )
