from __future__ import annotations

import argparse
from contextlib import asynccontextmanager
from typing import AsyncIterator

import uvicorn

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from common.client_pool import A2AClientPool
from common.config import Settings, load_settings
from server.agents.cards import default_card_specs
from server.agents.factory import mount_agents
from server.domain.knowledge import KnowledgeBase
from server.domain.specialists import (
    ComplianceSpecialist,
    ContentSpecialist,
    IntakeSpecialist,
    InventorySpecialist,
    LogisticsSpecialist,
    MarketSpecialist,
    PricingSpecialist,
    RiskSpecialist,
)
from server.llm import LLMClient
from server.orchestrator import OrchestratorService
from server.planner import OrchestrationPlanner


def build_app(settings: Settings | None = None) -> Starlette:
    settings = settings or load_settings()
    specs = default_card_specs()
    kb = KnowledgeBase()
    llm = LLMClient(settings)

    specialist_agents = {
        "intake": IntakeSpecialist(llm),
        "market": MarketSpecialist(llm),
        "inventory": InventorySpecialist(kb),
        "pricing": PricingSpecialist(),
        "logistics": LogisticsSpecialist(kb),
        "compliance": ComplianceSpecialist(kb),
        "risk": RiskSpecialist(),
        "content": ContentSpecialist(llm),
    }
    specialist_urls = {name: settings.agent_url(name) for name in specialist_agents}
    client_pool = A2AClientPool(specialist_urls, timeout_seconds=settings.a2a_timeout_seconds)
    planner = OrchestrationPlanner(
        llm=llm,
        available_agents={name: specs[name].description for name in specialist_agents},
    )
    runnables = {
        "orchestrator": OrchestratorService(planner, client_pool),
        **specialist_agents,
    }

    @asynccontextmanager
    async def lifespan(app: Starlette) -> AsyncIterator[None]:
        app.state.client_pool = client_pool
        app.state.llm = llm
        yield
        await client_pool.aclose()
        await llm.aclose()

    async def health(_: Request) -> JSONResponse:
        return JSONResponse(
            {
                "status": "ok",
                "agents": {
                    name: {
                        "card": f"{settings.agent_url(name)}/.well-known/agent-card.json",
                        "rpc": f"{settings.agent_url(name)}/",
                    }
                    for name in runnables
                },
            }
        )

    return Starlette(
        routes=[
            Route("/health", endpoint=health, methods=["GET"]),
            *mount_agents(runnables, specs, settings.public_base_url),
        ],
        lifespan=lifespan,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the A2A multi-agent server.")
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--log-level", default=None)
    args = parser.parse_args()

    settings = load_settings()
    host = args.host or settings.host
    port = args.port or settings.port
    log_level = args.log_level or settings.log_level

    uvicorn.run(build_app(settings), host=host, port=port, log_level=log_level)


if __name__ == "__main__":
    main()
