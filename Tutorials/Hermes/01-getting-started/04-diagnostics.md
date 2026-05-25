# 01.04 诊断与修复

[上一节](03-provider-config.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一章：核心概念](../02-core-concepts/00-README.md)

Hermes 的问题通常来自四类：安装路径、模型配置、终端环境、工具/网关权限。排查时先跑诊断命令，不要盲目改配置。

## 第一组诊断命令

```bash
hermes doctor
hermes --version
hermes config
hermes config check
```

升级后配置缺失：

```bash
hermes config migrate
```

查看会话：

```bash
hermes sessions list
```

查看网关：

```bash
hermes gateway status
```

查看 Cron：

```bash
hermes cron status
hermes cron list
```

## 日志位置

常见日志目录：

```text
~/.hermes/logs/
├── errors.log
├── gateway.log
└── ...
```

查看：

```bash
ls ~/.hermes/logs
tail -n 100 ~/.hermes/logs/errors.log
tail -n 100 ~/.hermes/logs/gateway.log
```

如果你启用了 profile 或自定义 `HERMES_HOME`，日志路径会跟着变化。

## 问题一：命令不存在

现象：

```text
hermes: command not found
```

排查：

```bash
ls ~/.local/bin/hermes
echo "$PATH"
```

修复：

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

zsh：

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

## 问题二：API Key 不工作

现象：

- 启动时报 `API key not set`。
- 第一次请求 401/403。
- OpenRouter 400 或模型不可用。

排查：

```bash
hermes config
hermes model
grep -E "OPENROUTER|OPENAI|NOUS|ANTHROPIC" ~/.hermes/.env
```

修复：

```bash
hermes model
hermes config set OPENROUTER_API_KEY sk-or-v1-xxxx
```

注意：

- OpenAI key 不能当 OpenRouter key 使用。
- 模型 ID 需要与 provider 对应。
- 某些模型需要账户余额、订阅或区域权限。

## 问题三：模型上下文不足

现象：

- Hermes 启动拒绝某模型。
- 长任务很快上下文溢出。
- 工具调用中途丢失前文。

原因：Hermes Agent 类型任务至少需要 64K 上下文窗口。

修复：

```yaml
model:
  default: your-model
  context_length: 131072
```

或重新选择模型：

```bash
hermes model
```

会话内检查：

```text
/usage
```

## 问题四：终端工具找不到依赖

现象：

```text
node: command not found
python: command not found
npm: command not found
```

排查：

```bash
which node
which python3
echo "$SHELL"
```

Hermes 可能没有读到你交互 shell 的初始化文件。配置：

```yaml
terminal:
  shell_init_files:
    - ~/.bashrc
    - ~/.zshrc
    - ~/.nvm/nvm.sh
```

如果你在 systemd 或网关中运行，还要检查服务环境变量。

## 问题五：危险命令被阻止

现象：Hermes 请求审批某个命令。

这是安全机制，不是错误。你可以：

- 审查命令后批准一次。
- 要求 Hermes 改用更安全命令。
- 在容器后端中运行。
- 不建议在本机随便开启 `--yolo`。

示例替代提示：

```text
不要执行删除命令。请先列出将被删除的文件，并解释为什么可以删除。
```

## 问题六：Gateway 没响应

排查：

```bash
hermes gateway status
tail -n 100 ~/.hermes/logs/gateway.log
hermes config
```

确认：

- 平台 token 是否正确。
- allowlist 是否包含你的用户 ID。
- Gateway 服务是否正在运行。
- 机器人是否被加到群或频道。
- Discord/Slack/Telegram 是否有平台侧权限。

重新配置：

```bash
hermes gateway setup
hermes gateway start
```

前台运行便于看日志：

```bash
hermes gateway
```

## 问题七：Cron 不执行

Cron 由 Gateway 调度。先确认 Gateway 在运行：

```bash
hermes gateway status
hermes cron status
hermes cron list
```

检查任务输出：

```bash
find ~/.hermes/cron/output -type f | tail
```

常见原因：

- Gateway 没启动。
- 任务是一次性 schedule，已经执行完并消失。
- 任务返回 `[SILENT]`，所以没有投递。
- delivery 目标未配置。
- prompt 不够自包含，Agent 不知道要查什么。

## 问题八：MCP 工具没有出现

排查：

```bash
node --version
npx --version
hermes config
```

配置修改后，在会话内：

```text
/reload-mcp
/tools
```

检查：

- `mcp_servers` 是否写在 `~/.hermes/config.yaml`。
- `command`/`args` 或 `url` 是否正确。
- `enabled: false` 是否禁用了服务。
- `tools.include`/`tools.exclude` 是否把工具过滤掉。
- MCP server 自身是否能独立启动。

## 最小复现模板

提 issue 或向团队求助时，准备这些信息：

```text
操作系统：
Hermes 版本：
安装方式：
启动命令：
模型 provider：
终端 backend：
是否使用 Gateway/Cron/MCP：
完整错误信息：
hermes doctor 关键输出：
```

不要粘贴 API Key、Token、`.env` 全文或私有日志。

## 排查顺序总结

1. `hermes doctor`
2. `hermes config`
3. `hermes model`
4. 检查 `~/.hermes/.env`
5. 查看 `~/.hermes/logs/`
6. 用最小 one-shot 测试
7. 再排查 Gateway、Cron、MCP、插件等扩展层

