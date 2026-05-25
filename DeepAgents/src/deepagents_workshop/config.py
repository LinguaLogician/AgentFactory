from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class RuntimeSettings:
    agent_model: str
    timeout_seconds: float
    user_agent: str
    github_token: str | None
    github_repository: str | None
    slack_webhook_url: str | None


def load_settings() -> RuntimeSettings:
    return RuntimeSettings(
        agent_model=os.getenv("AGENT_MODEL", "openai:gpt-5.4"),
        timeout_seconds=float(os.getenv("HTTP_TIMEOUT_SECONDS", "20")),
        user_agent=os.getenv("HTTP_USER_AGENT", "deepagents-scenarios/0.1"),
        github_token=_empty_to_none(os.getenv("GITHUB_TOKEN")),
        github_repository=_empty_to_none(os.getenv("GITHUB_REPOSITORY")),
        slack_webhook_url=_empty_to_none(os.getenv("SLACK_WEBHOOK_URL")),
    )


def require_configured_model_key(settings: RuntimeSettings) -> None:
    required_by_prefix = {
        "openai:": "OPENAI_API_KEY",
        "anthropic:": "ANTHROPIC_API_KEY",
    }
    for prefix, env_name in required_by_prefix.items():
        if settings.agent_model.startswith(prefix) and not os.getenv(env_name):
            raise RuntimeError(
                f"{env_name} is required for AGENT_MODEL={settings.agent_model}. "
                f"Set it in {PROJECT_ROOT / '.env'}."
            )


def _empty_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
