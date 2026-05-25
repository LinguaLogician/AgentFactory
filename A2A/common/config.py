from __future__ import annotations

import os

from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _resolve_project_root() -> Path:
    source_root = Path(__file__).resolve().parents[1]
    if (source_root / "requirements.txt").exists():
        return source_root
    return Path.cwd()


PROJECT_ROOT = _resolve_project_root()


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    public_base_url: str
    log_level: str
    openai_api_key: str | None
    openai_base_url: str | None
    openai_model: str
    llm_timeout_seconds: float
    a2a_timeout_seconds: float

    def agent_url(self, agent_name: str) -> str:
        return f"{self.public_base_url.rstrip('/')}/agents/{agent_name}"


def load_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")

    host = os.getenv("A2A_HOST", "127.0.0.1")
    port = int(os.getenv("A2A_PORT", "8010"))
    public_base_url = os.getenv("A2A_PUBLIC_BASE_URL") or f"http://127.0.0.1:{port}"

    return Settings(
        host=host,
        port=port,
        public_base_url=public_base_url.rstrip("/"),
        log_level=os.getenv("A2A_LOG_LEVEL", "info"),
        openai_api_key=os.getenv("OPENAI_API_KEY") or None,
        openai_base_url=os.getenv("OPENAI_BASE_URL") or None,
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        llm_timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "60")),
        a2a_timeout_seconds=float(os.getenv("A2A_TIMEOUT_SECONDS", "120")),
    )
