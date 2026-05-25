# 06.03 项目：研究自动化系统

[上一节](02-team-ops-bot.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一章：参考资料](../99-reference/00-README.md)

本项目把 Hermes 配成长期研究助手，用于定期搜索、摘要、来源追踪、记忆沉淀和报告生成。

## 项目目标

完成后你将拥有：

- 一个 research profile。
- 一个 research Skill。
- 一个每周研究 Cron。
- 一个可追踪来源的报告模板。
- 一套“事实、推断、不确定点”输出规范。

## 场景示例

每周一早上，Hermes 自动：

1. 搜索过去 7 天 AI Agent、MCP、Hermes Agent、OpenAI Agents 相关更新。
2. 优先官方文档、GitHub release、论文和产品公告。
3. 去重和排序。
4. 生成中文摘要。
5. 更新长期研究笔记。
6. 发到 Telegram 或 Slack。

## 配置 research profile

```bash
export HERMES_HOME="$HOME/.hermes-research"
hermes model
```

`~/.hermes-research/config.yaml`：

```yaml
model:
  provider: openrouter
  default: openrouter/anthropic/claude-sonnet-4.6
  context_length: 200000

tools:
  enabled_toolsets:
    - web
    - file
    - memory
    - cron

terminal:
  backend: docker
  timeout_seconds: 120

cron:
  default_toolsets:
    - web
    - file
    - memory
```

## Research Skill

目录：

```bash
mkdir -p ~/.hermes-research/skills/structured-research
```

`SKILL.md`：

```markdown
# Structured Research

Use this skill when the user asks to research a technical topic, monitor recent
updates, compare frameworks, or produce a sourced report.

## Source Priority

1. Official documentation
2. Official GitHub repositories and releases
3. Standards or protocol specifications
4. Research papers
5. Reputable technical blogs

## Workflow

1. Clarify the topic and time window.
2. Search multiple source types.
3. Deduplicate results.
4. Separate confirmed facts, interpretation, and uncertainty.
5. Produce a Chinese report with links.
6. Suggest follow-up search terms.

## Output Format

## 摘要

## 重要更新

Each item:
- 标题
- 来源
- 日期
- 关键变化
- 影响

## 趋势判断

## 不确定点

## 后续跟踪

## Safety

- Do not cite unsourced claims as facts.
- Do not copy long passages from sources.
- Do not write credentials into notes.
```

## 研究提示模板

```text
请使用 structured-research 技能研究 Hermes Agent 最近 30 天更新。

要求：
- 只把官方文档和官方 GitHub 作为事实来源。
- 中文输出。
- 每条结论附链接。
- 区分“已确认事实”和“我的推断”。
- 不要长篇复制原文。
```

## 研究笔记文件

创建：

```text
~/research-notes/
├── hermes-agent.md
├── mcp.md
└── agent-frameworks.md
```

`hermes-agent.md` 模板：

```markdown
# Hermes Agent Research Notes

## Stable Facts

- ...

## Timeline

### 2026-05-22

- ...

## Open Questions

- ...

## Follow-up Keywords

- ...
```

提示：

```text
请根据本次研究结果更新 ~/research-notes/hermes-agent.md。
要求：
- 不要覆盖已有笔记。
- 在 Timeline 下追加今天日期。
- Stable Facts 只写长期稳定事实。
- Open Questions 保留未确认内容。
```

## 每周 Cron

提示：

```text
请创建每周一 09:00 的 Cron：

名称：weekly-agent-research。
使用 structured-research 技能。

任务：
- 搜索过去 7 天 AI Agent、Hermes Agent、MCP、Agent Gateway 相关更新。
- 优先官方文档、GitHub releases、论文和标准。
- 去重。
- 输出中文报告。
- 更新 ~/research-notes/agent-frameworks.md。

输出格式：
1. 本周最重要 5 条。
2. 来源链接。
3. 已确认事实。
4. 推断影响。
5. 下周继续跟踪关键词。

投递：Telegram 私聊。
```

## 质量控制

让 Hermes 自检：

```text
请检查刚才报告中每条事实是否都有来源链接。
没有来源的内容请移到“推断”或“不确定点”。
```

去重：

```text
请把重复来源合并，同一 GitHub release 和官方文档页算同一事件。
```

时间窗口：

```text
只保留 2026-05-15 到 2026-05-22 之间发布或更新的内容。
```

## 报告模板

```markdown
# Weekly Agent Research

## 摘要

## 重要更新

| 主题 | 来源 | 日期 | 关键变化 | 影响 |
| --- | --- | --- | --- | --- |

## 已确认事实

## 推断影响

## 不确定点

## 后续跟踪

## Sources
```

## 常见风险

### 过度依赖搜索摘要

要求 Hermes 打开来源页面，不只看搜索结果。

```text
请打开每个来源并基于正文摘要，不要只依赖搜索结果摘要。
```

### 时间窗口混乱

使用绝对日期：

```text
今天是 2026-05-22。只研究 2026-05-15 到 2026-05-22 的更新。
```

### 把推断写成事实

```text
请把没有官方来源支持的内容标为“推断”。
```

### 笔记污染

```text
Stable Facts 只保存稳定、已确认、未来会复用的信息。不要把临时新闻放入长期事实。
```

## 验收标准

- Cron 能定时运行。
- 报告包含来源链接。
- 事实和推断分开。
- 长期笔记按日期追加。
- 没有大段复制来源原文。
- 无来源信息不会被当作事实。

## 扩展方向

- 增加 arXiv 或 Semantic Scholar MCP。
- 增加 GitHub release 监控。
- 用 Slack 频道做团队研究流。
- 每月自动生成趋势报告。
- 用 Memory 保存长期观察结论。

