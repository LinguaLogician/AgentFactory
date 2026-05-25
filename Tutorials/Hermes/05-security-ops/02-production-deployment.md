# 05.02 生产部署

[上一节](01-security-model.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：故障排查](03-troubleshooting.md)

生产部署的目标是：Hermes 能长期运行、可恢复、可审计，并且不会因为远程消息或定时任务获得过大权限。

## 推荐部署拓扑

```mermaid
flowchart TD
    Users["授权用户/团队频道"] --> Platform["Telegram/Slack/Discord"]
    Platform --> Gateway["Hermes Gateway Service"]
    Gateway --> Model["Model Provider"]
    Gateway --> Tools["MCP/Plugins/Tool Gateway"]
    Gateway --> Sandbox["Docker/SSH Sandbox"]
    Gateway --> Store["~/.hermes-prod state/logs/cron"]
    Sandbox --> Repo["工作目录或只读挂载"]
```

关键点：

- Gateway 使用专门服务用户。
- Hermes 数据目录与个人环境分开。
- 终端执行在沙箱里。
- 外部工具使用最小权限 token。
- 日志和备份路径明确。

## 创建服务用户

Linux 示例：

```bash
sudo useradd --create-home --shell /bin/bash hermes
sudo passwd -l hermes
sudo mkdir -p /opt/hermes-workspace
sudo chown -R hermes:hermes /opt/hermes-workspace
```

切换用户安装：

```bash
sudo -iu hermes
curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash
```

设置：

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

## 独立 HERMES_HOME

```bash
mkdir -p /home/hermes/.hermes-prod
export HERMES_HOME=/home/hermes/.hermes-prod
hermes model
hermes config set terminal.backend docker
```

写入 shell：

```bash
echo 'export HERMES_HOME=/home/hermes/.hermes-prod' >> ~/.bashrc
```

为什么要单独目录：

- 避免污染个人配置。
- 便于备份和迁移。
- 多个 bot 可以隔离。
- systemd 配置更清楚。

## 配置密钥

`.env`：

```bash
OPENROUTER_API_KEY=sk-or-v1-xxxx
TELEGRAM_BOT_TOKEN=123456:abc
SLACK_BOT_TOKEN=xoxb-xxxx
GITHUB_TOKEN=ghp_xxxx
```

权限：

```bash
chmod 600 /home/hermes/.hermes-prod/.env
```

systemd 也可以使用：

```ini
EnvironmentFile=/home/hermes/.hermes-prod/.env
```

但仍要确保文件权限正确。

## 生产 `config.yaml` 示例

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
  default_toolsets:
    - web
    - memory
  admin_toolsets:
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
  command_allowlist:
    - git status
    - git diff
    - pytest
    - npm test
```

## systemd 服务

`/etc/systemd/system/hermes-gateway.service`：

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
sudo systemctl status hermes-gateway
```

查看日志：

```bash
journalctl -u hermes-gateway -f
```

如果 Hermes 提供 `hermes gateway install`，可以优先使用内置安装器，再按企业规范微调 systemd 文件。

## Docker 沙箱镜像

`Dockerfile`：

```dockerfile
FROM python:3.12-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl ripgrep build-essential nodejs npm \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --shell /bin/bash sandbox
USER sandbox
WORKDIR /workspace
```

构建：

```bash
docker build -t hermes-agent-sandbox:latest .
```

配置：

```yaml
terminal:
  backend: docker
  docker:
    image: hermes-agent-sandbox:latest
    workdir: /workspace
```

## 日志轮转

`/etc/logrotate.d/hermes`：

```text
/home/hermes/.hermes-prod/logs/*.log {
    daily
    rotate 14
    compress
    missingok
    notifempty
    copytruncate
}
```

也要关注：

```bash
journalctl --disk-usage
```

## 备份策略

备份脚本：

```bash
#!/usr/bin/env bash
set -euo pipefail

HERMES_HOME=/home/hermes/.hermes-prod
BACKUP_DIR=/var/backups/hermes
DATE=$(date +%Y%m%d-%H%M%S)

mkdir -p "$BACKUP_DIR"
tar \
  --exclude='.env' \
  --exclude='auth.json' \
  -czf "$BACKUP_DIR/hermes-$DATE.tar.gz" \
  -C "$(dirname "$HERMES_HOME")" \
  "$(basename "$HERMES_HOME")"
```

用系统 cron 或 Hermes Cron 都可以执行，但备份密钥建议交给系统级工具。

## 更新流程

建议流程：

```bash
sudo systemctl stop hermes-gateway
sudo -iu hermes
export HERMES_HOME=/home/hermes/.hermes-prod
hermes backup
hermes update
hermes doctor
hermes config check
exit
sudo systemctl start hermes-gateway
sudo systemctl status hermes-gateway
```

如果没有 `hermes update`，按官方安装/升级文档执行。

更新前确认：

- 当前配置已备份。
- `.env` 可恢复。
- Gateway token 可用。
- 重要 Cron 任务已记录。
- 更新后运行 `hermes config migrate`。

## 监控指标

建议至少关注：

- Gateway 进程是否存活。
- 模型 API 错误率。
- Cron 执行失败。
- 日志大小。
- 终端后端启动失败。
- Token 配额。
- 平均响应时间。

健康检查脚本示例：

```bash
#!/usr/bin/env bash
set -euo pipefail

systemctl is-active --quiet hermes-gateway
hermes gateway status >/tmp/hermes-gateway-status.txt
hermes cron status >/tmp/hermes-cron-status.txt
```

## 多实例部署

如果要跑多个 bot：

```text
/home/hermes/.hermes-prod-telegram
/home/hermes/.hermes-prod-slack
/home/hermes/.hermes-research
```

systemd：

```ini
Environment=HERMES_HOME=/home/hermes/.hermes-prod-telegram
```

每个实例：

- 独立 `.env`。
- 独立 allowlist。
- 独立 Cron。
- 独立日志。
- 尽量独立终端沙箱。

## 生产上线检查清单

- `hermes doctor` 通过。
- `hermes config check` 通过。
- Gateway allowlist 配置完毕。
- 管理员列表最小化。
- 终端后端不是无保护 local。
- `.env` 权限为 600。
- 日志轮转配置完成。
- 备份策略完成。
- Cron 任务已审查。
- MCP 工具只启用必要工具。
- 服务重启后能自动恢复。

