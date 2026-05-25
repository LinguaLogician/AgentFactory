from __future__ import annotations

from typing import Any, Awaitable, Callable

from .config import MCPConfig


async def list_tools(config: MCPConfig) -> dict[str, Any]:
    async def action(session: Any) -> Any:
        return await session.list_tools()

    result = await _run_with_session(config, action)
    return {
        "ok": True,
        "endpoint": config.url,
        "tools": [
            {
                "name": tool.name,
                "description": tool.description or "",
                "input_schema": dict(tool.inputSchema or {"type": "object"}),
            }
            for tool in result.tools
        ],
    }


async def call_tool(config: MCPConfig, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    async def action(session: Any) -> Any:
        return await session.call_tool(tool_name, arguments)

    result = await _run_with_session(config, action)
    return {
        "ok": not bool(result.isError),
        "endpoint": config.url,
        "tool": tool_name,
        "arguments": arguments,
        "structured_content": result.structuredContent,
        "content": [_content_item_to_json(item) for item in (result.content or [])],
    }


async def _run_with_session(
    config: MCPConfig,
    action: Callable[[Any], Awaitable[Any]],
) -> Any:
    import httpx
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client

    def httpx_client_factory(
        headers: dict[str, str] | None = None,
        timeout: httpx.Timeout | None = None,
        auth: httpx.Auth | None = None,
    ) -> httpx.AsyncClient:
        kwargs: dict[str, Any] = {
            "follow_redirects": True,
            "trust_env": config.trust_env,
        }
        if headers is not None:
            kwargs["headers"] = headers
        if timeout is not None:
            kwargs["timeout"] = timeout
        if auth is not None:
            kwargs["auth"] = auth
        return httpx.AsyncClient(**kwargs)

    async with streamablehttp_client(
        config.url,
        headers=config.headers,
        timeout=config.timeout_seconds,
        httpx_client_factory=httpx_client_factory,
    ) as (read_stream, write_stream, _get_session_id):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            return await action(session)


def _content_item_to_json(item: Any) -> dict[str, Any] | str:
    if hasattr(item, "model_dump"):
        return item.model_dump(mode="json")
    if hasattr(item, "text"):
        return {"type": "text", "text": item.text}
    return str(item)
