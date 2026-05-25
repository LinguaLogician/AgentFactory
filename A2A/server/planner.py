from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from server.llm import LLMClient


DEFAULT_STEP_GRAPH = {
    "intake": [],
    "market": ["intake"],
    "inventory": ["intake"],
    "pricing": ["inventory"],
    "logistics": ["intake", "inventory"],
    "compliance": ["intake"],
    "risk": ["market", "pricing", "logistics", "compliance"],
    "content": ["market", "pricing", "logistics", "compliance", "risk"],
}


@dataclass
class PlanStep:
    agent: str
    task: str
    depends_on: list[str] = field(default_factory=list)


@dataclass
class ExecutionPlan:
    objective: str
    steps: list[PlanStep]
    planner_notes: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "objective": self.objective,
            "planner_notes": self.planner_notes,
            "steps": [
                {"agent": step.agent, "task": step.task, "depends_on": step.depends_on}
                for step in self.steps
            ],
        }


class OrchestrationPlanner:
    def __init__(self, llm: LLMClient, available_agents: dict[str, str]) -> None:
        self.llm = llm
        self.available_agents = available_agents

    async def create_plan(self, user_request: str) -> ExecutionPlan:
        raw_plan = await self.llm.complete_json(
            system=(
                "You are the planning brain of an A2A multi-agent system. "
                "Select useful agents, define concrete tasks, and return valid JSON. "
                "Use only the listed agent ids."
            ),
            user=(
                "Available agents:\n"
                f"{self.available_agents}\n\n"
                "Return JSON with keys: objective, planner_notes, steps. "
                "steps must be an array of {agent, task, depends_on}. "
                "Include enough agents to make the plan operational.\n\n"
                f"User request:\n{user_request}"
            ),
            temperature=0.1,
        )
        return self._normalize_plan(raw_plan, user_request)

    def _normalize_plan(self, raw_plan: dict[str, Any], user_request: str) -> ExecutionPlan:
        objective = str(raw_plan.get("objective") or user_request)
        planner_notes = str(raw_plan.get("planner_notes") or "LLM generated plan normalized by guardrails.")
        raw_steps = raw_plan.get("steps") if isinstance(raw_plan.get("steps"), list) else []

        seen: set[str] = set()
        steps: list[PlanStep] = []
        for row in raw_steps:
            if not isinstance(row, dict):
                continue
            agent = str(row.get("agent", "")).strip()
            if agent not in DEFAULT_STEP_GRAPH or agent in seen:
                continue
            deps = [dep for dep in row.get("depends_on", []) if dep in DEFAULT_STEP_GRAPH]
            steps.append(
                PlanStep(
                    agent=agent,
                    task=str(row.get("task") or self._default_task(agent, objective)),
                    depends_on=deps or DEFAULT_STEP_GRAPH[agent],
                )
            )
            seen.add(agent)

        for agent, deps in DEFAULT_STEP_GRAPH.items():
            if agent not in seen:
                steps.append(PlanStep(agent=agent, task=self._default_task(agent, objective), depends_on=deps))

        return ExecutionPlan(objective=objective, steps=steps, planner_notes=planner_notes)

    def _default_task(self, agent: str, objective: str) -> str:
        return f"Contribute your {agent} analysis for: {objective}"
