# MCPDemo: LLM Agent + MCP Tool Calling

This is a complete minimal project that separates the three MCP roles:

- `host/`: the LLM Agent Host. It talks to the LLM and decides when tools are needed.
- `client/`: the MCP Client. It reads `.mcp.json`, discovers tools, and calls remote MCP servers.
- `server/`: the remote MCP Server. It exposes real tools over Streamable HTTP.

The demo tools are intentionally small but real:

- `get_current_time`: current time by IANA timezone.
- `calculate`: safe math evaluator.
- `get_weather`: live weather from `wttr.in`.
- `fetch_url_text`: real HTTP fetch and readable text extraction.

## Architecture

```mermaid
sequenceDiagram
    participant User
    participant Host as host/ LLM Agent Host
    participant LLM as OpenAI-compatible LLM
    participant Client as client/ MCP Client
    participant Config as .mcp.json
    participant Server as server/ Remote MCP Server

    User->>Host: Ask a question
    Host->>Config: Load MCP server endpoints
    Host->>Client: List available MCP tools
    Client->>Server: tools/list over streamable-http
    Server-->>Client: Tool schemas
    Host->>LLM: Question + tool schemas
    LLM-->>Host: tool_calls when needed
    Host->>Client: call_tool(name, args)
    Client->>Server: tools/call over streamable-http
    Server-->>Client: Tool result
    Host->>LLM: Tool result
    LLM-->>Host: Final answer
    Host-->>User: Answer
```

## Why `.mcp.json` matters

The Host and Client do not hardcode server URLs. They load remote MCP server definitions from `.mcp.json`:

```json
{
  "mcpServers": {
    "demo-tools": {
      "transport": "streamable-http",
      "url": "http://127.0.0.1:8000/mcp",
      "headers": {
        "X-Client-Name": "MCPDemoHost"
      },
      "trust_env": false,
      "timeout": 30
    }
  }
}
```

For a real remote deployment, run `server/` on another machine and change only the URL:

```json
"url": "http://10.0.1.23:8000/mcp"
```

Set `trust_env` to `true` only when the Host machine must use HTTP proxy environment variables for this MCP server connection. See `.mcp.remote.example.json` for a remote template.

## Setup with conda `chatbi`

From this project root:

```powershell
conda activate chatbi
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set your OpenAI-compatible LLM endpoint:

```env
OPENAI_API_KEY=replace-with-your-key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4.1-mini
```

For local OpenAI-compatible services, set `OPENAI_BASE_URL` to that service and use its required key value.

## Run the remote MCP Server

For local testing:

```powershell
conda activate chatbi
python -m server.app
```

The server listens on `http://127.0.0.1:8000/mcp` when tested locally.

On another server:

```bash
python -m pip install -r requirements.txt
export MCP_SERVER_HOST=0.0.0.0
export MCP_SERVER_PORT=8000
export MCP_SERVER_PATH=/mcp
python -m server.app
```

Or with Docker:

```bash
docker build -t mcp-demo-server -f server/Dockerfile .
docker run --rm -p 8000:8000 mcp-demo-server
```

Then update `.mcp.json` on the Host/Client machine to the remote server URL.

## Test the MCP Client directly

Open a second terminal while the server is running:

```powershell
conda activate chatbi
python -m client.cli list-tools
```

Call a tool without the LLM. `--arg key=value` avoids PowerShell JSON quoting issues:

```powershell
python -m client.cli call demo_tools__calculate --arg 'expression=sqrt(144)+pow(2,3)'
python -m client.cli call demo_tools__get_current_time --arg timezone=Asia/Shanghai
```

## Run the LLM Agent Host

```powershell
conda activate chatbi
python -m host.cli --verbose "What time is it in Shanghai? Also calculate sqrt(144)+pow(2,3)."
```

The expected flow is:

1. Host reads `.mcp.json`.
2. Client discovers remote MCP tools.
3. Host sends the user question and tool schemas to the LLM.
4. The LLM chooses tools when needed.
5. Host returns the final natural-language answer.

Interactive mode:

```powershell
python -m host.cli --verbose
```

## Project files

```text
.
|-- .env.example
|-- .mcp.json
|-- .mcp.remote.example.json
|-- requirements.txt
|-- server/
|   |-- app.py
|   `-- Dockerfile
|-- client/
|   |-- config.py
|   |-- mcp_client.py
|   `-- cli.py
`-- host/
    |-- agent_host.py
    `-- cli.py
```
