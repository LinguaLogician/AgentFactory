from __future__ import annotations

import json
import re
import uuid

from dataclasses import dataclass
from typing import Any

from a2a.helpers.proto_helpers import get_message_text
from a2a.types.a2a_pb2 import (
    Message,
    Part,
    Role,
    StreamResponse,
    Task,
    TaskArtifactUpdateEvent,
    TaskStatusUpdateEvent,
)
from google.protobuf.json_format import MessageToDict


JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


@dataclass
class AgentCallResult:
    agent: str
    text: str
    data: dict[str, Any] | list[Any] | None
    task_id: str | None
    raw_events: list[dict[str, Any]]


def user_message(text: str, *, context_id: str | None = None) -> Message:
    return Message(
        role=Role.ROLE_USER,
        message_id=str(uuid.uuid4()),
        context_id=context_id or "",
        parts=[Part(text=text, media_type="text/plain")],
    )


def text_part(text: str, media_type: str = "text/plain") -> Part:
    return Part(text=text, media_type=media_type)


def message_text(message: Message | None) -> str:
    if not message:
        return ""
    return get_message_text(message)


def task_text(task: Task) -> str:
    chunks: list[str] = []
    if task.HasField("status") and task.status.HasField("message"):
        chunks.append(message_text(task.status.message))
    for artifact in task.artifacts:
        for part in artifact.parts:
            if part.text:
                chunks.append(part.text)
    return "\n".join(chunk for chunk in chunks if chunk).strip()


def event_text(event: StreamResponse) -> str:
    if event.HasField("message"):
        return message_text(event.message)
    if event.HasField("task"):
        return task_text(event.task)
    if event.HasField("status_update"):
        return status_update_text(event.status_update)
    if event.HasField("artifact_update"):
        return artifact_update_text(event.artifact_update)
    return ""


def status_update_text(event: TaskStatusUpdateEvent) -> str:
    if event.HasField("status") and event.status.HasField("message"):
        return message_text(event.status.message)
    return ""


def artifact_update_text(event: TaskArtifactUpdateEvent) -> str:
    return "\n".join(part.text for part in event.artifact.parts if part.text).strip()


def stream_response_to_dict(event: StreamResponse) -> dict[str, Any]:
    return MessageToDict(event, preserving_proto_field_name=False)


def try_parse_json(text: str) -> dict[str, Any] | list[Any] | None:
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
        if isinstance(parsed, dict | list):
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


def compact_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def pretty_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)
