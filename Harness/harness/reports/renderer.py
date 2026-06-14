from __future__ import annotations

import json
from pathlib import Path

from harness.runtime.runner import RunResult
from harness.scenarios.base import Scenario


def render_markdown_report(result: RunResult, scenario: Scenario, report_path: Path) -> Path:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    evaluation = result.evaluation.as_dict()
    lines = [
        f"# Harness Run Report: {scenario.title}",
        "",
        f"- Run ID: `{result.run_id}`",
        f"- Scenario: `{scenario.id}`",
        f"- Trace: `{result.trace_path}`",
        f"- Score: `{evaluation['score']}`",
        f"- Passed: `{evaluation['passed']}`",
        "",
        "## Final Answer",
        "",
        "```json",
        json.dumps(result.final, ensure_ascii=False, indent=2),
        "```",
        "",
        "## Evaluation",
        "",
        "```json",
        json.dumps(evaluation, ensure_ascii=False, indent=2),
        "```",
    ]
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path
