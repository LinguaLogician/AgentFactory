from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict


def _parse_env_file(path: Path) -> Dict[str, str]:
    values: Dict[str, str] = {}
    if not path.exists():
        return values

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        values[key] = value
    return values


def _path_from_env(root: Path, value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return root / path


@dataclass(frozen=True)
class Settings:
    project_root: Path
    llm_model: str
    llm_api_url: str
    llm_api_base_url: str
    llm_api_key: str
    database_path: Path
    output_dir: Path
    knowledge_base_dir: Path
    seed_sql_path: Path

    @classmethod
    def from_env(cls, project_root: Path | None = None) -> "Settings":
        root = project_root or Path(__file__).resolve().parents[2]
        env_values = _parse_env_file(root / ".env")

        merged = dict(os.environ)
        merged.update(env_values)

        database_path = _path_from_env(
            root, merged.get("HARNESS_DATABASE_PATH", "outputs/ops-demo.db")
        )
        output_dir = _path_from_env(root, merged.get("HARNESS_OUTPUT_DIR", "outputs"))

        return cls(
            project_root=root,
            llm_model=merged.get("LLM_MODEL", "qwen3-max"),
            llm_api_url=merged.get("LLM_API_URL", ""),
            llm_api_base_url=merged.get("LLM_API_BASE_URL", ""),
            llm_api_key=merged.get("LLM_API_KEY", ""),
            database_path=database_path,
            output_dir=output_dir,
            knowledge_base_dir=root / "data" / "knowledge_base",
            seed_sql_path=root / "data" / "seed" / "ops_demo.sql",
        )

    def ensure_directories(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / "traces").mkdir(parents=True, exist_ok=True)
        (self.output_dir / "reports").mkdir(parents=True, exist_ok=True)
