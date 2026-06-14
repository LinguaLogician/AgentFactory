from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    user_prompt: str
    allowed_risk_levels: List[str]
    required_tools: List[str]
    expected_signals: List[str]
    metadata: Dict[str, str] = field(default_factory=dict)
