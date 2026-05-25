from __future__ import annotations

import argparse
import asyncio

import httpx
import uvicorn

from client.client import ask_orchestrator
from common.config import load_settings
from server.server import build_app


async def run_once(prompt: str) -> None:
    settings = load_settings()
    config = uvicorn.Config(
        build_app(settings),
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level,
    )
    server = uvicorn.Server(config)
    server_task = asyncio.create_task(server.serve())
    try:
        await _wait_until_ready(f"{settings.public_base_url}/health")
        await ask_orchestrator(prompt)
    finally:
        server.should_exit = True
        await server_task


async def _wait_until_ready(url: str) -> None:
    async with httpx.AsyncClient(timeout=2, trust_env=False) as client:
        for _ in range(60):
            try:
                response = await client.get(url)
                if response.status_code == 200:
                    return
            except httpx.RequestError:
                pass
            await asyncio.sleep(0.25)
    raise TimeoutError(f"A2A server did not become ready at {url}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the server and send one request.")
    parser.add_argument(
        "prompt",
        nargs="*",
        default=[
            "Plan a North America and Europe launch for an AI support automation add-on "
            "for enterprise customers. Include pricing, logistics, compliance, and risks."
        ],
    )
    args = parser.parse_args()
    prompt = " ".join(args.prompt)
    asyncio.run(run_once(prompt))


if __name__ == "__main__":
    main()
