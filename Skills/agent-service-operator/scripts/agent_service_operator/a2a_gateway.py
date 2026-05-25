from __future__ import annotations

import json
import re
import uuid
from typing import Any

from .config import A2AConfig

JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


async def send_text(
    config: A2AConfig,
    agent: str,
    text: str,
    *,
    include_raw: bool = False,
) -> dict[str, Any]:
    import httpx
    from a2a.client import ClientConfig, create_client
    from a2a.helpers.proto_helpers import get_message_text
    from a2a.types.a2a_pb2 import (
        Message,
        Part,
        Role,
        SendMessageConfiguration,
        SendMessageRequest,
    )
    from google.protobuf.json_format import MessageToDict

    endpoint = config.agent_url(agent)
    async with httpx.AsyncClient(timeout=config.timeout_seconds, trust_env=False) as http:
        health = await http.get(config.health_url)
        health.raise_for_status()
        client_config = ClientConfig(
            streaming=True,
            httpx_client=http,
            accepted_output_modes=["text/plain", "application/json"],
        )
        client = await create_client(endpoint, client_config=client_config)
        request = SendMessageRequest(
            message=Message(
                role=Role.ROLE_USER,
                message_id=str(uuid.uuid4()),
                parts=[Part(text=text, media_type="text/plain")],
            ),
            configuration=SendMessageConfiguration(
                accepted_output_modes=["text/plain", "application/json"],
                history_length=20,
                return_immediately=False,
            ),
        )

        raw_events: list[dict[str, Any]] = []
        chunks: list[str] = []
        task_id: str | None = None

        async for event in client.send_message(request):
            if include_raw:
                raw_events.append(MessageToDict(event, preserving_proto_field_name=False))
            chunk = _event_text(event, get_message_text)
            if chunk:
                chunks.append(chunk)
            task_id = _event_task_id(event) or task_id

    final_text = "\n".join(chunks).strip()
    payload: dict[str, Any] = {
        "ok": True,
        "agent": agent,
        "endpoint": endpoint,
        "task_id": task_id,
        "text": final_text,
        "data": _try_parse_json(final_text),
    }
    if include_raw:
        payload["raw_events"] = raw_events
    return payload


def _event_text(event: Any, get_message_text: Any) -> str:
    if event.HasField("message"):
        return get_message_text(event.message)
    if event.HasField("task"):
        return _task_text(event.task, get_message_text)
    if event.HasField("status_update"):
        status = event.status_update.status
        if status.HasField("message"):
            return get_message_text(status.message)
    if event.HasField("artifact_update"):
        return "\n".join(part.text for part in event.artifact_update.artifact.parts if part.text).strip()
    return ""


def _task_text(task: Any, get_message_text: Any) -> str:
    chunks: list[str] = []
    if task.HasField("status") and task.status.HasField("message"):
        chunks.append(get_message_text(task.status.message))
    for artifact in task.artifacts:
        for part in artifact.parts:
            if part.text:
                chunks.append(part.text)
    return "\n".join(chunk for chunk in chunks if chunk).strip()


def _event_task_id(event: Any) -> str | None:
    if event.HasField("task"):
        return event.task.id
    if event.HasField("status_update"):
        return event.status_update.task_id
    if event.HasField("artifact_update"):
        return event.artifact_update.task_id
    return None


def _try_parse_json(text: str) -> dict[str, Any] | list[Any] | None:
    candidate = text.strip()
    if not candidate:
        return None
    block = JSON_BLOCK_RE.search(candidate)
    if block:
        candidate = block.group(1).strip()
    for fragment in _json_candidates(candidate):
        try:
            parsed = json.loads(fragment)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, (dict, list)):
            return parsed
    return None


def _json_candidates(text: str) -> list[str]:
    candidates = [text]
    object_start = text.find("{")
    object_end = text.rfind("}")
    if object_start >= 0 and object_end > object_start:
        candidates.append(text[object_start : object_end + 1])
    array_start = text.find("[")
    array_end = text.rfind("]")
    if array_start >= 0 and array_end > array_start:
        candidates.append(text[array_start : array_end + 1])
    return candidates
