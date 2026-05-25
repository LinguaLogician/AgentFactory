from __future__ import annotations

from starlette.applications import Starlette
from starlette.routing import Mount

from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes.agent_card_routes import create_agent_card_routes
from a2a.server.routes.jsonrpc_routes import create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore

from server.agents.cards import AgentCardSpec, build_agent_card
from server.agents.executors import RunnableAgent, RunnableAgentExecutor


def create_a2a_agent_app(spec: AgentCardSpec, runnable: RunnableAgent, agent_url: str) -> Starlette:
    agent_card = build_agent_card(spec, agent_url)
    handler = DefaultRequestHandler(
        agent_executor=RunnableAgentExecutor(runnable),
        task_store=InMemoryTaskStore(),
        agent_card=agent_card,
    )
    return Starlette(
        routes=[
            *create_agent_card_routes(agent_card),
            *create_jsonrpc_routes(handler, rpc_url="/"),
        ]
    )


def mount_agents(runnables: dict[str, RunnableAgent], specs: dict[str, AgentCardSpec], base_url: str) -> list[Mount]:
    mounts: list[Mount] = []
    for name, runnable in runnables.items():
        app = create_a2a_agent_app(specs[name], runnable, f"{base_url.rstrip('/')}/agents/{name}")
        mounts.append(Mount(f"/agents/{name}", app=app, name=f"agent-{name}"))
    return mounts
