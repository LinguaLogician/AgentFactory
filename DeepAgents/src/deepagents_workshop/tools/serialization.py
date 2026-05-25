from __future__ import annotations

import json
from typing import Any


def compact_json(data: Any, *, max_chars: int = 6000) -> str:
    text = json.dumps(data, ensure_ascii=False, indent=2, default=str)
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 120] + "\n...<truncated for agent context>..."


def limit_items(items: list[Any], max_items: int) -> list[Any]:
    return items[: max(1, min(max_items, 50))]
