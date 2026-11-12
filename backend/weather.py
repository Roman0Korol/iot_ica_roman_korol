"""Weather for the mirror kiosk, fetched from Open-Meteo (free, no API key).

Deep module: main.py only calls `await get_weather()`.
- Raw Open-Meteo JSON is validated with Pydantic at the boundary.
- The result is cached for 10 minutes and shared by every open tab.
- If Open-Meteo fails, the last good result is served with `stale=True`.
  If nothing has ever loaded, `None` is returned and the route answers 503.
"""

from __future__ import annotations

import asyncio
import os
import time
from datetime import UTC, datetime

import httpx
from pydantic import BaseModel, ValidationError

from backend.schemas import WeatherHour, WeatherResponse

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
CACHE_TTL_SECONDS = 600
REQUEST_TIMEOUT_SECONDS = 5.0
HOURS_AHEAD = 5

# WMO weather interpretation codes -> (label, day icon, night icon)
WMO_CODES: dict[int, tuple[str, str, str]] = {
    0: ("Clear sky", "sun", "moon"),
    1: ("Mainly clear", "sun", "moon"),
    2: ("Partly cloudy", "cloud-sun", "cloud-moon"),
    3: ("Overcast", "cloud", "cloud"),
    45: ("Fog", "fog", "fog"),
    48: ("Freezing fog", "fog", "fog"),
    51: ("Light drizzle", "drizzle", "drizzle"),
    53: ("Drizzle", "drizzle", "drizzle"),
    55: ("Heavy drizzle", "drizzle", "drizzle"),
    56: ("Freezing drizzle", "drizzle", "drizzle"),
    57: ("Freezing drizzle", "drizzle", "drizzle"),
    61: ("Light rain", "rain", "rain"),
    63: ("Rain", "rain", "rain"),
    65: ("Heavy rain", "rain", "rain"),
    66: ("Freezing rain", "rain", "rain"),
    67: ("Freezing rain", "rain", "rain"),
    71: ("Light snow", "snow", "snow"),
    73: ("Snow", "snow", "snow"),
    75: ("Heavy snow", "snow", "snow"),
    77: ("Snow grains", "snow", "snow"),
    80: ("Light showers", "rain", "rain"),
    81: ("Showers", "rain", "rain"),
    82: ("Heavy showers", "rain", "rain"),
    85: ("Snow showers", "snow", "snow"),
    86: ("Heavy snow showers", "snow", "snow"),
    95: ("Thunderstorm", "storm", "storm"),
    96: ("Thunderstorm, hail", "storm", "storm"),
    99: ("Thunderstorm, hail", "storm", "storm"),
}


def describe(code: int, is_day: bool) -> tuple[str, str]:
    label, day_icon, night_icon = WMO_CODES.get(code, ("Unknown", "cloud", "cloud"))
    return label, day_icon if is_day else night_icon


# ---------- Open-Meteo response shape (validated at the boundary) ----------
class _Current(BaseModel):
    time: str
    temperature_2m: float
    apparent_temperature: float
    weather_code: int
    is_day: int


class _Hourly(BaseModel):
    time: list[str]
    temperature_2m: list[float]
    weather_code: list[int]
    is_day: list[int]


class _Daily(BaseModel):
    temperature_2m_max: list[float]
    temperature_2m_min: list[float]


class _OpenMeteoForecast(BaseModel):
    current: _Current
    hourly: _Hourly
    daily: _Daily


# ---------- Cache ----------
_cache: WeatherResponse | None = None
_cached_at: float = 0.0
_lock = asyncio.Lock()


def _settings() -> tuple[float, float, str]:
    return (
        float(os.getenv("WEATHER_LAT", "54.0090")),
        float(os.getenv("WEATHER_LON", "-6.4049")),
        os.getenv("WEATHER_CITY", "Dundalk"),
    )


def _to_response(raw: _OpenMeteoForecast, city: str) -> WeatherResponse:
    current = raw.current
    label, icon = describe(current.weather_code, bool(current.is_day))

    # Local ISO strings ("2026-11-12T15:30") compare correctly as text.
    hourly: list[WeatherHour] = []
    h = raw.hourly
    for stamp, temp, code, day in zip(h.time, h.temperature_2m, h.weather_code, h.is_day):
        if stamp <= current.time:
            continue
        hour_label, hour_icon = describe(code, bool(day))
        hourly.append(WeatherHour(time=stamp[11:16], temperature=temp, label=hour_label, icon=hour_icon))
        if len(hourly) == HOURS_AHEAD:
            break

    return WeatherResponse(
        city=city,
        temperature=current.temperature_2m,
        feels_like=current.apparent_temperature,
        label=label,
        icon=icon,
        high=raw.daily.temperature_2m_max[0],
        low=raw.daily.temperature_2m_min[0],
        hourly=hourly,
        fetched_at=datetime.now(UTC),
    )


async def _fetch() -> WeatherResponse:
    lat, lon, city = _settings()
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,apparent_temperature,weather_code,is_day",
        "hourly": "temperature_2m,weather_code,is_day",
        "daily": "temperature_2m_max,temperature_2m_min",
        "timezone": "auto",
        "forecast_days": 2,
    }
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.get(OPEN_METEO_URL, params=params)
        response.raise_for_status()
    raw = _OpenMeteoForecast.model_validate(response.json())
    return _to_response(raw, city)


async def get_weather() -> WeatherResponse | None:
    """Return cached weather, refreshing at most once every 10 minutes."""
    global _cache, _cached_at

    if _cache is not None and time.monotonic() - _cached_at < CACHE_TTL_SECONDS:
        return _cache

    # The lock stops ten tabs from all calling Open-Meteo at the same moment.
    async with _lock:
        if _cache is not None and time.monotonic() - _cached_at < CACHE_TTL_SECONDS:
            return _cache
        try:
            _cache = await _fetch()
            _cached_at = time.monotonic()
            return _cache
        except (httpx.HTTPError, ValidationError, ValueError, IndexError) as exc:
            print(f"[Weather] Open-Meteo fetch failed: {exc}")
            if _cache is None:
                return None
            return _cache.model_copy(update={"stale": True})
