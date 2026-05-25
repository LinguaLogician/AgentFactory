# 06.02 项目：团队运维机器人

[上一节](01-personal-dev-assistant.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：研究自动化系统](03-research-automation.md)

本项目把 Hermes 部署成团队运维机器人，用于告警摘要、健康检查、日报、只读排查和协作问答。

## 项目目标

完成后你将拥有：

- 一个独立生产 `HERMES_HOME`。
- 一个 Gateway 服务。
- Telegram 或 Slack 接入。
- 只读优先的工具策略。
- Docker 终端沙箱。
- 一个 incident-response Skill。
- 一个健康检查 Cron。

## 架构

```mermaid
flowchart TD
    Team["授权团队成员"] --> Slack["Slack/Telegram"]
    Slack --> Gateway["Hermes Gateway"]
    Gateway --> Model["Model Provider"]
    Gateway --> MCP["Grafana/Loki/GitHub MCP"]
    Gateway --> Docker["Docker Terminal Sandbox"]
    Gateway --> Cron["Cron Jobs"]
    Cron --> Slack
```

## 创建生产目录

```bash
sudo useradd --create-home --shell /bin/bash hermes
sudo mkdir -p /opt/hermes-ops
sudo chown -R hermes:hermes /opt/hermes-ops
sudo -iu hermes

export HERMES_HOME="$HOME/.hermes-ops"
hermes model
```

## 配置文件

`~/.hermes-ops/config.yaml`：

```yaml
model:
  provider: openrouter
  default: openrouter/anthropic/claude-sonnet-4.6
  context_length: 200000

terminal:
  backend: docker
  docker:
    image: hermes-ops-sandbox:latest
    workdir: /workspace
    mount_current_dir: false
    network: bridge
  timeout_seconds: 120

gateway:
  message_handling:
    default_mode: queue
  default_toolsets:
    - web
    - memory
    - mcp
  admin_toolsets:
    - web
    - memory
    - mcp
    - terminal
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

security:
  require_approval_for_dangerous_commands: true
  command_allowlist:
    - curl -fsS
    - git status
    - kubectl get
    - journalctl
```

`.env`：

```bash
OPENROUTER_API_KEY=sk-or-v1-xxxx
SLACK_BOT_TOKEN=xoxb-xxxx
SLACK_APP_TOKEN=xapp-xxxx
GITHUB_TOKEN=ghp_xxxx
GRAFANA_TOKEN=xxxx
```

权限：

```bash
chmod 600 ~/.hermes-ops/.env
```

## Docker 沙箱

`Dockerfile`：

```dockerfile
FROM python:3.12-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl jq git ripgrep dnsutils iputils-ping \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --shell /bin/bash sandbox
USER sandbox
WORKDIR /workspace
```

构建：

```bash
docker build -t hermes-ops-sandbox:latest .
```

## Incident Response Skill

目录：

```bash
mkdir -p ~/.hermes-ops/skills/incident-response
```

`SKILL.md`：

```markdown
# Incident Response

Use this skill when the user asks to investigate alerts, production incidents,
service health, latency spikes, error rates, or deployment regressions.

## Workflow

1. Confirm the service, time window, and impact.
2. Gather read-only signals:
   - health endpoint
   - recent deployments
   - error logs
   - metrics
3. Separate facts, hypotheses, and unknowns.
4. Recommend next action.

## Safety

- Do not restart services.
- Do not deploy.
- Do not write to databases.
- Do not delete resources.
- Ask for confirmation before any mutating command.

## Output

Use Chinese and include:

- 当前状态
- 影响范围
- 已确认事实
- 可能原因
- 建议动作
- 是否需要升级响应级别
```

## MCP 接入

GitHub MCP：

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
        - list_pull_requests
        - get_pull_request
        - list_commits
```

内部 Grafana MCP 示例：

```yaml
mcp_servers:
  grafana:
    url: https://mcp.internal.example.com/grafana
    headers:
      Authorization: Bearer ${GRAFANA_TOKEN}
    tools:
      include:
        - query_metrics
        - get_dashboard
```

## 告警排查提示

在 Slack 中：

```text
请使用 incident-response 技能排查 api 服务过去 30 分钟延迟升高。
只做只读检查，不要重启或部署。
```

预期输出：

```text
当前状态：
影响范围：
已确认事实：
可能原因：
建议动作：
是否升级：
```

## 健康检查 Cron

提示：

```text
请创建一个每 10 分钟运行的 Cron：

目标：检查 https://api.example.com/health。
规则：
- HTTP 200 且响应时间 < 500ms：返回 [SILENT]。
- 否则发送告警到 Slack #alerts。

输出异常时包含：
- 时间
- 状态码
- 响应时间
- 错误摘要
- 建议下一步
```

查看：

```bash
hermes cron list
hermes cron status
```

## systemd 服务

```ini
[Unit]
Description=Hermes Ops Gateway
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=hermes
Group=hermes
WorkingDirectory=/opt/hermes-ops
Environment=HERMES_HOME=/home/hermes/.hermes-ops
Environment=PATH=/home/hermes/.local/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/home/hermes/.local/bin/hermes gateway
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

启用：

```bash
sudo systemctl daemon-reload
sudo systemctl enable hermes-ops-gateway
sudo systemctl start hermes-ops-gateway
```

## 验收标准

- Slack/Telegram 中授权用户能收到回复。
- 未授权用户无法调用。
- Gateway 重启后自动恢复。
- 健康检查 Cron 正常运行。
- 终端命令在 Docker 沙箱中执行。
- 告警排查不会自动重启服务。
- 日志和备份策略明确。

## 扩展方向

- 接入 PagerDuty 或 Opsgenie。
- 接入只读数据库 MCP。
- 增加周报 Cron。
- 增加 Hook 审计所有工具调用。
- 根据不同频道配置不同工具权限。

