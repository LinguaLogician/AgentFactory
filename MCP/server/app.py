from __future__ import annotations

import ast
import math
import os
from datetime import datetime
from html.parser import HTMLParser
from typing import Any
from urllib.parse import quote, urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx
from mcp.server.fastmcp import FastMCP

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass


class _ReadableHtmlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self._in_title = False
        self._skip_depth = 0
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript"}:
            self._skip_depth += 1
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript"} and self._skip_depth:
            self._skip_depth -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        text = " ".join(data.split())
        if not text:
            return
        if self._in_title:
            self.title = (self.title + " " + text).strip()
        elif self._skip_depth == 0:
            self._chunks.append(text)

    @property
    def text(self) -> str:
        return " ".join(self._chunks)


_ALLOWED_NAMES: dict[str, Any] = {
    name: getattr(math, name) for name in dir(math) if not name.startswith("_")
}
_ALLOWED_NAMES.update(
    {
        "abs": abs,
        "max": max,
        "min": min,
        "pow": pow,
        "round": round,
        "sum": sum,
    }
)

_ALLOWED_AST_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Call,
    ast.Load,
    ast.Name,
    ast.Constant,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.FloorDiv,
    ast.Mod,
    ast.Pow,
    ast.UAdd,
    ast.USub,
    ast.Tuple,
    ast.List,
)


def _safe_calculate(expression: str) -> Any:
    tree = ast.parse(expression, mode="eval")
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_AST_NODES):
            raise ValueError(f"Unsupported expression node: {type(node).__name__}")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _ALLOWED_NAMES:
                raise ValueError("Only approved math functions can be called.")
        if isinstance(node, ast.Name) and node.id not in _ALLOWED_NAMES:
            raise ValueError(f"Unknown name: {node.id}")

    return eval(compile(tree, "<calculator>", "eval"), {"__builtins__": {}}, _ALLOWED_NAMES)


def _server_port() -> int:
    raw_port = os.getenv("MCP_SERVER_PORT", "8000")
    try:
        return int(raw_port)
    except ValueError as exc:
        raise RuntimeError("MCP_SERVER_PORT must be an integer.") from exc


mcp = FastMCP(
    name="demo-tools",
    instructions=(
        "Tools for a demo LLM agent: time lookup, safe math, weather via wttr.in, "
        "and web page text extraction."
    ),
    host=os.getenv("MCP_SERVER_HOST", "0.0.0.0"),
    port=_server_port(),
    streamable_http_path=os.getenv("MCP_SERVER_PATH", "/mcp"),
)


@mcp.tool()
def get_current_time(timezone: str = "Asia/Shanghai") -> dict[str, str]:
    """Return the current date and time for an IANA timezone."""
    try:
        now = datetime.now(ZoneInfo(timezone))
    except ZoneInfoNotFoundError as exc:
        raise ValueError(
            "Unknown timezone. Use an IANA name such as Asia/Shanghai or America/New_York."
        ) from exc

    return {
        "timezone": timezone,
        "iso8601": now.isoformat(),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "weekday": now.strftime("%A"),
    }


@mcp.tool()
def calculate(expression: str) -> dict[str, Any]:
    """Safely evaluate a math expression, including common functions from Python math."""
    if len(expression) > 500:
        raise ValueError("Expression is too long.")

    result = _safe_calculate(expression)
    return {"expression": expression, "result": result}


@mcp.tool()
async def get_weather(city: str, language: str = "zh-cn") -> dict[str, Any]:
    """Fetch current weather from wttr.in for a city, for example Shanghai or Beijing."""
    city = city.strip()
    if not city:
        raise ValueError("city is required.")

    url = f"https://wttr.in/{quote(city)}?format=j1&lang={quote(language)}"
    async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
        response = await client.get(url, headers={"User-Agent": "mcp-demo/1.0"})
        response.raise_for_status()

    payload = response.json()
    current = (payload.get("current_condition") or [{}])[0]
    area = (payload.get("nearest_area") or [{}])[0]

    def first_value(items: list[dict[str, str]] | None) -> str:
        if not items:
            return ""
        return items[0].get("value", "")

    return {
        "city": city,
        "resolved_area": first_value(area.get("areaName")),
        "country": first_value(area.get("country")),
        "temperature_c": current.get("temp_C"),
        "feels_like_c": current.get("FeelsLikeC"),
        "humidity_percent": current.get("humidity"),
        "wind_kmph": current.get("windspeedKmph"),
        "description": first_value(current.get("weatherDesc")),
        "source": "wttr.in",
    }


@mcp.tool()
async def fetch_url_text(url: str, max_chars: int = 1200) -> dict[str, Any]:
    """Fetch a public HTTP/HTTPS URL and return the page title plus readable text excerpt."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only http and https URLs are supported.")
    if max_chars < 100 or max_chars > 5000:
        raise ValueError("max_chars must be between 100 and 5000.")

    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        response = await client.get(url, headers={"User-Agent": "mcp-demo/1.0"})
        response.raise_for_status()

    content_type = response.headers.get("content-type", "")
    text = response.text
    title = ""
    excerpt = text[:max_chars]

    if "html" in content_type.lower():
        parser = _ReadableHtmlParser()
        parser.feed(text)
        title = parser.title
        excerpt = parser.text[:max_chars]

    return {
        "url": str(response.url),
        "status_code": response.status_code,
        "content_type": content_type,
        "title": title,
        "excerpt": excerpt,
    }


@mcp.resource("server://info")
def server_info() -> dict[str, Any]:
    """Return basic information about this MCP server."""
    return {
        "name": "demo-tools",
        "transport": "streamable-http",
        "path": os.getenv("MCP_SERVER_PATH", "/mcp"),
        "tools": [
            "get_current_time",
            "calculate",
            "get_weather",
            "fetch_url_text",
        ],
    }


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
