from __future__ import annotations

import json
import re
from typing import Any, Dict


def parse_agent_json(raw: str) -> Dict[str, Any]:
    text = raw.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        text = fenced.group(1).strip()

    decoder = json.JSONDecoder()
    start = text.find("{")
    if start < 0:
        raise ValueError("No JSON object found.")
    parsed, end = decoder.raw_decode(text[start:])
    remainder = text[start + end :].strip()
    if remainder:
        raise ValueError("Extra content after JSON object.")
    if not isinstance(parsed, dict):
        raise ValueError("Top-level JSON must be an object.")
    return parsed
