from __future__ import annotations

from langchain_core.tools import tool

from deepagents_workshop.config import load_settings
from deepagents_workshop.tools.http_client import request_json
from deepagents_workshop.tools.serialization import compact_json


@tool
def send_slack_notice(title: str, markdown_body: str) -> str:
    """Send a real Slack Incoming Webhook notification after human approval."""
    settings = load_settings()
    if not settings.slack_webhook_url:
        raise RuntimeError("SLACK_WEBHOOK_URL is required to send a Slack notice.")
    request_json(
        "POST",
        settings.slack_webhook_url,
        json_body={"text": f"*{title}*\n{markdown_body}"},
    )
    return compact_json({"sent": True, "channel": "configured Slack webhook"})
