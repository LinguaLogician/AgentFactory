# 04.01 Messaging Gateway

[返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：MCP 集成](02-mcp.md)

Messaging Gateway 让 Hermes 不只存在于终端中，还能作为常驻机器人接入 Telegram、Discord、Slack、Signal、WhatsApp、Email、Teams 等平台。

## Gateway 适合什么

- 在手机上远程让 Hermes 做任务。
- 团队频道中查询状态、生成摘要、处理告警。
- 让 Cron 任务把结果发到指定平台。
- 让多个授权用户与同一个 Agent 协作。
- 把 Hermes 作为内部运维或研究机器人。

## Gateway 基本命令

```bash
hermes gateway setup
hermes gateway
hermes gateway start
hermes gateway stop
hermes gateway restart
hermes gateway status
```

服务化安装：

```bash
hermes gateway install
```

查看日志：

```bash
tail -n 100 ~/.hermes/logs/gateway.log
```

具体子命令随版本变化，以：

```bash
hermes gateway --help
```

为准。

## 最小配置模型

Gateway 由三部分组成：

```text
平台 token
  -> Telegram Bot Token / Slack Bot Token / Discord Token ...

用户授权
  -> allowed users / admin users / allowed channels

Agent 配置
  -> model / tools / terminal backend / cron / delivery
```

不要只配置 token 而不配置 allowlist。生产中必须明确谁能调用机器人。

## Telegram 示例

步骤：

1. 在 Telegram 中通过 BotFather 创建 bot。
2. 获得 Bot Token。
3. 写入 Hermes `.env`。
4. 配置允许用户。
5. 启动 Gateway。

示例：

```bash
hermes config set TELEGRAM_BOT_TOKEN "123456:ABC-DEF..."
hermes gateway setup
hermes gateway
```

配置片段：

```yaml
gateway:
  platforms:
    telegram:
      enabled: true
      token_env: TELEGRAM_BOT_TOKEN
      allowed_users:
        - "123456789"
      admins:
        - "123456789"
```

获取用户 ID 的方式可以通过平台提供的 bot、日志或 Hermes 配对流程完成。不要把 bot 加入公开群后开放所有用户。

## Discord 示例

准备：

- Discord Developer Portal 创建应用。
- 添加 bot。
- 开启必要 intents。
- 邀请 bot 进服务器。

`.env`：

```bash
DISCORD_BOT_TOKEN=your-discord-token
```

`config.yaml`：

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

启动：

```bash
hermes gateway
```

## Slack 示例

`.env`：

```bash
SLACK_BOT_TOKEN=xoxb-xxxx
SLACK_APP_TOKEN=xapp-xxxx
```

`config.yaml`：

```yaml
gateway:
  platforms:
    slack:
      enabled: true
      bot_token_env: SLACK_BOT_TOKEN
      app_token_env: SLACK_APP_TOKEN
      allowed_users:
        - "U0123456789"
      allowed_channels:
        - "C0123456789"
```

Slack 常见问题：

- Bot 没有加入频道。
- App 没有开启 Socket Mode。
- 权限 scope 不足。
- 使用了用户 ID 以外的显示名。

## 消息处理模式

当 Gateway 正在处理任务时，用户又发来新消息，常见策略包括：

| 模式 | 行为 | 适合场景 |
| --- | --- | --- |
| interrupt | 新消息中断当前任务 | 私聊、快速纠偏 |
| queue | 新消息排队 | 团队频道、避免任务丢失 |
| steer | 新消息作为方向调整 | 长任务协作 |

配置示例：

```yaml
gateway:
  message_handling:
    default_mode: interrupt
    group_mode: queue
```

如果你在团队频道中使用，建议 `queue` 或明确命令触发，避免多人同时改向。

## 平台命令

Gateway 中通常可用：

```text
/help
/status
/model
/tools
/cron
/sessions
```

部分平台支持按钮、附件、语音、图片、引用消息和线程回复。实际功能取决于平台 API。

## 附件与多模态

Hermes Gateway 可以处理常见附件：

- 图片：让模型分析截图、照片、图表。
- 音频：转写后进入对话。
- 文档：作为文件上下文。
- 链接：提取网页内容。

提示示例：

```text
请分析这张错误截图，判断是前端、后端还是网络问题，并给出排查步骤。
```

生产建议：

- 附件大小设置上限。
- 不自动下载不可信大文件。
- 不把敏感文档发到第三方模型前未确认。

## Gateway 与 Cron

Cron 结果通常需要投递，Gateway 提供投递通道。

示例：

```text
每天 9 点生成 AI 资讯摘要，并发到 Telegram 私聊。
```

或：

```text
每 15 分钟检查服务健康，如果异常发到 Slack #alerts。
```

需要确认：

- 目标平台已启用。
- 目标用户/频道在 allowlist 内。
- Gateway 持续运行。

## Gateway 与终端权限

Gateway 是安全风险最高的入口之一，因为它把“远程消息”变成“本机或服务器动作”。

建议配置：

```yaml
terminal:
  backend: docker

gateway:
  default_toolsets:
    - web
    - file
    - memory
  restricted_toolsets_for_groups:
    - terminal

security:
  require_approval_for_dangerous_commands: true
```

进一步建议：

- 私聊和群聊使用不同权限。
- 管理员命令仅限 admin users。
- 终端后端使用容器或远程低权限账号。
- 对生产命令强制人工审批。

## 服务化运行

systemd 示例思路：

```ini
[Unit]
Description=Hermes Gateway
After=network-online.target

[Service]
Type=simple
User=hermes
Environment=HERMES_HOME=/home/hermes/.hermes-prod
ExecStart=/home/hermes/.local/bin/hermes gateway
Restart=always
RestartSec=5
WorkingDirectory=/home/hermes

[Install]
WantedBy=multi-user.target
```

安装后：

```bash
sudo systemctl daemon-reload
sudo systemctl enable hermes-gateway
sudo systemctl start hermes-gateway
sudo systemctl status hermes-gateway
```

如果 Hermes 内置 `gateway install` 可满足需求，优先使用内置命令。

## 故障排查

```bash
hermes gateway status
tail -n 200 ~/.hermes/logs/gateway.log
hermes doctor
hermes config
```

检查项：

- Token 是否有效。
- Bot 是否在线。
- 用户或频道是否在 allowlist。
- 平台权限是否完整。
- 模型 provider 是否可用。
- 终端后端是否能启动。
- `.env` 是否能被服务进程读取。

## Gateway 安全清单

- 已配置 allowed users。
- 已限制 allowed channels。
- 管理员和普通用户权限分开。
- 群聊默认不允许终端。
- 使用 Docker/SSH 等隔离后端。
- 日志路径和轮转策略明确。
- Token 存在 `.env` 或 Secret Manager。
- 高风险动作需要确认。

