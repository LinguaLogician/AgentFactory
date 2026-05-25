from __future__ import annotations

from dataclasses import dataclass

from a2a.types.a2a_pb2 import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentProvider,
    AgentSkill,
)
from a2a.utils.constants import PROTOCOL_VERSION_CURRENT, TransportProtocol


@dataclass(frozen=True)
class AgentCardSpec:
    name: str
    title: str
    description: str
    skill_tags: list[str]
    examples: list[str]


def build_agent_card(spec: AgentCardSpec, url: str) -> AgentCard:
    return AgentCard(
        name=spec.title,
        description=spec.description,
        provider=AgentProvider(
            organization="AgentFactory A2A",
            url="https://a2a-protocol.org",
        ),
        version="0.1.0",
        supported_interfaces=[
            AgentInterface(
                url=f"{url.rstrip('/')}/",
                protocol_binding=TransportProtocol.JSONRPC.value,
                protocol_version=PROTOCOL_VERSION_CURRENT,
            )
        ],
        capabilities=AgentCapabilities(streaming=True, push_notifications=False),
        default_input_modes=["text/plain", "application/json"],
        default_output_modes=["text/plain", "application/json"],
        skills=[
            AgentSkill(
                id=f"{spec.name}-primary",
                name=spec.title,
                description=spec.description,
                tags=spec.skill_tags,
                examples=spec.examples,
                input_modes=["text/plain", "application/json"],
                output_modes=["text/plain", "application/json"],
            )
        ],
    )


def default_card_specs() -> dict[str, AgentCardSpec]:
    return {
        "orchestrator": AgentCardSpec(
            name="orchestrator",
            title="Orchestrator Agent",
            description="Plans the work with an LLM and calls specialist agents over A2A.",
            skill_tags=["planning", "coordination", "a2a"],
            examples=["Plan a product launch with pricing, compliance, logistics, and risks."],
        ),
        "intake": AgentCardSpec(
            name="intake",
            title="Intake Agent",
            description="Extracts launch objectives, constraints, regions, and success criteria.",
            skill_tags=["requirements", "llm", "intake"],
            examples=["Extract requirements from this launch request."],
        ),
        "market": AgentCardSpec(
            name="market",
            title="Market Agent",
            description="Analyzes target segments, positioning, and competitor archetypes with an LLM.",
            skill_tags=["market", "strategy", "llm"],
            examples=["Analyze market positioning for an AI support add-on."],
        ),
        "inventory": AgentCardSpec(
            name="inventory",
            title="Inventory Agent",
            description="Matches launch needs to local catalog data and checks sellable capacity.",
            skill_tags=["inventory", "catalog", "operations"],
            examples=["Check catalog readiness for an analytics software launch."],
        ),
        "pricing": AgentCardSpec(
            name="pricing",
            title="Pricing Agent",
            description="Computes bundle price, launch discount, and margin guardrails.",
            skill_tags=["pricing", "finance", "margin"],
            examples=["Calculate launch pricing from matched catalog items."],
        ),
        "logistics": AgentCardSpec(
            name="logistics",
            title="Logistics Agent",
            description="Plans fulfillment nodes from warehouse capacity and region data.",
            skill_tags=["logistics", "fulfillment", "capacity"],
            examples=["Select fulfillment nodes for a North America launch."],
        ),
        "compliance": AgentCardSpec(
            name="compliance",
            title="Compliance Agent",
            description="Runs policy checks against local compliance rules.",
            skill_tags=["compliance", "policy", "risk"],
            examples=["Check EU privacy and enterprise security requirements."],
        ),
        "risk": AgentCardSpec(
            name="risk",
            title="Risk Agent",
            description="Aggregates findings into launch risks, decision, and mitigations.",
            skill_tags=["risk", "decision", "mitigation"],
            examples=["Produce the launch risk decision from specialist findings."],
        ),
        "content": AgentCardSpec(
            name="content",
            title="Content Agent",
            description="Uses an LLM to write the final decision-ready launch brief.",
            skill_tags=["writing", "brief", "llm"],
            examples=["Write the final launch brief from specialist outputs."],
        ),
    }
