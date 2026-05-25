from __future__ import annotations

from typing import Any, Iterable

from rich.panel import Panel

from deepagents_workshop.runtime.output import console


def stream_agent(agent: Any, payload: dict[str, Any]) -> Any:
    last_chunk: Any = None
    for chunk in agent.stream(payload, stream_mode="updates", subgraphs=True, version="v2"):
        last_chunk = chunk
        console.print(_format_chunk(chunk))
    return last_chunk


def _format_chunk(chunk: Any) -> Panel:
    namespace = "root"
    summary = _summarize(chunk)

    if isinstance(chunk, tuple) and len(chunk) == 2:
        namespace = "/".join(str(part) for part in _as_iterable(chunk[0])) or "root"
        summary = _summarize(chunk[1])
    elif isinstance(chunk, dict):
        raw_ns = chunk.get("namespace") or chunk.get("ns")
        if raw_ns:
            namespace = "/".join(str(part) for part in _as_iterable(raw_ns))

    return Panel(summary, title=f"Stream: {namespace}", border_style="blue")


def _summarize(value: Any) -> str:
    if isinstance(value, dict):
        keys = ", ".join(str(key) for key in value.keys())
        return keys or "{}"
    return str(value)[:1200]


def _as_iterable(value: Any) -> Iterable[Any]:
    if isinstance(value, (list, tuple)):
        return value
    return [value]
