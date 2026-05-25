from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class MCPConfig:
    url: str
    headers: dict[str, str]
    trust_env: bool
    timeout_seconds: float


@dataclass(frozen=True)
class A2AConfig:
    base_url: str
    timeout_seconds: float
    agents: dict[str, str]

    def agent_url(self, name: str) -> str:
        path = self.agents.get(name)
        if not path:
            known = ", ".join(sorted(self.agents))
            raise KeyError(f"Unknown A2A agent {name!r}. Known agents: {known}")
        return f"{self.base_url.rstrip('/')}/{path.strip('/')}"

    @property
    def health_url(self) -> str:
        return f"{self.base_url.rstrip('/')}/health"


@dataclass(frozen=True)
class ServiceConfig:
    mcp: MCPConfig
    a2a: A2AConfig


def default_config_path() -> Path:
    return Path(__file__).resolve().parents[2] / "config" / "service-endpoints.json"


def load_service_config(config_path: str | None = None) -> ServiceConfig:
    path = Path(config_path) if config_path else default_config_path()
    _load_runtime_env(path)
    raw = json.loads(path.read_text(encoding="utf-8"))

    mcp_raw = dict(raw.get("mcp") or {})
    a2a_raw = dict(raw.get("a2a") or {})

    mcp_url = os.getenv("MCP_SERVICE_URL") or _required_str(mcp_raw, "url", "mcp.url")
    client_name = os.getenv("MCP_CLIENT_NAME")
    headers = {str(k): str(v) for k, v in (mcp_raw.get("headers") or {}).items()}
    if client_name:
        headers["X-Client-Name"] = client_name

    a2a_base = os.getenv("A2A_BASE_URL") or _required_str(a2a_raw, "base_url", "a2a.base_url")
    agents = a2a_raw.get("agents")
    if not isinstance(agents, dict) or not agents:
        raise ValueError("a2a.agents must be a non-empty object.")

    return ServiceConfig(
        mcp=MCPConfig(
            url=mcp_url,
            headers=headers,
            trust_env=bool(mcp_raw.get("trust_env", False)),
            timeout_seconds=_float_env("MCP_TIMEOUT_SECONDS", mcp_raw.get("timeout_seconds", 30)),
        ),
        a2a=A2AConfig(
            base_url=a2a_base,
            timeout_seconds=_float_env("A2A_TIMEOUT_SECONDS", a2a_raw.get("timeout_seconds", 120)),
            agents={str(k): str(v) for k, v in agents.items()},
        ),
    )


def _required_str(raw: dict[str, Any], key: str, label: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string.")
    return value


def _float_env(name: str, fallback: Any) -> float:
    raw = os.getenv(name, fallback)
    try:
        return float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be numeric.") from exc


def _load_runtime_env(config_path: Path) -> None:
    env_path = config_path.parent / "runtime.env"
    if not env_path.exists():
        return
    try:
        from dotenv import load_dotenv
    except Exception:
        return
    load_dotenv(env_path, override=False)
