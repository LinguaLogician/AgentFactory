from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, List

from harness.scenarios.base import Scenario


@dataclass(frozen=True)
class EvaluationResult:
    score: float
    passed: bool
    required_tool_hits: Dict[str, bool]
    expected_signal_hits: Dict[str, bool]
    notes: List[str]

    def as_dict(self) -> Dict[str, Any]:
        return {
            "score": self.score,
            "passed": self.passed,
            "required_tool_hits": self.required_tool_hits,
            "expected_signal_hits": self.expected_signal_hits,
            "notes": self.notes,
        }


class DeterministicEvaluator:
    """Scenario evaluator based on trace evidence, not a mocked LLM judge."""

    def evaluate(self, scenario: Scenario, events: List[Dict[str, Any]]) -> EvaluationResult:
        called_tools = [
            event["payload"].get("tool_name")
            for event in events
            if event.get("type") == "tool_call"
        ]
        required_tool_hits = {
            tool: tool in called_tools for tool in scenario.required_tools
        }

        final_payloads = [
            event["payload"].get("final", {})
            for event in events
            if event.get("type") == "agent_final"
        ]
        final_text = json.dumps(final_payloads[-1] if final_payloads else {}, ensure_ascii=False)
        final_text_lower = final_text.lower()
        expected_signal_hits = {
            signal: signal.lower() in final_text_lower for signal in scenario.expected_signals
        }

        tool_score = sum(required_tool_hits.values()) / max(len(required_tool_hits), 1)
        signal_score = sum(expected_signal_hits.values()) / max(len(expected_signal_hits), 1)
        score = round((tool_score * 0.55) + (signal_score * 0.45), 3)
        notes: List[str] = []
        if not final_payloads:
            notes.append("No final answer was recorded.")
        missing_tools = [name for name, hit in required_tool_hits.items() if not hit]
        if missing_tools:
            notes.append(f"Missing required tools: {', '.join(missing_tools)}")
        missing_signals = [name for name, hit in expected_signal_hits.items() if not hit]
        if missing_signals:
            notes.append(f"Missing expected final signals: {', '.join(missing_signals)}")
        return EvaluationResult(
            score=score,
            passed=score >= 0.8 and not missing_tools,
            required_tool_hits=required_tool_hits,
            expected_signal_hits=expected_signal_hits,
            notes=notes,
        )
