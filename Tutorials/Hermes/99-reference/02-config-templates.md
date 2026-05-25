# 99.02 配置模板

[上一节](01-command-cheatsheet.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：官方资料链接](03-source-links.md)

本页提供可复制的配置模板。实际字段可能随 Hermes 版本变化，使用前请运行 `hermes config check`。

## 个人开发配置

`~/.hermes-dev/config.yaml`：

```yaml
model:
  provider: openrouter
  default: openrouter/anthropic/claude-sonnet-4.6
  context_length: 200000

terminal:
  backend: local
  timeout_seconds: 180
  shell_init_files:
    - ~/.bashrc
    - ~/.zshrc

tools:
  enabled_toolsets:
    - file
    - terminal
    - web
    - memory

security:
  require_approval_for_dangerous_commands: true
  command_allowlist:
    - git status
    - git diff
    - pytest
    - npm test
    - pnpm test
    - pnpm lint
```

`.env`：

```bash
OPENROUTER_API_KEY=sk-or-v1-xxxx
OPENAI_API_KEY=sk-xxxx
```

## 生产 Gateway 配置

```yaml
model:
  provider: openrouter
  default: openrouter/anthropic/claude-sonnet-4.6
  context_length: 200000

fallback_providers:
  - provider: openrouter
    model: openrouter/google/gemini-3-flash-preview

terminal:
  backend: docker
  docker:
    image: hermes-agent-sandbox:latest
    workdir: /workspace
    mount_current_dir: false
    network: bridge
  timeout_seconds: 180

gateway:
  message_handling:
    default_mode: queue
  default_toolsets:
    - web
    - memory
  admin_toolsets:
    - web
    - file
    - terminal
    - mcp
  platforms:
    telegram:
      enabled: true
      token_env: TELEGRAM_BOT_TOKEN
      allowed_users:
        - "123456789"
      admins:
        - "123456789"

security:
  require_approval_for_dangerous_commands: true
```

`.env`：

```bash
OPENROUTER_API_KEY=sk-or-v1-xxxx
TELEGRAM_BOT_TOKEN=123456:abc
```

## Slack Gateway 配置

```yaml
gateway:
  platforms:
    slack:
      enabled: true
      bot_token_env: SLACK_BOT_TOKEN
      app_token_env: SLACK_APP_TOKEN
      allowed_channels:
        - "C0123456789"
      allowed_users:
        - "U0123456789"
      admins:
        - "U0123456789"
```

`.env`：

```bash
SLACK_BOT_TOKEN=xoxb-xxxx
SLACK_APP_TOKEN=xapp-xxxx
```

## Discord Gateway 配置

```yaml
gateway:
  platforms:
    discord:
      enabled: true
      token_env: DISCORD_BOT_TOKEN
      allowed_users:
        - "111111111111111111"
      allowed_channels:
        - "222222222222222222"
      admins:
        - "111111111111111111"
```

`.env`：

```bash
DISCORD_BOT_TOKEN=xxxx
```

## MCP GitHub 配置

```yaml
mcp_servers:
  github:
    command: npx
    args:
      - -y
      - "@modelcontextprotocol/server-github"
    env:
      GITHUB_PERSONAL_ACCESS_TOKEN: ${GITHUB_TOKEN}
    tools:
      include:
        - list_repositories
        - get_file_contents
        - list_pull_requests
        - get_pull_request
```

`.env`：

```bash
GITHUB_TOKEN=ghp_xxxx
```

## MCP HTTP 配置

```yaml
mcp_servers:
  internal_docs:
    url: https://mcp.internal.example.com/mcp
    headers:
      Authorization: Bearer ${INTERNAL_MCP_TOKEN}
    tools:
      include:
        - search_docs
        - read_doc
```

`.env`：

```bash
INTERNAL_MCP_TOKEN=xxxx
```

## 只读数据库 MCP 配置

```yaml
mcp_servers:
  readonly_postgres:
    command: uvx
    args:
      - mcp-server-postgres
      - postgresql://readonly:${PG_PASSWORD}@db.example.com:5432/app
    tools:
      include:
        - query
```

`.env`：

```bash
PG_PASSWORD=xxxx
```

安全要求：

- 数据库账号必须只读。
- 查询工具应限制超时和返回行数。
- 不允许 DDL/DML。

## Docker 沙箱配置

`Dockerfile`：

```dockerfile
FROM python:3.12-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl ripgrep build-essential nodejs npm jq \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --shell /bin/bash sandbox
USER sandbox
WORKDIR /workspace
```

构建：

```bash
docker build -t hermes-agent-sandbox:latest .
```

Hermes 配置：

```yaml
terminal:
  backend: docker
  docker:
    image: hermes-agent-sandbox:latest
    workdir: /workspace
    network: bridge
  timeout_seconds: 180
```

## systemd 服务模板

```ini
[Unit]
Description=Hermes Gateway
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=hermes
Group=hermes
WorkingDirectory=/opt/hermes-workspace
Environment=HERMES_HOME=/home/hermes/.hermes-prod
Environment=PATH=/home/hermes/.local/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/home/hermes/.local/bin/hermes gateway
Restart=always
RestartSec=5
TimeoutStopSec=30

[Install]
WantedBy=multi-user.target
```

启用：

```bash
sudo systemctl daemon-reload
sudo systemctl enable hermes-gateway
sudo systemctl start hermes-gateway
```

## 项目 `.hermes.md` 模板

```markdown
# Hermes Project Rules

## Commands

- Install: `pnpm install`
- Test: `pnpm test`
- Lint: `pnpm lint`
- Typecheck: `pnpm typecheck`

## Code Style

- Follow existing patterns.
- Keep changes minimal.
- Prefer local helpers over new dependencies.

## Safety

- Do not run destructive Git commands.
- Do not edit generated files.
- Ask before running migrations or deployment commands.

## Final Answer

Report:
- Files changed
- Tests run
- Remaining risks
```

## Skill 模板

```markdown
# Skill Name

Use this skill when the user asks to ...

## Workflow

1. ...
2. ...
3. ...

## Output Format

- ...

## Safety

- Do not ...
- Ask before ...

## References

- Read `references/example.md` only when ...
```

