from __future__ import annotations

from deepagents import create_deep_agent

from deepagents_workshop.config import RuntimeSettings, load_settings
from deepagents_workshop.tools.location import geocode_place, get_weather_forecast
from deepagents_workshop.tools.news import search_gdelt_news


SYSTEM_PROMPT = """
You are an operations planning lead preparing field work with real external signals.

Use the geocoding tool before weather lookup. Use public news only when it helps identify local disruption risk.
Do not invent weather, place details, or events. Save concise planning notes to the virtual file system.

Final answer requirements:
- Provide a practical go/no-go recommendation.
- Include weather risks, local disruption signals, schedule risks, and preparation checklist.
- Distinguish confirmed tool evidence from assumptions.
""".strip()


def build_field_operations_agent(settings: RuntimeSettings | None = None):
    active_settings = settings or load_settings()
    return create_deep_agent(
        model=active_settings.agent_model,
        system_prompt=SYSTEM_PROMPT,
        tools=[geocode_place, get_weather_forecast, search_gdelt_news],
        subagents=[
            {
                "name": "weather-planner",
                "description": "Resolves location and analyzes weather constraints for field work.",
                "system_prompt": (
                    "Use geocoding and weather tools to prepare a weather risk note. "
                    "Save findings to weather_plan.md."
                ),
                "tools": [geocode_place, get_weather_forecast],
            },
            {
                "name": "local-risk-researcher",
                "description": "Searches public news for disruptions or local operating constraints.",
                "system_prompt": (
                    "Use GDELT news search for recent location and mission related disruptions. "
                    "Save findings to local_risks.md."
                ),
                "tools": [search_gdelt_news],
            },
        ],
    )


def build_field_prompt(place: str, mission: str, days: int) -> str:
    return f"""
Prepare a field operations plan.

Place: {place}
Mission: {mission}
Forecast horizon: {days} days

Investigate:
1. Resolve the place to coordinates.
2. Fetch a live weather forecast for the chosen coordinates.
3. Search recent public news for disruptions relevant to the place and mission.
4. Save evidence notes, then produce a practical plan.
""".strip()
