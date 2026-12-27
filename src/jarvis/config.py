"""Small, dependency-free settings loader."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Settings:
    db_path: Path
    host: str
    port: int
    api_key: str | None

    @classmethod
    def from_env(cls) -> "Settings":
        raw_port = os.getenv("JARVIS_PORT", "8000")
        try:
            port = int(raw_port)
        except ValueError as exc:
            raise ValueError("JARVIS_PORT must be an integer.") from exc

        if not 1 <= port <= 65535:
            raise ValueError("JARVIS_PORT must be between 1 and 65535.")

        raw_key = os.getenv("JARVIS_API_KEY", "").strip()
        return cls(
            db_path=Path(os.getenv("JARVIS_DB_PATH", "data/jarvis.db")),
            host=os.getenv("JARVIS_HOST", "127.0.0.1").strip() or "127.0.0.1",
            port=port,
            api_key=raw_key or None,
        )
