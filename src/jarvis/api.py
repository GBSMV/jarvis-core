"""Local HTTP API for the JARVIS Core."""

from __future__ import annotations

import secrets
from dataclasses import asdict

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from jarvis import __version__
from jarvis.config import Settings
from jarvis.core import JarvisCore
from jarvis.memory import MemoryStore


settings = Settings.from_env()
memory_store = MemoryStore(settings.db_path)
jarvis = JarvisCore(memory_store)

app = FastAPI(
    title="JARVIS Core API",
    version=__version__,
    description="Local API for the JARVIS personal assistant prototype.",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class MemoryRequest(BaseModel):
    key: str = Field(min_length=1, max_length=100)
    value: str = Field(min_length=1, max_length=2000)


def verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    expected = settings.api_key
    if expected is None:
        return
    if x_api_key is None or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "name": "JARVIS Core",
        "version": __version__,
        "provider": jarvis.provider.name,
        "mode": "simulated",
    }


@app.post("/chat", dependencies=[Depends(verify_api_key)])
def chat(payload: ChatRequest) -> dict[str, object]:
    result = jarvis.handle_message(payload.message)
    return {
        "response": result.response,
        "action": result.action,
        "provider": result.provider,
        "memories": [asdict(item) for item in result.memories],
    }


@app.get("/memories", dependencies=[Depends(verify_api_key)])
def list_memories() -> dict[str, list[dict[str, str]]]:
    return {"memories": [asdict(item) for item in memory_store.list_recent()]}


@app.post("/memories", dependencies=[Depends(verify_api_key)])
def save_memory(payload: MemoryRequest) -> dict[str, object]:
    try:
        item = memory_store.save(payload.key, payload.value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"saved": True, "memory": asdict(item)}


@app.delete("/memories/{key}", dependencies=[Depends(verify_api_key)])
def delete_memory(key: str) -> dict[str, bool]:
    deleted = memory_store.delete(key)
    if not deleted:
        raise HTTPException(status_code=404, detail="Memory not found.")
    return {"deleted": True}
