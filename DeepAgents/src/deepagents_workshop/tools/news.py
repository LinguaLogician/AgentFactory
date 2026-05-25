from __future__ import annotations

from langchain_core.tools import tool

from deepagents_workshop.tools.http_client import request_json
from deepagents_workshop.tools.serialization import compact_json, limit_items


@tool
def search_gdelt_news(query: str, days: int = 7, max_results: int = 10) -> str:
    """Search recent public news articles through the live GDELT Doc API."""
    data = request_json(
        "GET",
        "https://api.gdeltproject.org/api/v2/doc/doc",
        params={
            "query": query,
            "mode": "artlist",
            "format": "json",
            "sort": "datedesc",
            "timespan": f"{max(1, min(days, 90))}d",
            "maxrecords": max(1, min(max_results, 50)),
        },
    )
    articles = [
        {
            "title": item.get("title"),
            "url": item.get("url"),
            "source": item.get("sourceCountry") or item.get("domain"),
            "language": item.get("language"),
            "seen_date": item.get("seendate"),
        }
        for item in limit_items(data.get("articles", []), max_results)
    ]
    return compact_json({"query": query, "articles": articles})
