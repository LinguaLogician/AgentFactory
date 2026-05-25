from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp.types import CallToolResult, Tool

from client.config import MCPServerConfig, load_mcp_servers


_SAFE_TOOL_NAME_PATTERN = re.compile(r"[^A-Za-z0-9_]")


@dataclass(frozen=True)
class MCPToolRef:
    exposed_name: str
    server_name: str
    tool_name: str
    description: str
    input_schema: dict[str, Any]


class RemoteMCPClient:
    def __init__(self, config_path: str | Path | None = None) -> None:
        self.servers = load_mcp_servers(config_path)

    async def list_tools(self) -> list[MCPToolRef]:
        tool_groups = await self._run_for_all_servers(self._list_server_tools)
        tools: list[MCPToolRef] = []
        for server, server_tools in tool_groups:
            safe_server_name = self._safe_name(server.name)
            for tool in server_tools:
                tools.append(
                    MCPToolRef(
                        exposed_name=f"{safe_server_name}__{self._safe_name(tool.name)}",
                        server_name=server.name,
                        tool_name=tool.name,
                        description=tool.description or "",
                        input_schema=dict(tool.inputSchema or {"type": "object"}),
                    )
                )
        return tools

    async def call_tool(self, exposed_name: str, arguments: dict[str, Any] | None = None) -> str:
        tool_map = {tool.exposed_name: tool for tool in await self.list_tools()}
        tool_ref = tool_map.get(exposed_name)
        if not tool_ref:
            known = ", ".join(sorted(tool_map))
            raise ValueError(f"Unknown MCP tool {exposed_name!r}. Known tools: {known}")

        server = self._get_server(tool_ref.server_name)
        result = await self._run_with_session(
            server,
            lambda session: session.call_tool(tool_ref.tool_name, arguments or {}),
        )
        return self._result_to_text(result)

    async def _list_server_tools(self, server: MCPServerConfig) -> list[Tool]:
        result = await self._run_with_session(server, lambda session: session.list_tools())
        return list(result.tools)

    async def _run_for_all_servers(
        self,
        action: Callable[[MCPServerConfig], Awaitable[list[Tool]]],
    ) -> list[tuple[MCPServerConfig, list[Tool]]]:
        results = []
        for server in self.servers:
            results.append((server, await action(server)))
        return results

    async def _run_with_session(
        self,
        server: MCPServerConfig,
        action: Callable[[ClientSession], Awaitable[Any]],
    ) -> Any:
        def httpx_client_factory(
            headers: dict[str, str] | None = None,
            timeout: httpx.Timeout | None = None,
            auth: httpx.Auth | None = None,
        ) -> httpx.AsyncClient:
            kwargs: dict[str, Any] = {
                "follow_redirects": True,
                "trust_env": server.trust_env,
            }
            if headers is not None:
                kwargs["headers"] = headers
            if timeout is not None:
                kwargs["timeout"] = timeout
            if auth is not None:
                kwargs["auth"] = auth
            return httpx.AsyncClient(**kwargs)

        async with streamablehttp_client(
            server.url,
            headers=server.headers,
            timeout=server.timeout,
            httpx_client_factory=httpx_client_factory,
        ) as (read_stream, write_stream, _get_session_id):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                return await action(session)

    def _get_server(self, server_name: str) -> MCPServerConfig:
        for server in self.servers:
            if server.name == server_name:
                return server
        raise ValueError(f"Unknown server: {server_name}")

    @staticmethod
    def _safe_name(name: str) -> str:
        safe = _SAFE_TOOL_NAME_PATTERN.sub("_", name)
        if safe and safe[0].isdigit():
            safe = f"tool_{safe}"
        return safe

    @staticmethod
    def _result_to_text(result: CallToolResult) -> str:
        payload: dict[str, Any] = {
            "is_error": bool(result.isError),
            "content": [],
        }
        if result.structuredContent is not None:
            payload["structured_content"] = result.structuredContent

        for item in result.content or []:
            if hasattr(item, "text"):
                payload["content"].append({"type": "text", "text": item.text})
            elif hasattr(item, "model_dump"):
                payload["content"].append(item.model_dump(mode="json"))
            else:
                payload["content"].append(str(item))

        return json.dumps(payload, ensure_ascii=False, indent=2)


def tools_to_openai_functions(tools: list[MCPToolRef]) -> list[dict[str, Any]]:
    openai_tools: list[dict[str, Any]] = []
    for tool in tools:
        description = tool.description or f"MCP tool {tool.tool_name} from {tool.server_name}."
        schema = dict(tool.input_schema or {"type": "object"})
        schema.setdefault("type", "object")
        schema.setdefault("properties", {})

        openai_tools.append(
            {
                "type": "function",
                "function": {
                    "name": tool.exposed_name,
                    "description": f"[MCP server: {tool.server_name}] {description}",
                    "parameters": schema,
                },
            }
        )
    return openai_tools
