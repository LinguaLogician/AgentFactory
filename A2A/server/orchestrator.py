from __future__ import annotations

import asyncio
from typing import Any

from common.client_pool import A2AClientPool
from common.protocol import compact_json
from server.planner import ExecutionPlan, OrchestrationPlanner, PlanStep


class OrchestratorService:
    name = "orchestrator"
    title = "Orchestrator Agent"
    description = "Uses an LLM to plan work and coordinates specialist agents over A2A."

    def __init__(self, planner: OrchestrationPlanner, client_pool: A2AClientPool) -> None:
        self.planner = planner
        self.client_pool = client_pool

    async def run(self, input_text: str) -> dict[str, Any]:
        plan = await self.planner.create_plan(input_text)
        outputs = await self._execute_plan(plan, input_text)
        content = outputs.get("content", {})
        report = content.get("details", {}).get("report_markdown") or content.get("summary", "")
        return {
            "agent": self.name,
            "summary": report[:800] if report else "Orchestration completed.",
            "details": {
                "plan": plan.as_dict(),
                "agent_outputs": outputs,
                "final_report_markdown": report,
            },
            "next_actions": _collect_next_actions(outputs),
        }

    async def _execute_plan(self, plan: ExecutionPlan, user_request: str) -> dict[str, Any]:
        pending = {step.agent: step for step in plan.steps}
        outputs: dict[str, Any] = {}

        while pending:
            ready = [
                step
                for step in pending.values()
                if all(dependency in outputs for dependency in step.depends_on)
            ]
            if not ready:
                blocked = ", ".join(sorted(pending))
                raise RuntimeError(f"Planner produced unresolved dependencies: {blocked}")

            batch_results = await asyncio.gather(
                *[self._call_specialist(step, plan, user_request, outputs) for step in ready]
            )
            for step, result in zip(ready, batch_results, strict=True):
                outputs[step.agent] = result
                pending.pop(step.agent, None)

        return outputs

    async def _call_specialist(
        self,
        step: PlanStep,
        plan: ExecutionPlan,
        user_request: str,
        outputs: dict[str, Any],
    ) -> dict[str, Any]:
        payload = {
            "objective": plan.objective,
            "user_request": user_request,
            "task": step.task,
            "planner_notes": plan.planner_notes,
            "previous_findings": outputs,
        }
        result = await self.client_pool.send_text(step.agent, compact_json(payload))
        if isinstance(result.data, dict):
            return result.data
        return {
            "agent": step.agent,
            "summary": result.text,
            "details": {"raw_text": result.text, "task_id": result.task_id},
            "next_actions": [],
        }


def _collect_next_actions(outputs: dict[str, Any]) -> list[str]:
    actions: list[str] = []
    for output in outputs.values():
        for action in output.get("next_actions", []):
            if action and action not in actions:
                actions.append(action)
    return actions[:12]
