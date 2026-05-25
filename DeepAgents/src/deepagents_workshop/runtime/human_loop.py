from __future__ import annotations

import json
from typing import Any

from langgraph.types import Command
from rich.prompt import Prompt

from deepagents_workshop.runtime.output import console, print_final


def resolve_interrupts(agent: Any, result: Any, config: dict[str, Any]) -> Any:
    current = result
    while True:
        interrupts = getattr(current, "interrupts", None)
        if not interrupts:
            return current

        decisions = []
        for index, interrupt in enumerate(interrupts, start=1):
            action_request = getattr(interrupt, "value", interrupt)
            for action, allowed_decisions in _iter_action_requests(action_request):
                console.print_json(
                    data={
                        "pending_action": index,
                        "tool": action.get("name"),
                        "args": action.get("args"),
                        "allowed_decisions": allowed_decisions,
                    }
                )
                default = "reject" if "reject" in allowed_decisions else allowed_decisions[0]
                decision = Prompt.ask(
                    "Decision",
                    choices=allowed_decisions,
                    default=default,
                )
                if decision == "edit":
                    edited_args = Prompt.ask("Edited action args as JSON")
                    decisions.append(
                        {
                            "type": "edit",
                            "edited_action": {
                                "name": action.get("name"),
                                "args": json.loads(edited_args),
                            },
                        }
                    )
                elif decision == "approve":
                    decisions.append({"type": "approve"})
                else:
                    decisions.append({"type": "reject"})

        current = agent.invoke(
            Command(resume={"decisions": decisions}),
            config=config,
            version="v2",
        )


def print_review_result(result: Any) -> None:
    print_final(result, title="Review Result")


def _iter_action_requests(interrupt_value: Any) -> list[tuple[dict[str, Any], list[str]]]:
    if not isinstance(interrupt_value, dict):
        return [({"name": "unknown", "args": interrupt_value}, ["approve", "reject"])]

    action_requests = interrupt_value.get("action_requests") or [interrupt_value]
    review_configs = interrupt_value.get("review_configs") or []
    config_map = {
        config.get("action_name"): config
        for config in review_configs
        if isinstance(config, dict)
    }

    resolved = []
    for action in action_requests:
        if not isinstance(action, dict):
            resolved.append(({"name": "unknown", "args": action}, ["approve", "reject"]))
            continue
        review_config = config_map.get(action.get("name"), {})
        allowed_decisions = review_config.get("allowed_decisions") or ["approve", "edit", "reject"]
        resolved.append((action, list(allowed_decisions)))
    return resolved
