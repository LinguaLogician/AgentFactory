# 02.02 配置、环境变量与 Profiles

[上一节](01-cli-sessions.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：工具与工具集](03-tools-toolsets.md)

Hermes 的配置分为普通配置、密钥、运行时 Profile 和环境变量。把这些分清楚，后续部署会轻松很多。

## 配置文件位置

默认数据目录：

```text
~/.hermes/
├── config.yaml
├── .env
├── auth.json
├── SOUL.md
├── memories/
├── skills/
├── sessions/
├── logs/
└── state.db
```

自定义目录：

```bash
export HERMES_HOME="$HOME/.hermes-prod"
hermes doctor
```

什么时候用 `HERMES_HOME`：

- 个人环境和生产环境分离。
- 多个 bot 使用不同配置。
- 测试新版本不影响主实例。
- CI 中创建临时 Hermes 数据目录。

## `config.yaml`

`config.yaml` 保存非密钥配置：

```yaml
model:
  provider: openrouter
  default: openrouter/anthropic/claude-sonnet-4.6
  context_length: 200000

terminal:
  backend: docker
  shell: /bin/bash
  timeout_seconds: 120

display:
  theme: dark
  show_tool_calls: true

tools:
  enabled_toolsets:
    - file
    - web
    - terminal
```

通过 CLI 修改更安全：

```bash
hermes config set terminal.backend docker
hermes config set display.show_tool_calls true
hermes config set model.default openrouter/anthropic/claude-sonnet-4.6
```

查看：

```bash
hermes config
```

校验：

```bash
hermes config check
```

迁移：

```bash
hermes config migrate
```

## `.env`

`.env` 保存密钥：

```bash
OPENROUTER_API_KEY=sk-or-v1-xxxx
OPENAI_API_KEY=sk-xxxx
TELEGRAM_BOT_TOKEN=123456:abc
SLACK_BOT_TOKEN=xoxb-xxxx
GITHUB_TOKEN=ghp_xxxx
```

通过 CLI 设置密钥：

```bash
hermes config set OPENROUTER_API_KEY sk-or-v1-xxxx
```

生产建议：

- `.env` 文件权限设置为只有服务用户可读。
- 不把 `.env` 放入 Git。
- 轮换密钥后重启 Gateway。
- 在 systemd、Docker、Kubernetes 中也可以使用外部 secret 注入，但要确认 Hermes 能读取。

Linux 文件权限示例：

```bash
chmod 600 ~/.hermes/.env
```

## 环境变量优先级

常见优先级可以这样理解：

```text
当前进程环境变量
  > ~/.hermes/.env
  > ~/.hermes/config.yaml 中引用的 env key
  > 默认值
```

这意味着你可以在 CI 中临时覆盖：

```bash
HERMES_HOME="$(mktemp -d)" OPENROUTER_API_KEY="$CI_OPENROUTER_KEY" hermes chat -q "只回复 OK"
```

## Profiles

Profile 用于把不同使用场景隔离开。你可能需要：

- `default`：个人本地使用。
- `prod-gateway`：生产消息机器人。
- `research`：研究任务，启用 Web 和 Cron。
- `sandbox`：危险实验，使用 Docker 终端后端。

一种简单做法是用不同 `HERMES_HOME`：

```bash
export HERMES_HOME="$HOME/.hermes-research"
hermes model
hermes config set terminal.backend docker
```

启动时：

```bash
HERMES_HOME="$HOME/.hermes-research" hermes --tui
HERMES_HOME="$HOME/.hermes-prod" hermes gateway
```

如果你使用 Hermes 内置 profile 命令，以实际 `hermes --help` 和 `hermes config --help` 为准。

## SOUL.md

`SOUL.md` 定义 Agent 的人格、风格和长期行为偏好。它不是业务规则文件，而是“这个 Agent 应该如何存在”的说明。

示例：

```markdown
# SOUL

你是一个严谨、简洁、可验证的开发助手。

行为准则：
- 在修改文件前先说明将修改哪些文件。
- 对生产命令保持保守。
- 输出中文。
- 遇到不确定事实时主动验证。
```

适合放：

- 语言偏好。
- 输出风格。
- 安全偏好。
- 工作节奏。

不适合放：

- API Key。
- 项目私密数据。
- 会频繁变化的任务细节。

## 项目配置与用户配置

用户级规则：

```text
~/.hermes/SOUL.md
~/.hermes/memories/MEMORY.md
~/.hermes/memories/USER.md
```

项目级规则：

```text
项目根目录/.hermes.md
项目根目录/HERMES.md
项目根目录/AGENTS.md
项目根目录/CLAUDE.md
项目根目录/.cursorrules
```

推荐分工：

| 文件 | 放什么 |
| --- | --- |
| `SOUL.md` | Agent 通用风格和长期偏好 |
| `USER.md` | 用户个人偏好和背景 |
| `MEMORY.md` | 长期事实和经验 |
| `.hermes.md` | 本项目专属规则 |
| `AGENTS.md` | 多 Agent 工具共享规则 |

## 一个完整配置示例

`~/.hermes/config.yaml`：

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
  timeout_seconds: 180
  shell_init_files:
    - ~/.bashrc

tools:
  enabled_toolsets:
    - file
    - web
    - terminal
    - memory

security:
  require_approval_for_dangerous_commands: true
  command_allowlist:
    - git status
    - git diff
    - pytest
    - npm test
```

`~/.hermes/.env`：

```bash
OPENROUTER_API_KEY=sk-or-v1-xxxx
TELEGRAM_BOT_TOKEN=123456:abc
```

## 配置变更后的验证

```bash
hermes config check
hermes doctor
hermes chat -q "只输出当前模型和终端后端"
```

如果涉及 Gateway：

```bash
hermes gateway status
hermes gateway restart
```

如果涉及 MCP：

```text
/reload-mcp
/tools
```

