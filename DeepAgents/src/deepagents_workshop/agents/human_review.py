from __future__ import annotations

from deepagents import create_deep_agent
from langgraph.checkpoint.memory import MemorySaver

from deepagents_workshop.config import RuntimeSettings, load_settings
from deepagents_workshop.tools.github import (
    create_github_issue,
    get_recent_github_commits,
    search_github_issues,
)
from deepagents_workshop.tools.notifications import send_slack_notice
from deepagents_workshop.tools.status import get_github_platform_status


SYSTEM_PROMPT = """
You are an incident response coordinator for engineering operations.

Read real operational signals first. If a write action is useful, prepare the exact action and wait for human approval.
Never claim an issue or notification was created unless the write tool returns success.

Final answer requirements:
- Summarize the evidence used.
- Explain each proposed write action before calling it.
- After approval flow completes, report which actions succeeded or were rejected.
""".strip()


def build_human_review_agent(settings: RuntimeSettings | None = None):
    active_settings = settings or load_settings()
    return create_deep_agent(
        model=active_settings.agent_model,
        system_prompt=SYSTEM_PROMPT,
        tools=[
            get_github_platform_status,
            search_github_issues,
            get_recent_github_commits,
            create_github_issue,
            send_slack_notice,
        ],
        interrupt_on={
            "create_github_issue": {
                "allowed_decisions": ["approve", "edit", "reject"],
            },
            "send_slack_notice": {
                "allowed_decisions": ["approve", "edit", "reject"],
            },
        },
        checkpointer=MemorySaver(),
        subagents=[
            {
                "name": "signal-investigator",
                "description": "Checks platform status, repository issues, and recent commits.",
                "system_prompt": (
                    "Use read-only tools to collect evidence. Save findings to incident_signals.md. "
                    "Do not call write tools."
                ),
                "tools": [
                    get_github_platform_status,
                    search_github_issues,
                    get_recent_github_commits,
                ],
            },
            {
                "name": "action-writer",
                "description": "Drafts issue and notification text for approval.",
                "system_prompt": (
                    "Draft concrete write actions from collected evidence. Keep titles and bodies specific, "
                    "then call the appropriate write tool only when the main flow asks for it."
                ),
                "tools": [create_github_issue, send_slack_notice],
            },
        ],
    )


def build_review_prompt(repo: str, incident: str, days: int) -> str:
    return f"""
Coordinate incident review for repository {repo}.

Incident question:
{incident}

Evidence window: last {days} days

Tasks:
1. Check GitHub platform status.
2. Search repository issues and recent commits for signals related to the incident question.
3. If there is enough evidence, propose a GitHub issue or Slack notice.
4. Use write tools only after the human approval interrupt is resolved.
""".strip()
