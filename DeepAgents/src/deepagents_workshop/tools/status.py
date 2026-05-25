from __future__ import annotations

from langchain_core.tools import tool

from deepagents_workshop.tools.http_client import request_json
from deepagents_workshop.tools.serialization import compact_json


@tool
def get_github_platform_status() -> str:
    """Fetch the current GitHub platform status from the public status API."""
    data = request_json("GET", "https://www.githubstatus.com/api/v2/summary.json")
    selected = {
        "page": (data.get("page") or {}).get("url"),
        "status": data.get("status"),
        "incidents": data.get("incidents"),
        "scheduled_maintenances": data.get("scheduled_maintenances"),
    }
    return compact_json(selected)
