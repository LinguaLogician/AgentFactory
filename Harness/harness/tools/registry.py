from __future__ import annotations

import json
from collections import OrderedDict
from typing import Dict, Iterable, List

from harness.config import Settings
from harness.tools.base import ToolDefinition
from harness.tools.kb_tools import KnowledgeBase, register_knowledge_tools
from harness.tools.sqlite_tools import OpsStore, register_operations_tools


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: Dict[str, ToolDefinition] = OrderedDict()

    def register(self, tool: ToolDefinition) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> ToolDefinition:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise KeyError(f"Unknown tool: {name}") from exc

    def names(self) -> List[str]:
        return list(self._tools)

    def definitions(self) -> Iterable[ToolDefinition]:
        return self._tools.values()

    def render_for_prompt(self) -> str:
        records = []
        for tool in self.definitions():
            records.append(
                {
                    "name": tool.name,
                    "description": tool.description,
                    "risk_level": tool.risk_level,
                    "input_schema": tool.input_schema,
                }
            )
        return json.dumps(records, ensure_ascii=False, indent=2)


def build_default_registry(settings: Settings) -> ToolRegistry:
    registry = ToolRegistry()
    store = OpsStore(settings.database_path, settings.seed_sql_path)
    knowledge_base = KnowledgeBase(settings.knowledge_base_dir)
    register_operations_tools(registry, store)
    register_knowledge_tools(registry, knowledge_base)
    return registry
