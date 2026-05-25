# Remote Server Deployment Notes

The `server/` package is designed to live on a different machine from the Host.

## Server machine

Install dependencies and run the MCP server:

```bash
python -m pip install -r requirements.txt
export MCP_SERVER_HOST=0.0.0.0
export MCP_SERVER_PORT=8000
export MCP_SERVER_PATH=/mcp
python -m server.app
```

Make sure the firewall or security group allows inbound traffic to port `8000`.

## Host/Client machine

Update `.mcp.json`:

```json
{
  "mcpServers": {
    "demo-tools": {
      "transport": "streamable-http",
      "url": "http://SERVER_IP_OR_DOMAIN:8000/mcp",
      "headers": {
        "X-Client-Name": "MCPDemoHost"
      },
      "trust_env": false,
      "timeout": 30
    }
  }
}
```

No Host or Client Python code changes are required. That is the main point of `.mcp.json` in this project. Set `trust_env` to `true` only if the Host must use proxy environment variables to reach the MCP server.
