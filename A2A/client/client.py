from __future__ import annotations

import argparse
import asyncio
import sys

import httpx

from common.client_pool import A2AClientPool
from common.config import load_settings
from common.protocol import pretty_json


async def ask_orchestrator(prompt: str, *, raw: bool = False) -> None:
    settings = load_settings()
    await _ensure_server_ready(f"{settings.public_base_url}/health")
    pool = A2AClientPool(
        {"orchestrator": settings.agent_url("orchestrator")},
        timeout_seconds=settings.a2a_timeout_seconds,
    )
    try:
        result = await pool.send_text("orchestrator", prompt)
        if raw:
            _safe_print(pretty_json(result.raw_events))
        elif isinstance(result.data, dict):
            details = result.data.get("details", {})
            report = details.get("final_report_markdown") or result.data.get("summary")
            _safe_print(report or result.text)
            _safe_print("\n--- A2A task id ---")
            _safe_print(result.task_id or "")
        else:
            _safe_print(result.text)
    finally:
        await pool.aclose()


async def _ensure_server_ready(health_url: str) -> None:
    try:
        async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
            response = await client.get(health_url)
            response.raise_for_status()
    except httpx.ConnectError as exc:
        raise RuntimeError(
            "A2A server is not running. Start it first in another terminal:\n"
            r"  cd D:\Development\DemoSpace\AgentFactory\A2A" "\n"
            "  python -m server"
        ) from exc
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"A2A server health check failed at {health_url}: "
            f"HTTP {exc.response.status_code}. Check whether port 8010 is occupied "
            "by another process or whether the server terminal shows a startup error."
        ) from exc
    except httpx.RequestError as exc:
        raise RuntimeError(f"A2A server health check failed at {health_url}: {exc}") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description="Send a request to the A2A orchestrator.")
    parser.add_argument("prompt", nargs="+", help="Business request for the multi-agent system.")
    parser.add_argument("--raw", action="store_true", help="Print raw A2A stream events.")
    args = parser.parse_args()
    asyncio.run(ask_orchestrator(" ".join(args.prompt), raw=args.raw))


def _safe_print(value: str) -> None:
    encoding = sys.stdout.encoding or "utf-8"
    text = str(value).encode(encoding, errors="replace").decode(encoding, errors="replace")
    print(text)


if __name__ == "__main__":
    main()
