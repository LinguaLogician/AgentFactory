# Service Contracts

## MCP

The MCP endpoint uses streamable HTTP. The client performs a real MCP session initialization, then calls `list_tools` or `call_tool`.

Default endpoint:

```text
http://127.0.0.1:8000/mcp
```

Result shape for `mcp list`:

```json
{
  "ok": true,
  "endpoint": "http://127.0.0.1:8000/mcp",
  "tools": [
    {
      "name": "calculate",
      "description": "Safely evaluate a math expression.",
      "input_schema": {
        "type": "object"
      }
    }
  ]
}
```

Result shape for `mcp call`:

```json
{
  "ok": true,
  "endpoint": "http://127.0.0.1:8000/mcp",
  "tool": "calculate",
  "arguments": {
    "expression": "sqrt(144)+pow(2,3)"
  },
  "structured_content": null,
  "content": []
}
```

## A2A

The A2A endpoint exposes `/health` and mounted agent routes. The client checks health before sending a task to an agent.

Default base endpoint:

```text
http://127.0.0.1:8010
```

Result shape for `a2a send`:

```json
{
  "ok": true,
  "agent": "orchestrator",
  "endpoint": "http://127.0.0.1:8010/agents/orchestrator",
  "task_id": "task-id-from-service",
  "text": "final response text",
  "data": null
}
```

If `text` contains a JSON object or array, the client also attempts to expose it in `data`.
