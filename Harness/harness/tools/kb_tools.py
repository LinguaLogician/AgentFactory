from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

from harness.tools.base import ToolDefinition, ToolResult


class KnowledgeBase:
    def __init__(self, root: Path) -> None:
        self.root = root

    def _safe_path(self, relative_path: str) -> Path:
        candidate = (self.root / relative_path).resolve()
        root = self.root.resolve()
        try:
            candidate.relative_to(root)
        except ValueError as exc:
            raise ValueError("Document path must stay inside knowledge_base.") from exc
        return candidate

    def documents(self) -> List[Path]:
        if not self.root.exists():
            return []
        return sorted(path for path in self.root.rglob("*.md") if path.is_file())

    def read(self, relative_path: str) -> str:
        path = self._safe_path(relative_path)
        return path.read_text(encoding="utf-8")

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        query_tokens = set(re.findall(r"[\w.-]+", query.lower()))
        scored: List[Dict[str, Any]] = []
        for path in self.documents():
            text = path.read_text(encoding="utf-8")
            haystack = text.lower()
            tokens = set(re.findall(r"[\w.-]+", haystack))
            overlap = len(query_tokens & tokens)
            phrase_bonus = 4 if query.lower() in haystack else 0
            score = overlap + phrase_bonus
            if score <= 0:
                continue
            first_line = text.strip().splitlines()[0] if text.strip() else path.name
            scored.append(
                {
                    "path": str(path.relative_to(self.root)).replace("\\", "/"),
                    "title": first_line.lstrip("#").strip(),
                    "score": score,
                    "snippet": _snippet(text, query_tokens),
                }
            )
        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:top_k]


def _snippet(text: str, query_tokens: set[str], width: int = 260) -> str:
    lower = text.lower()
    positions = [lower.find(token) for token in query_tokens if token and lower.find(token) >= 0]
    start = min(positions) if positions else 0
    start = max(0, start - 60)
    snippet = text[start : start + width].replace("\n", " ")
    return re.sub(r"\s+", " ", snippet).strip()


def register_knowledge_tools(registry, knowledge_base: KnowledgeBase) -> None:
    def search_runbooks(args: Dict[str, Any]) -> ToolResult:
        query = str(args.get("query", "")).strip()
        if not query:
            raise ValueError("Missing required argument: query")
        top_k = int(args.get("top_k", 5))
        return ToolResult(ok=True, data={"matches": knowledge_base.search(query, top_k)})

    def read_runbook(args: Dict[str, Any]) -> ToolResult:
        path = str(args.get("path", "")).strip()
        if not path:
            raise ValueError("Missing required argument: path")
        return ToolResult(ok=True, data={"path": path, "content": knowledge_base.read(path)})

    registry.register(
        ToolDefinition(
            name="search_runbooks",
            description="Search local markdown runbooks and service documents with lexical scoring.",
            input_schema={
                "type": "object",
                "required": ["query"],
                "properties": {
                    "query": {"type": "string"},
                    "top_k": {"type": "integer"},
                },
            },
            handler=search_runbooks,
            risk_level="read",
            tags=["knowledge-base"],
        )
    )
    registry.register(
        ToolDefinition(
            name="read_runbook",
            description="Read a specific markdown document from the local knowledge base.",
            input_schema={
                "type": "object",
                "required": ["path"],
                "properties": {"path": {"type": "string"}},
            },
            handler=read_runbook,
            risk_level="read",
            tags=["knowledge-base"],
        )
    )
