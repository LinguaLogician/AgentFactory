# 00.03 学习路线

[上一节](02-architecture-map.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一章：快速开始](../01-getting-started/00-README.md)

Hermes 的内容很多，不建议一开始就配置所有平台。按阶段学习会更稳。

## 阶段一：能跑起来

目标：在本机完成安装、模型配置和第一次聊天。

你需要掌握：

- 安装方式。
- `hermes model`。
- `hermes` 与 `hermes --tui`。
- `hermes --continue`。
- `hermes doctor`。

对应章节：

- [../01-getting-started/01-installation.md](../01-getting-started/01-installation.md)
- [../01-getting-started/02-first-run.md](../01-getting-started/02-first-run.md)
- [../01-getting-started/03-provider-config.md](../01-getting-started/03-provider-config.md)

完成标准：

```bash
hermes chat -q "用三句话介绍当前目录"
hermes --continue
hermes doctor
```

## 阶段二：理解权限和上下文

目标：知道 Hermes 为什么能操作文件、执行命令，以及它读取了哪些上下文。

你需要掌握：

- Tool 和 Toolset 的关系。
- CLI 与 Slash Commands。
- `~/.hermes/config.yaml` 与 `.env`。
- `.hermes.md`、`AGENTS.md`、`SOUL.md`。
- `MEMORY.md` 与 `USER.md`。

对应章节：

- [../02-core-concepts/01-cli-sessions.md](../02-core-concepts/01-cli-sessions.md)
- [../02-core-concepts/02-configuration-profiles.md](../02-core-concepts/02-configuration-profiles.md)
- [../02-core-concepts/03-tools-toolsets.md](../02-core-concepts/03-tools-toolsets.md)
- [../02-core-concepts/05-memory-context.md](../02-core-concepts/05-memory-context.md)

完成标准：

```bash
hermes tools
hermes config
hermes sessions list
```

并能解释：

- 为什么生产环境不应该直接使用 `terminal.backend: local`。
- 为什么密钥不应该写进 `AGENTS.md`。
- 为什么 Skills 比“每次把长提示词复制给模型”更适合固定流程。

## 阶段三：形成个人工作流

目标：把 Hermes 用在代码、研究、文档或运维任务中。

你需要掌握：

- 任务提示的目标、约束、验收标准。
- 文件编辑与终端执行的安全使用方式。
- 子代理并行处理。
- 一次性任务和周期任务的区别。

对应章节：

- [../03-usage-patterns/01-prompting-workflows.md](../03-usage-patterns/01-prompting-workflows.md)
- [../03-usage-patterns/02-terminal-file-workflows.md](../03-usage-patterns/02-terminal-file-workflows.md)
- [../03-usage-patterns/03-cron-scheduled-tasks.md](../03-usage-patterns/03-cron-scheduled-tasks.md)
- [../03-usage-patterns/04-delegation-parallel-work.md](../03-usage-patterns/04-delegation-parallel-work.md)

完成标准：

```text
请阅读 @folder:src 和 @file:README.md，找出项目入口，列出三个最可能的风险点。
```

```text
请在不修改代码的情况下运行测试，定位失败原因，给出最小修复方案。
```

## 阶段四：连接外部系统

目标：让 Hermes 进入真实协作环境。

你需要掌握：

- Gateway 配置和用户授权。
- MCP server 连接与过滤。
- Plugins 和 Hooks。
- Nous Tool Gateway 的使用边界。

对应章节：

- [../04-integrations/01-messaging-gateway.md](../04-integrations/01-messaging-gateway.md)
- [../04-integrations/02-mcp.md](../04-integrations/02-mcp.md)
- [../04-integrations/03-plugins-hooks.md](../04-integrations/03-plugins-hooks.md)
- [../04-integrations/04-nous-tool-gateway.md](../04-integrations/04-nous-tool-gateway.md)

完成标准：

```bash
hermes gateway setup
hermes gateway status
```

并至少完成一个外部集成：

- Telegram 私聊机器人。
- GitHub MCP。
- 一个自定义 Plugin 工具。
- 一个 shell hook 守卫规则。

## 阶段五：生产化

目标：让 Hermes 可以长期、安全、可观测地运行。

你需要掌握：

- allowlist 与管理员命令。
- Docker/SSH/Modal/Daytona/Singularity 后端。
- Gateway 服务化运行。
- Cron 任务存储和输出。
- 日志、备份、更新、密钥迁移。
- 故障排查顺序。

对应章节：

- [../05-security-ops/01-security-model.md](../05-security-ops/01-security-model.md)
- [../05-security-ops/02-production-deployment.md](../05-security-ops/02-production-deployment.md)
- [../05-security-ops/03-troubleshooting.md](../05-security-ops/03-troubleshooting.md)

完成标准：

```bash
hermes gateway install
hermes gateway status
hermes cron status
hermes backup
```

生产环境最低要求：

- 终端后端不使用无隔离的 `local`。
- Gateway 有明确允许用户。
- `.env` 不进入 Git。
- 高风险命令有审批或由容器隔离。
- 日志和备份路径清晰。
