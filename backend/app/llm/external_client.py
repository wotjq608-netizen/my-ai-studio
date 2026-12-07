"""Optional external LLM API client (Gemini / OpenAI) refactored from legacy assistant."""
import os
from typing import Optional

import httpx


async def call_external_llm(prompt: str, api_key: Optional[str] = None) -> Optional[str]:
    """Call external LLM when explicitly configured via env or user-provided key."""
    gemini_key = api_key or os.getenv("GEMINI_API_KEY")
    if gemini_key:
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(
                "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent",
                headers={"x-goog-api-key": gemini_key},
                json={"contents": [{"parts": [{"text": prompt}]}]},
            )
            res.raise_for_status()
            return res.json()["candidates"][0]["content"]["parts"][0]["text"]

    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key:
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {openai_key}"},
                json={"model": "gpt-4o-mini", "messages": [{"role": "user", "content": prompt}]},
            )
            res.raise_for_status()
            return res.json()["choices"][0]["message"]["content"]

    return None
