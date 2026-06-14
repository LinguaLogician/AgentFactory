from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict


@dataclass(frozen=True)
class ToolResult:
    ok: bool
    data: Any = None
    error: str | None = None

    def as_observation(self) -> Dict[str, Any]:
        return {"ok": self.ok, "data": self.data, "error": self.error}

    def to_json(self) -> str:
        return json.dumps(self.as_observation(), ensure_ascii=False, indent=2)


ToolHandler = Callable[[Dict[str, Any]], ToolResult]


@dataclass
class ToolDefinition:
    name: str
    description: str
    input_schema: Dict[str, Any]
    handler: ToolHandler
    risk_level: str = "read"
    tags: list[str] = field(default_factory=list)

    def run(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        started = time.perf_counter()
        try:
            result = self.handler(arguments)
        except Exception as exc:  # The Harness records tool failures as data.
            result = ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}")
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        observation = result.as_observation()
        observation["elapsed_ms"] = elapsed_ms
        observation["risk_level"] = self.risk_level
        return observation
