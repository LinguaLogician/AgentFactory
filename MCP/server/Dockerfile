FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server ./server

ENV MCP_SERVER_HOST=0.0.0.0
ENV MCP_SERVER_PORT=8000
ENV MCP_SERVER_PATH=/mcp

EXPOSE 8000

CMD ["python", "-m", "server.app"]
