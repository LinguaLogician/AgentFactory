from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / ".mcp.json"
_ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-(.*?))?\}")


@dataclass(frozen=True)
class MCPServerConfig:
    name: str
    transport: str
    url: str
    headers: dict[str, str]
    trust_env: bool
    timeout: float


def _expand_env(value: Any) -> Any:
    if isinstance(value, str):
        def replace(match: re.Match[str]) -> str:
            env_name, default = match.group(1), match.group(2)
            return os.getenv(env_name, default or "")

        return _ENV_PATTERN.sub(replace, value)
    if isinstance(value, list):
        return [_expand_env(item) for item in value]
    if isinstance(value, dict):
        return {key: _expand_env(item) for key, item in value.items()}
    return value


def load_mcp_servers(config_path: str | Path | None = None) -> list[MCPServerConfig]:
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    if not path.exists():
        raise FileNotFoundError(f"MCP config file not found: {path}")

    raw_config = json.loads(path.read_text(encoding="utf-8"))
    raw_config = _expand_env(raw_config)
    raw_servers = raw_config.get("mcpServers")
    if not isinstance(raw_servers, dict) or not raw_servers:
        raise ValueError(".mcp.json must contain a non-empty 'mcpServers' object.")

    servers: list[MCPServerConfig] = []
    for name, raw_server in raw_servers.items():
        if not isinstance(raw_server, dict):
            raise ValueError(f"Server config for {name!r} must be an object.")

        transport = raw_server.get("transport", "streamable-http")
        if transport != "streamable-http":
            raise ValueError(
                f"Server {name!r} uses unsupported transport {transport!r}; "
                "this demo expects streamable-http for remote servers."
            )

        url = raw_server.get("url")
        if not isinstance(url, str) or not url:
            raise ValueError(f"Server {name!r} must define a non-empty url.")

        headers = raw_server.get("headers") or {}
        if not isinstance(headers, dict):
            raise ValueError(f"Server {name!r} headers must be an object.")

        timeout = float(raw_server.get("timeout", 30))
        servers.append(
            MCPServerConfig(
                name=name,
                transport=transport,
                url=url,
                headers={str(key): str(value) for key, value in headers.items()},
                trust_env=bool(raw_server.get("trust_env", False)),
                timeout=timeout,
            )
        )

    return servers
