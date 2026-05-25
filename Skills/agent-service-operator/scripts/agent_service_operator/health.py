from __future__ import annotations

from typing import Any

from .config import ServiceConfig
from .mcp_gateway import list_tools


async def build_health_report(config: ServiceConfig) -> dict[str, Any]:
    a2a = await _check_a2a(config)
    mcp = await _check_mcp(config)
    return {
        "ok": bool(a2a.get("ok")) and bool(mcp.get("ok")),
        "a2a": a2a,
        "mcp": mcp,
    }


async def _check_a2a(config: ServiceConfig) -> dict[str, Any]:
    try:
        import httpx

        async with httpx.AsyncClient(timeout=10, trust_env=False) as client:
            response = await client.get(config.a2a.health_url)
            response.raise_for_status()
            payload = response.json()
    except Exception as exc:
        return {
            "ok": False,
            "endpoint": config.a2a.health_url,
            "error": str(exc),
        }

    agents = payload.get("agents", {})
    return {
        "ok": True,
        "endpoint": config.a2a.health_url,
        "status": payload.get("status"),
        "agents": sorted(agents) if isinstance(agents, dict) else [],
    }


async def _check_mcp(config: ServiceConfig) -> dict[str, Any]:
    try:
        tools = await list_tools(config.mcp)
    except Exception as exc:
        return {
            "ok": False,
            "endpoint": config.mcp.url,
            "error": str(exc),
        }

    return {
        "ok": True,
        "endpoint": config.mcp.url,
        "tools": [tool["name"] for tool in tools["tools"]],
    }
