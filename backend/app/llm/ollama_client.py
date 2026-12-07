"""Ollama local LLM client."""
import json
import os
from typing import AsyncIterator, Dict, List

import httpx

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DEFAULT_MODEL = os.getenv("OLLAMA_DEFAULT_MODEL", "qwen2.5:7b")


async def get_ollama_status() -> Dict:
    """Check whether Ollama is reachable and list available models."""
    try:
        async with httpx.AsyncClient(timeout=2.5) as client:
            res = await client.get(f"{OLLAMA_BASE_URL}/api/tags")
            res.raise_for_status()
            models = [m["name"] for m in res.json().get("models", [])]
            return {"connected": True, "base_url": OLLAMA_BASE_URL, "models": models}
    except Exception as exc:
        return {"connected": False, "base_url": OLLAMA_BASE_URL, "models": [], "error": str(exc)}


async def stream_ollama_chat(model: str, messages: List[Dict[str, str]]) -> AsyncIterator[str]:
    """Stream tokens from Ollama /api/chat endpoint."""
    payload = {"model": model or DEFAULT_MODEL, "messages": messages, "stream": True}
    async with httpx.AsyncClient(timeout=120.0) as client:
        async with client.stream("POST", f"{OLLAMA_BASE_URL}/api/chat", json=payload) as res:
            res.raise_for_status()
            async for line in res.aiter_lines():
                if not line:
                    continue
                data = json.loads(line)
                content = data.get("message", {}).get("content", "")
                if content:
                    yield content
                if data.get("done"):
                    break
