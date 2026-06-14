from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from harness.agents import IncidentCommanderAgent
from harness.config import Settings
from harness.llm import ChatClient
from harness.runtime.evaluator import DeterministicEvaluator, EvaluationResult
from harness.runtime.json_protocol import parse_agent_json
from harness.runtime.policy import ToolPolicy
from harness.runtime.trace import TraceRecorder
from harness.scenarios.base import Scenario
from harness.tools import ToolRegistry


@dataclass(frozen=True)
class RunResult:
    run_id: str
    trace_path: Path
    final: Dict[str, Any]
    evaluation: EvaluationResult


class AgentRunner:
    def __init__(
        self,
        settings: Settings,
        agent: IncidentCommanderAgent,
        registry: ToolRegistry,
        chat_client: ChatClient | None = None,
    ) -> None:
        self.settings = settings
        self.agent = agent
        self.registry = registry
        self.chat_client = chat_client or ChatClient(settings)

    def run(self, scenario: Scenario, max_steps: int = 10) -> RunResult:
        run_id = f"{scenario.id}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        trace_path = self.settings.output_dir / "traces" / f"{run_id}.jsonl"
        recorder = TraceRecorder(trace_path)
        policy = ToolPolicy.from_iterable(scenario.allowed_risk_levels)
        messages = self.agent.build_initial_messages(
            scenario=scenario,
            tool_catalog=self.registry.render_for_prompt(),
        )
        recorder.record(
            "run_started",
            {
                "run_id": run_id,
                "scenario_id": scenario.id,
                "scenario_title": scenario.title,
                "allowed_risk_levels": scenario.allowed_risk_levels,
                "llm_model": self.settings.llm_model,
            },
        )

        final: Dict[str, Any] = {}
        for step in range(1, max_steps + 1):
            try:
                completion = self.chat_client.complete(messages)
            except Exception as exc:
                final = {
                    "error": "llm_error",
                    "message": f"{type(exc).__name__}: {exc}",
                }
                recorder.record("llm_error", {"step": step, "error": final["message"]})
                recorder.record("agent_final", {"step": step, "final": final})
                evaluation = DeterministicEvaluator().evaluate(scenario, recorder.events)
                recorder.record("evaluation", evaluation.as_dict())
                return RunResult(
                    run_id=run_id,
                    trace_path=trace_path,
                    final=final,
                    evaluation=evaluation,
                )
            raw_response = completion.content
            recorder.record(
                "llm_response",
                {
                    "step": step,
                    "content": raw_response,
                    "usage": completion.raw.get("usage", {}),
                },
            )

            try:
                decision = parse_agent_json(raw_response)
            except ValueError as exc:
                correction = self.agent.build_correction_message(str(exc), raw_response)
                messages.append({"role": "assistant", "content": raw_response})
                messages.append(correction)
                recorder.record("protocol_error", {"step": step, "error": str(exc)})
                continue

            messages.append({"role": "assistant", "content": json.dumps(decision, ensure_ascii=False)})
            if "tool_call" in decision:
                tool_call = decision["tool_call"]
                tool_name = str(tool_call.get("name", ""))
                arguments = tool_call.get("arguments") or {}
                if not isinstance(arguments, dict):
                    arguments = {}
                try:
                    tool = self.registry.get(tool_name)
                    allowed, reason = policy.authorize(tool)
                    if allowed:
                        observation = tool.run(arguments)
                    else:
                        observation = {
                            "ok": False,
                            "error": reason,
                            "risk_level": tool.risk_level,
                        }
                except Exception as exc:
                    observation = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

                recorder.record(
                    "tool_call",
                    {
                        "step": step,
                        "tool_name": tool_name,
                        "arguments": arguments,
                        "observation": observation,
                    },
                )
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "TOOL_OBSERVATION\n"
                            + json.dumps(
                                {
                                    "tool_name": tool_name,
                                    "arguments": arguments,
                                    "observation": observation,
                                },
                                ensure_ascii=False,
                                indent=2,
                            )
                        ),
                    }
                )
                continue

            if "final" in decision:
                final = decision["final"]
                recorder.record("agent_final", {"step": step, "final": final})
                evaluation = DeterministicEvaluator().evaluate(scenario, recorder.events)
                recorder.record("evaluation", evaluation.as_dict())
                return RunResult(
                    run_id=run_id,
                    trace_path=trace_path,
                    final=final,
                    evaluation=evaluation,
                )

            recorder.record(
                "protocol_error",
                {"step": step, "error": "JSON object must contain tool_call or final."},
            )
            messages.append(
                {
                    "role": "user",
                    "content": "请继续，但必须输出包含 tool_call 或 final 的合法 JSON 对象。",
                }
            )

        final = {
            "error": "max_steps_exceeded",
            "message": f"Agent did not finish within {max_steps} steps.",
        }
        recorder.record("agent_final", {"step": max_steps, "final": final})
        evaluation = DeterministicEvaluator().evaluate(scenario, recorder.events)
        recorder.record("evaluation", evaluation.as_dict())
        return RunResult(run_id=run_id, trace_path=trace_path, final=final, evaluation=evaluation)
