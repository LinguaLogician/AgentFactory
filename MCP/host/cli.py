from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from host.agent_host import LLMAgentHost


async def run_once(args: argparse.Namespace) -> None:
    agent = LLMAgentHost(
        config_path=args.config,
        model=args.model,
        verbose=args.verbose,
    )
    answer = await agent.answer(args.question)
    print(answer)


async def run_interactive(args: argparse.Namespace) -> None:
    agent = LLMAgentHost(
        config_path=args.config,
        model=args.model,
        verbose=args.verbose,
    )
    print("MCP Agent Host is ready. Type 'exit' to quit.")
    while True:
        question = input("> ").strip()
        if question.lower() in {"exit", "quit"}:
            return
        if not question:
            continue
        print(await agent.answer(question))


def main() -> None:
    parser = argparse.ArgumentParser(description="LLM Agent Host with MCP tool calling.")
    parser.add_argument("question", nargs="?", help="Question for the LLM agent.")
    parser.add_argument(
        "--config",
        default=str(Path(__file__).resolve().parents[1] / ".mcp.json"),
        help="Path to .mcp.json.",
    )
    parser.add_argument("--model", default=None, help="Override OPENAI_MODEL.")
    parser.add_argument("--verbose", action="store_true", help="Print MCP tool-calling trace.")
    args = parser.parse_args()

    if args.question:
        asyncio.run(run_once(args))
    else:
        asyncio.run(run_interactive(args))


if __name__ == "__main__":
    main()
