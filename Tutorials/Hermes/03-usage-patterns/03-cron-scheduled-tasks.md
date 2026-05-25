# 03.03 Cron 定时任务

[上一节](02-terminal-file-workflows.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：子代理与并行工作](04-delegation-parallel-work.md)

Hermes 的 Cron 能把自然语言任务变成定时执行的 Agent 工作流。它适合日报、周报、监控摘要、周期性研究和提醒。

## Cron 的运行前提

Cron 通常由 Hermes Gateway 调度，所以要先保证 Gateway 在运行：

```bash
hermes gateway status
hermes gateway start
```

查看 Cron：

```bash
hermes cron status
hermes cron list
```

## 创建任务的方式

你可以在对话中说：

```text
每天上午 9 点，搜索 AI Agent 相关新闻，筛出最重要的 5 条，用中文摘要后发给我。
```

也可以用 CLI：

```bash
hermes cron list
hermes cron run <job-id>
hermes cron pause <job-id>
hermes cron resume <job-id>
hermes cron delete <job-id>
```

具体命令参数以 `hermes cron --help` 为准。

## Cron 任务结构

一个好的 Cron 任务应包含：

- 触发时间。
- 任务目标。
- 数据来源。
- 可用工具。
- 输出格式。
- 投递位置。
- 失败处理。
- 是否静默。

示例提示：

```text
请创建一个定时任务：

时间：每个工作日上午 9:00。
目标：搜索过去 24 小时 AI Agent、MCP、Hermes Agent 相关重大更新。
来源：优先官方博客、GitHub release、技术媒体。
输出：中文，最多 8 条，每条包含标题、摘要、链接、重要性。
投递：发到我的 Telegram 私聊。
失败处理：如果搜索失败，输出错误摘要。
```

## 一次性任务

一次性任务适合“稍后提醒”：

```text
30 分钟后提醒我检查 Hermes Gateway 是否还在运行。
```

或：

```text
明天上午 10 点帮我生成本周项目状态摘要。
```

如果只是当前线程短时间继续，某些环境也会有 thread heartbeat 类型的提醒；Hermes Cron 更适合长期独立任务。

## 周期任务

日报：

```text
每天 18:00 读取今天的 git commit、打开的 issue 和未完成 PR，生成研发日报。
```

周报：

```text
每周五 17:00 汇总本周 closed issues、merged PR 和 release notes，生成中文周报草稿。
```

监控：

```text
每 15 分钟检查 https://api.example.com/health。如果连续两次失败，向 Slack #alerts 发送摘要。
```

研究：

```text
每周一上午搜索 Hermes Agent、MCP、Agent Frameworks 的新动态，更新研究笔记并发送摘要。
```

## 输出静默

有些 Cron 只在异常时通知。你可以约定：

```text
如果一切正常，请返回 [SILENT]，不要发送消息；只有异常时输出告警摘要。
```

示例：

```text
每 30 分钟检查服务健康。
- 如果 HTTP 200 且响应时间小于 500ms，返回 [SILENT]。
- 否则发送告警，包含状态码、响应时间和最近一次成功时间。
```

## 使用 Skills 驱动 Cron

固定流程建议写成 Skill，再让 Cron 使用：

```text
请创建每周五 17:00 的任务，使用 release-checklist 技能，为当前项目生成发布准备报告。
```

Skill 中放：

- 检查流程。
- 命令脚本。
- 输出模板。
- 风险分类。

Cron prompt 中放：

- 时间。
- 目标。
- 投递位置。
- 本次项目路径。

## Cron 与工具权限

Cron 会自动运行，更要收紧权限。

建议：

```yaml
cron:
  default_toolsets:
    - web
    - file
    - memory
  require_confirmation_for_terminal: true
```

高风险 Cron 不应该拥有：

- 无限制终端执行。
- 生产数据库写权限。
- 管理员 SSH key。
- 发布和部署 token。

如果必须使用终端：

- 使用 Docker/SSH 沙箱。
- 限制 workdir。
- 只允许只读命令。
- 对异常告警，不自动修复。

## Cron 文件和输出

常见位置：

```text
~/.hermes/cron/
├── jobs/
├── output/
└── state/
```

查看最近输出：

```bash
find ~/.hermes/cron/output -type f | sort | tail -n 10
```

排查：

```bash
hermes cron status
hermes cron list
tail -n 100 ~/.hermes/logs/gateway.log
```

## Cron 任务示例：AI 资讯摘要

提示：

```text
请创建一个 Cron 任务：

名称：weekly-agent-news
时间：每周一 09:00。
任务：
- 搜索过去 7 天 AI Agent、MCP、Hermes Agent、OpenAI Agents 相关更新。
- 优先官方文档、GitHub release、研究论文、产品公告。
- 输出中文摘要。

格式：
1. 本周最重要的 5 条更新。
2. 每条包含来源链接。
3. 标注“已确认事实”和“推断影响”。
4. 最后列出值得继续跟踪的关键词。

投递：Telegram 私聊。
```

## Cron 任务示例：代码仓库周报

提示：

```text
请创建一个每周五 17:30 的任务：

目标：生成当前仓库研发周报。
步骤：
1. 读取最近 7 天 git log。
2. 列出 merged PR 和 closed issues，如果 GitHub MCP 可用则调用它。
3. 汇总完成事项、风险、下周建议。
4. 不要修改文件。

输出：中文 Markdown。
投递：Slack #dev-weekly。
```

## Cron 任务示例：服务健康检查

提示：

```text
请创建一个每 10 分钟运行的任务：

目标：检查 https://api.example.com/health。
规则：
- HTTP 200 且响应小于 500ms：返回 [SILENT]。
- 否则发告警到 Slack #alerts。

输出异常时包含：
- 时间
- 状态码
- 响应时间
- 错误内容前 300 字
- 建议下一步
```

## 修改和删除任务

查看：

```bash
hermes cron list
```

暂停：

```bash
hermes cron pause weekly-agent-news
```

恢复：

```bash
hermes cron resume weekly-agent-news
```

立即运行一次：

```bash
hermes cron run weekly-agent-news
```

删除：

```bash
hermes cron delete weekly-agent-news
```

删除前建议：

```bash
hermes cron show weekly-agent-news
```

## Cron 设计清单

- 任务是否自包含。
- 是否说明时间和时区。
- 是否说明数据来源。
- 是否有输出格式。
- 是否有异常处理。
- 是否避免高风险权限。
- 是否配置投递目标。
- 是否有静默规则。
- 是否能手动运行测试。

