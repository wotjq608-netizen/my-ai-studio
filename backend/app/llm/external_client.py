"""Optional external LLM API client (Gemini / OpenAI) refactored from legacy assistant."""
import os
from typing import Optional

import httpx


async def call_external_llm(prompt: str, api_key: Optional[str] = None) -> Optional[str]:
    """Call external LLM when explicitly configured via env or user-provided key."""
    gemini_key = api_key or os.getenv("GEMINI_API_KEY")
    if gemini_key:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # 사용 가능한 모델 목록 자동 조회
            models_res = await client.get(
                "https://generativelanguage.googleapis.com/v1beta/models",
                params={"key": gemini_key, "pageSize": 50},
            )
            models_res.raise_for_status()
            candidates = [
                m["name"].replace("models/", "")
                for m in models_res.json().get("models", [])
                if "generateContent" in m.get("supportedGenerationMethods", [])
                and not any(x in m["name"].lower() for x in ("tts", "image", "audio", "embedding", "aqa", "robotics"))
            ]
            model = next((n for n in candidates if "flash" in n), candidates[0] if candidates else "gemini-2.5-flash")

            res = await client.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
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
