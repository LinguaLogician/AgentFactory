from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MISSING_KEY_VALUE = "replace-with-your-api-key"


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class Settings:
    project_root: Path
    api_key: str
    base_url: str
    chat_model: str
    embedding_model: str
    temperature: float
    max_tokens: int
    request_timeout: float
    source_dir: Path
    storage_path: Path
    output_dir: Path
    chunk_chars: int
    chunk_overlap: int
    retrieval_top_k: int
    embedding_batch_size: int

    def require_credentials(self) -> None:
        if not self.api_key or self.api_key == MISSING_KEY_VALUE:
            raise ConfigError("LLMWIKI_API_KEY is not set. Edit .env with a real provider key.")


def load_settings(env_file: Path | None = None, require_api_key: bool = True) -> Settings:
    root = PROJECT_ROOT
    env_path = env_file or root / ".env"
    if env_path.exists():
        load_dotenv(env_path)

    settings = Settings(
        project_root=root,
        api_key=_get_str("LLMWIKI_API_KEY", ""),
        base_url=_get_str("LLMWIKI_BASE_URL", "https://api.openai.com/v1"),
        chat_model=_get_str("LLMWIKI_CHAT_MODEL", "gpt-4o-mini"),
        embedding_model=_get_str("LLMWIKI_EMBEDDING_MODEL", "text-embedding-3-small"),
        temperature=_get_float("LLMWIKI_TEMPERATURE", 0.2),
        max_tokens=_get_int("LLMWIKI_MAX_TOKENS", 1800),
        request_timeout=_get_float("LLMWIKI_REQUEST_TIMEOUT", 60.0),
        source_dir=_resolve_path(root, _get_str("LLMWIKI_SOURCE_DIR", "content/source")),
        storage_path=_resolve_path(root, _get_str("LLMWIKI_STORAGE_PATH", "storage/index.sqlite3")),
        output_dir=_resolve_path(root, _get_str("LLMWIKI_OUTPUT_DIR", "knowledge")),
        chunk_chars=_get_int("LLMWIKI_CHUNK_CHARS", 1400),
        chunk_overlap=_get_int("LLMWIKI_CHUNK_OVERLAP", 180),
        retrieval_top_k=_get_int("LLMWIKI_RETRIEVAL_TOP_K", 6),
        embedding_batch_size=_get_int("LLMWIKI_EMBEDDING_BATCH_SIZE", 32),
    )

    if settings.chunk_overlap >= settings.chunk_chars:
        raise ConfigError("LLMWIKI_CHUNK_OVERLAP must be smaller than LLMWIKI_CHUNK_CHARS.")
    if require_api_key:
        settings.require_credentials()
    return settings


def _resolve_path(root: Path, value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return root / path


def _get_str(name: str, default: str) -> str:
    return os.getenv(name, default).strip()


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer.") from exc


def _get_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a number.") from exc
