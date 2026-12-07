"""Weather widget API refactored from legacy assistant (Open-Meteo)."""
import os

import httpx
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api", tags=["weather"])


@router.get("/weather")
async def get_weather():
    """Fetch current weather and outfit recommendation from Open-Meteo."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            res = await client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": os.getenv("WEATHER_LAT", "37.5665"),
                    "longitude": os.getenv("WEATHER_LON", "126.978"),
                    "current": "temperature_2m,precipitation",
                },
            )
            res.raise_for_status()
            current = res.json()["current"]
            temp = float(current["temperature_2m"])
            outfit = "두꺼운 외투" if temp < 10 else "가벼운 겉옷" if temp < 20 else "가벼운 옷차림"
            if float(current.get("precipitation", 0)) > 0:
                outfit += "과 우산"
            return {
                "region": os.getenv("WEATHER_REGION", "서울"),
                "temperature": temp,
                "outfit": outfit,
            }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"날씨 정보를 가져오지 못했습니다: {exc}") from exc
