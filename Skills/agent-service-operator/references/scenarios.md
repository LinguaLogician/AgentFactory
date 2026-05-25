# Scenarios

## Start Local Services

Run the MCP service from the repository root in one terminal:

```powershell
Set-Location .\MCP
python -m server.app
```

Run the A2A service from the repository root in another terminal:

```powershell
Set-Location .\A2A
python -m server
```

Both services need their own project dependencies and any required LLM credentials. The scripts in this skill operate against the running endpoints.

## Verify Readiness

From `Skills\agent-service-operator`:

```powershell
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py health
```

Expected behavior:

- A2A returns `status` and the agent names exposed by `/health`.
- MCP returns the tool names discovered through the streamable HTTP session.
- Any unreachable service returns `ok: false` with the exact connection error.

## Use MCP Tools

List tools before calling:

```powershell
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py mcp list
```

Call a calculation tool:

```powershell
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py mcp call calculate --arg "expression=sqrt(144)+pow(2,3)"
```

Call a weather tool:

```powershell
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py mcp call get_weather --arg city=Shanghai --arg language=zh-cn
```

## Use A2A Agents

Send the user request to the orchestrator:

```powershell
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py a2a send "Plan a North America and Europe launch for an AI support automation add-on. Include pricing, logistics, compliance, and risks."
```

Send a focused request to a specialist:

```powershell
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py a2a send --agent pricing "Create an enterprise pricing recommendation for a support automation add-on with annual and monthly options."
```

Use `--raw` only when diagnosing stream events.
