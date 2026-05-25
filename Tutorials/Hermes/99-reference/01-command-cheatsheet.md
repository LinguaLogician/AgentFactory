# 99.01 命令速查

[返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：配置模板](02-config-templates.md)

本页汇总 Hermes 常用命令。不同版本命令参数可能变化，遇到差异时以 `--help` 为准。

## 基础

```bash
hermes
hermes --tui
hermes --version
hermes --help
hermes doctor
```

## 聊天

```bash
# 一次性请求
hermes chat -q "只回复 OK"

# 指定模型
hermes chat --model "openrouter/anthropic/claude-sonnet-4.6" -q "解释当前项目"

# 指定工具集
hermes chat --toolsets "file,web" -q "只读分析 README"

# 预加载技能
hermes chat -s pr-workflow -q "根据 git diff 写 PR 描述"
```

## 会话

```bash
# 恢复最近会话
hermes --continue
hermes -c

# 恢复指定会话
hermes --resume <session-id>
hermes -r <session-id>

# 列出会话
hermes sessions list
```

会话内：

```text
/title <name>
/save
/new
/reset
/usage
/compact
/rollback
```

## 模型

```bash
hermes model
hermes config set OPENROUTER_API_KEY sk-or-v1-xxxx
hermes config set OPENAI_API_KEY sk-xxxx
hermes config set model.default openrouter/anthropic/claude-sonnet-4.6
```

会话内：

```text
/model
/reasoning high
```

## 配置

```bash
hermes config
hermes config check
hermes config migrate
hermes config set terminal.backend docker
hermes config set display.show_tool_calls true
```

使用独立数据目录：

```bash
HERMES_HOME="$HOME/.hermes-dev" hermes doctor
HERMES_HOME="$HOME/.hermes-prod" hermes gateway
```

## 工具

```bash
hermes tools
hermes chat --toolsets "file,terminal,web" -q "分析项目"
```

会话内：

```text
/tools
/reload-mcp
```

## Skills

```bash
hermes -s pr-workflow
hermes chat -s release-checklist -q "生成发布报告"
```

会话内：

```text
/skills browse
/skills list
/skills install <skill-name>
```

## Gateway

```bash
hermes gateway setup
hermes gateway
hermes gateway start
hermes gateway stop
hermes gateway restart
hermes gateway status
hermes gateway install
```

日志：

```bash
tail -n 100 ~/.hermes/logs/gateway.log
journalctl -u hermes-gateway -f
```

## Cron

```bash
hermes cron status
hermes cron list
hermes cron run <job-id>
hermes cron pause <job-id>
hermes cron resume <job-id>
hermes cron delete <job-id>
```

会话中创建：

```text
每天上午 9 点搜索 AI Agent 相关新闻，中文摘要后发到我的 Telegram。
```

静默规则：

```text
如果一切正常，请返回 [SILENT]，不要发送通知。
```

## 备份和更新

```bash
hermes backup
hermes update
hermes doctor
hermes config check
```

手动备份：

```bash
tar --exclude='.env' --exclude='auth.json' \
  -czf hermes-backup-$(date +%Y%m%d).tar.gz \
  -C "$HOME" .hermes
```

## 常用提示命令组合

只读分析：

```bash
hermes chat --toolsets "file" -q "只读分析当前目录，列出项目结构"
```

修复测试：

```bash
hermes chat --toolsets "file,terminal" -q "运行最小测试，定位失败原因，修复后重新验证"
```

研究：

```bash
hermes chat --toolsets "web,file" -q "研究 Hermes Agent MCP 官方配置方式，并给来源链接"
```

生成 PR：

```bash
hermes chat -s pr-workflow -q "根据当前 git diff 生成中文 PR 描述，不要修改文件"
```

