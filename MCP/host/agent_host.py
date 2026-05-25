from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import AsyncOpenAI

from client.mcp_client import RemoteMCPClient, tools_to_openai_functions


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SYSTEM_PROMPT = """
You are a helpful LLM agent. You can call MCP tools when they are useful.
Use tools for current facts, calculations, web fetching, weather, and server-side data.
When a tool result is returned, explain the result in the user's language.
If no tool is needed, answer directly.
""".strip()


class LLMAgentHost:
    def __init__(
        self,
        config_path: str | Path | None = None,
        model: str | None = None,
        verbose: bool = False,
    ) -> None:
        load_dotenv(PROJECT_ROOT / ".env")
        self.mcp_client = RemoteMCPClient(config_path)
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        self.verbose = verbose

        base_url = os.getenv("OPENAI_BASE_URL") or None
        api_key = os.getenv("OPENAI_API_KEY") or "EMPTY"
        self.llm = AsyncOpenAI(api_key=api_key, base_url=base_url)

    async def answer(self, question: str) -> str:
        mcp_tools = await self.mcp_client.list_tools()
        llm_tools = tools_to_openai_functions(mcp_tools)

        if self.verbose:
            tool_names = ", ".join(tool.exposed_name for tool in mcp_tools)
            print(f"[host] MCP tools loaded: {tool_names}")

        messages: list[dict[str, Any]] = [
            {"role": "system", "content": DEFAULT_SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ]

        for _ in range(8):
            response = await self.llm.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=llm_tools,
                tool_choice="auto",
            )
            assistant_message = response.choices[0].message
            messages.append(assistant_message.model_dump(exclude_none=True))

            if not assistant_message.tool_calls:
                return assistant_message.content or ""

            for tool_call in assistant_message.tool_calls:
                tool_name = tool_call.function.name
                try:
                    arguments = json.loads(tool_call.function.arguments or "{}")
                except json.JSONDecodeError:
                    arguments = {}

                if self.verbose:
                    print(f"[host] calling {tool_name} with {json.dumps(arguments, ensure_ascii=False)}")

                try:
                    tool_result = await self.mcp_client.call_tool(tool_name, arguments)
                except Exception as exc:
                    tool_result = json.dumps(
                        {
                            "is_error": True,
                            "content": [{"type": "text", "text": str(exc)}],
                        },
                        ensure_ascii=False,
                    )

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": tool_name,
                        "content": tool_result,
                    }
                )

        raise RuntimeError("The agent exceeded the maximum number of tool-calling rounds.")
