from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from agent_service_operator.config import load_service_config
from agent_service_operator.health import build_health_report
from agent_service_operator.mcp_gateway import call_tool, list_tools
from agent_service_operator.a2a_gateway import send_text
from agent_service_operator.reporting import print_json


def parse_scalar(value: str) -> Any:
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def parse_arg_items(items: list[str]) -> dict[str, Any]:
    arguments: dict[str, Any] = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"--arg expects key=value, got {item!r}.")
        key, raw_value = item.split("=", 1)
        if not key:
            raise ValueError("--arg key cannot be empty.")
        arguments[key] = parse_scalar(raw_value)
    return arguments


async def run(args: argparse.Namespace) -> None:
    config = load_service_config(args.config)

    if args.command == "health":
        print_json(await build_health_report(config))
        return

    if args.command == "mcp":
        if args.mcp_command == "list":
            print_json(await list_tools(config.mcp))
            return
        if args.mcp_command == "call":
            arguments = parse_arg_items(args.arg)
            json_arguments = json.loads(args.args)
            if not isinstance(json_arguments, dict):
                raise ValueError("--args must be a JSON object.")
            arguments.update(json_arguments)
            print_json(await call_tool(config.mcp, args.tool, arguments))
            return

    if args.command == "a2a" and args.a2a_command == "send":
        prompt = " ".join(args.prompt).strip()
        if not prompt:
            raise ValueError("Prompt cannot be empty.")
        print_json(await send_text(config.a2a, args.agent, prompt, include_raw=args.raw))
        return

    raise ValueError(f"Unsupported command: {args.command}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Operate local MCP and A2A services.")
    parser.add_argument("--config", default=None, help="Path to service-endpoints.json.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("health", help="Check configured local service readiness.")

    mcp_parser = subparsers.add_parser("mcp", help="Interact with the MCP endpoint.")
    mcp_subparsers = mcp_parser.add_subparsers(dest="mcp_command", required=True)
    mcp_subparsers.add_parser("list", help="List available MCP tools.")
    mcp_call = mcp_subparsers.add_parser("call", help="Call an MCP tool by its actual name.")
    mcp_call.add_argument("tool", help="Tool name exposed by the MCP server.")
    mcp_call.add_argument("--args", default="{}", help="JSON object with tool arguments.")
    mcp_call.add_argument(
        "--arg",
        action="append",
        default=[],
        help="Single tool argument as key=value. Can be repeated.",
    )

    a2a_parser = subparsers.add_parser("a2a", help="Interact with the A2A endpoint.")
    a2a_subparsers = a2a_parser.add_subparsers(dest="a2a_command", required=True)
    a2a_send = a2a_subparsers.add_parser("send", help="Send text to an A2A agent.")
    a2a_send.add_argument("prompt", nargs="+", help="Request text.")
    a2a_send.add_argument("--agent", default="orchestrator", help="Configured agent name.")
    a2a_send.add_argument("--raw", action="store_true", help="Include raw stream events.")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        asyncio.run(run(args))
    except Exception as exc:
        print_json({"ok": False, "error": str(exc)})
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
