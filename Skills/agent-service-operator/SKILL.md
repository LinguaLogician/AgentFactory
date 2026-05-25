---
name: agent-service-operator
description: Operate local agent services through real MCP and A2A calls. Use when Codex needs to inspect service health, list MCP tools, call an MCP tool, send a request to an A2A agent, or validate end-to-end agent service behavior from this repository.
---

# Agent Service Operator

## Overview

Use this skill to exercise local agent services as running systems. Prefer the bundled scripts over ad hoc HTTP snippets so calls use the same configuration, timeout handling, and output shape each time.

## Quick Start

Install or refresh dependencies from this skill folder:

```powershell
conda env create -f environment.yml
conda run -n agentfactory-skills python -m pip install -r requirements.txt
```

If an existing conda environment already has the required packages, set `AGENT_SKILL_CONDA_ENV` before running `scripts/run_with_conda.ps1`.

For local overrides, copy `config/runtime.env.sample` to `config/runtime.env`; the scripts load that file automatically when `python-dotenv` is installed.

Inspect local service readiness:

```powershell
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py health
```

List MCP tools exposed by the configured streamable HTTP endpoint:

```powershell
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py mcp list
```

Call a real MCP tool:

```powershell
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py mcp call calculate --arg "expression=sqrt(144)+pow(2,3)"
```

Send a real A2A request to the orchestrator:

```powershell
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py a2a send "Plan a two-region rollout for an enterprise support automation add-on. Include pricing, logistics, compliance, and risks."
```

## Workflow

1. Read `config/service-endpoints.json` before changing endpoints. Override values with environment variables only for local machine differences.
2. Check readiness with `scripts/service_cli.py health`.
3. For MCP work, list tools first, then call the actual tool name shown by the service.
4. For A2A work, use `a2a send` with the target agent name. Start with `orchestrator` unless the user explicitly asks for a specialist agent.
5. Save important command output in the user response; do not claim success if the target service was not reachable.

## Scripts

- `scripts/service_cli.py`: command entry point.
- `scripts/agent_service_operator/config.py`: endpoint and environment override loading.
- `scripts/agent_service_operator/mcp_gateway.py`: MCP streamable HTTP client.
- `scripts/agent_service_operator/a2a_gateway.py`: A2A client built on the A2A SDK.
- `scripts/agent_service_operator/health.py`: combined service readiness checks.
- `scripts/run_with_conda.ps1`: PowerShell helper for running commands in the configured conda environment.

## Configuration

`config/service-endpoints.json` contains the default local ports:

- MCP streamable HTTP endpoint: `http://127.0.0.1:8000/mcp`
- A2A base endpoint: `http://127.0.0.1:8010`

Supported environment overrides:

- `MCP_SERVICE_URL`
- `MCP_CLIENT_NAME`
- `MCP_TIMEOUT_SECONDS`
- `A2A_BASE_URL`
- `A2A_TIMEOUT_SECONDS`
- `AGENT_SKILL_CONDA_ENV`

## References

- Read `references/scenarios.md` for realistic command sequences.
- Read `references/service-contracts.md` when adjusting payloads, endpoints, or expected output.
