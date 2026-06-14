from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from harness.tools.base import ToolDefinition


@dataclass(frozen=True)
class ToolPolicy:
    allowed_risk_levels: set[str]

    @classmethod
    def from_iterable(cls, levels: Iterable[str]) -> "ToolPolicy":
        return cls(allowed_risk_levels=set(levels))

    def authorize(self, tool: ToolDefinition) -> tuple[bool, str | None]:
        if tool.risk_level not in self.allowed_risk_levels:
            return (
                False,
                f"Tool '{tool.name}' has risk '{tool.risk_level}', which is not allowed in this scenario.",
            )
        return True, None
