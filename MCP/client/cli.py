from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from client.mcp_client import RemoteMCPClient


async def list_tools(config: str | None) -> None:
    client = RemoteMCPClient(config)
    tools = await client.list_tools()
    for tool in tools:
        print(f"{tool.exposed_name}")
        print(f"  server: {tool.server_name}")
        print(f"  actual: {tool.tool_name}")
        print(f"  description: {tool.description}")
        print()


async def call_tool(config: str | None, name: str, args_json: str) -> None:
    client = RemoteMCPClient(config)
    arguments = json.loads(args_json)
    result = await client.call_tool(name, arguments)
    print(result)


def parse_scalar(value: str) -> object:
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def parse_arguments(args_json: str, arg_items: list[str]) -> dict[str, object]:
    arguments = json.loads(args_json)
    if not isinstance(arguments, dict):
        raise ValueError("--args must be a JSON object.")

    for item in arg_items:
        if "=" not in item:
            raise ValueError(f"--arg expects key=value, got {item!r}.")
        key, value = item.split("=", 1)
        arguments[key] = parse_scalar(value)

    return arguments


async def call_tool_with_args(
    config: str | None,
    name: str,
    args_json: str,
    arg_items: list[str],
) -> None:
    client = RemoteMCPClient(config)
    arguments = parse_arguments(args_json, arg_items)
    result = await client.call_tool(name, arguments)
    print(result)


def main() -> None:
    parser = argparse.ArgumentParser(description="MCP client utility.")
    parser.add_argument(
        "--config",
        type=str,
        default=str(Path(__file__).resolve().parents[1] / ".mcp.json"),
        help="Path to .mcp.json.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list-tools", help="List tools discovered from .mcp.json.")

    call_parser = subparsers.add_parser("call", help="Call an exposed MCP tool.")
    call_parser.add_argument("name", help="Exposed tool name, for example demo_tools__calculate.")
    call_parser.add_argument(
        "--args",
        default="{}",
        help="JSON object passed as tool arguments.",
    )
    call_parser.add_argument(
        "--arg",
        action="append",
        default=[],
        help="Single argument as key=value. Can be repeated and is PowerShell-friendly.",
    )

    args = parser.parse_args()
    if args.command == "list-tools":
        asyncio.run(list_tools(args.config))
    elif args.command == "call":
        asyncio.run(call_tool_with_args(args.config, args.name, args.args, args.arg))


if __name__ == "__main__":
    main()
