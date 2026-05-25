from __future__ import annotations

from langchain_core.tools import tool

from deepagents_workshop.tools.http_client import request_json
from deepagents_workshop.tools.serialization import compact_json


@tool
def geocode_place(place: str) -> str:
    """Resolve a place name to coordinates using the live Nominatim API."""
    data = request_json(
        "GET",
        "https://nominatim.openstreetmap.org/search",
        params={
            "q": place,
            "format": "jsonv2",
            "limit": 3,
            "addressdetails": 1,
        },
    )
    results = [
        {
            "display_name": item.get("display_name"),
            "lat": item.get("lat"),
            "lon": item.get("lon"),
            "type": item.get("type"),
            "importance": item.get("importance"),
            "address": item.get("address"),
        }
        for item in data
    ]
    return compact_json(results)


@tool
def get_weather_forecast(latitude: float, longitude: float, forecast_days: int = 3) -> str:
    """Fetch a live weather forecast from Open-Meteo for the provided coordinates."""
    data = request_json(
        "GET",
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": latitude,
            "longitude": longitude,
            "forecast_days": max(1, min(forecast_days, 16)),
            "timezone": "auto",
            "daily": ",".join(
                [
                    "temperature_2m_max",
                    "temperature_2m_min",
                    "precipitation_probability_max",
                    "wind_speed_10m_max",
                    "weather_code",
                ]
            ),
            "hourly": ",".join(
                [
                    "temperature_2m",
                    "precipitation_probability",
                    "wind_speed_10m",
                ]
            ),
        },
    )
    selected = {
        "latitude": data.get("latitude"),
        "longitude": data.get("longitude"),
        "timezone": data.get("timezone"),
        "daily": data.get("daily"),
        "hourly_units": data.get("hourly_units"),
        "hourly_sample": {
            key: value[:24] if isinstance(value, list) else value
            for key, value in (data.get("hourly") or {}).items()
        },
    }
    return compact_json(selected)
