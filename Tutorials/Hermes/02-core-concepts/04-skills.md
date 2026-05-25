# 02.04 Skills 技能系统

[上一节](03-tools-toolsets.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：记忆与上下文](05-memory-context.md)

Skills 是 Hermes 中最重要的扩展方式之一。它把“某类任务应该怎么做”封装成可复用的目录，而不是每次都把长提示词复制到对话里。

## Skill 解决什么问题

如果你经常对 Hermes 说：

```text
每次写 PR 描述都要包含背景、改动、测试、风险、回滚计划。
```

或：

```text
每次查线上告警都先查 Grafana，再查日志，再查最近部署。
```

这类固定流程就适合写成 Skill。

Skill 可以包含：

- `SKILL.md`：核心说明。
- `scripts/`：可执行脚本。
- `references/`：参考资料。
- `assets/`：模板、图片、样例文件。
- 其它按需文件。

## Skill 基本结构

```text
~/.hermes/skills/
└── github-pr-workflow/
    ├── SKILL.md
    ├── scripts/
    │   └── collect_pr_context.sh
    ├── references/
    │   └── pr-template.md
    └── assets/
        └── risk-matrix.csv
```

最小 `SKILL.md`：

```markdown
# GitHub PR Workflow

Use this skill when the user asks to prepare a pull request description,
review a diff, or summarize code changes for reviewers.

## Workflow

1. Inspect the current branch and diff.
2. Identify changed files and behavioral impact.
3. Run relevant tests if allowed.
4. Produce a PR description with:
   - Background
   - Changes
   - Tests
   - Risks
   - Rollback plan

## Constraints

- Do not push branches unless the user explicitly asks.
- Do not modify unrelated files.
- Ask before running destructive Git commands.
```

虽然教程用中文，但很多 Skill 描述可以写英文或中英混合。关键是让模型准确理解触发条件和流程。

## 安装和浏览 Skills

会话内：

```text
/skills browse
/skills install <skill-name>
/skills list
```

命令行：

```bash
hermes -s github-pr-workflow
hermes chat -s github-pr-workflow -q "根据当前 diff 写 PR 描述"
```

如果 Skill 放在本地目录：

```bash
mkdir -p ~/.hermes/skills/my-skill
```

然后写入 `SKILL.md`。

## Skill 的触发方式

Hermes 可以通过 Skill 的描述判断何时加载。好的 Skill 开头应该明确：

```markdown
Use this skill when the user asks to investigate production incidents,
triage alerts, inspect logs, or summarize operational status.
```

不要写太泛：

```markdown
Use this skill for everything.
```

原因：泛化 Skill 会污染上下文，让 Agent 每次任务都加载无关说明。

## Progressive Disclosure

技能系统的一个核心思想是渐进披露：

- `SKILL.md` 放最必要的流程和入口。
- 大段参考资料放 `references/`。
- 只有当任务需要时才让 Agent 读取具体参考。
- 脚本放 `scripts/`，需要执行时再调用。

错误写法：

```markdown
# Huge Skill

这里粘贴 3000 行公司所有 API 文档。
```

更好的结构：

```text
incident-response/
├── SKILL.md
├── references/
│   ├── grafana-dashboard-map.md
│   ├── logging-query-guide.md
│   └── escalation-policy.md
└── scripts/
    ├── check_recent_deploys.sh
    └── summarize_error_rate.py
```

`SKILL.md` 中只写：

```markdown
When investigating API latency, read references/grafana-dashboard-map.md.
When investigating exceptions, read references/logging-query-guide.md.
```

## 一个完整 Skill 示例：发布检查

目录：

```text
~/.hermes/skills/release-checklist/
├── SKILL.md
└── scripts/
    └── collect_release_info.sh
```

`SKILL.md`：

```markdown
# Release Checklist

Use this skill when the user asks to prepare, review, or validate a software
release.

## Required Output

Produce a Chinese release readiness report with:

1. Version and branch
2. Changed modules
3. Test status
4. Migration risk
5. Rollback plan
6. Open questions

## Workflow

1. Inspect git status and current branch.
2. Inspect commits since the latest tag.
3. Run the helper script if terminal tools are available.
4. Do not create tags, push branches, or deploy unless explicitly requested.

## Helper Script

Run:

```bash
bash scripts/collect_release_info.sh
```

Use its output as supporting context, not as the final answer.
```

`scripts/collect_release_info.sh`：

```bash
#!/usr/bin/env bash
set -euo pipefail

echo "Branch:"
git branch --show-current

echo
echo "Status:"
git status --short

echo
echo "Latest tag:"
git describe --tags --abbrev=0 2>/dev/null || true

echo
echo "Recent commits:"
git log --oneline -20
```

赋予执行权限：

```bash
chmod +x ~/.hermes/skills/release-checklist/scripts/collect_release_info.sh
```

使用：

```bash
hermes -s release-checklist
```

提示：

```text
请使用 release-checklist 技能，为当前分支生成发布就绪报告。不要修改文件。
```

## 适合写成 Skill 的内容

- 代码审查标准。
- 发布流程。
- 事故响应流程。
- 数据分析步骤。
- 合规检查清单。
- 常用 API 访问方法。
- 文档写作模板。
- 项目特定操作手册。

## 不适合写成 Skill 的内容

- 一次性任务。
- 大量敏感密钥。
- 频繁变化的临时状态。
- 应该由 MCP/API 动态查询的数据。
- 需要严格权限控制的生产操作凭据。

## Skill 与 Context Files 的区别

| 内容 | Skill | Context File |
| --- | --- | --- |
| 作用范围 | 某类任务 | 某个项目/目录 |
| 加载方式 | 按需触发或手动加载 | 进入项目时自动扫描 |
| 典型文件 | `SKILL.md` | `.hermes.md`、`AGENTS.md` |
| 内容类型 | 流程、脚本、参考资料 | 项目规则、构建命令、约定 |
| 复用性 | 高，可跨项目 | 通常项目内有效 |

实践建议：

- 项目固定规则写 `.hermes.md`。
- 跨项目流程写 Skill。
- 团队级规范可以两者结合：项目文件指向某个 Skill。

## Skill 与 MCP 的区别

Skill 是“如何做”的说明，MCP 是“能调用什么”的工具。

例如 GitHub PR 工作：

- Skill：规定 PR 描述结构、审查流程、风险分类。
- MCP：提供 `list_pull_requests`、`get_issue`、`create_comment` 等工具。

组合后提示：

```text
请使用 github-pr-workflow 技能，并通过 GitHub MCP 获取 PR #123 的上下文，生成审查意见。
```

## 编写高质量 Skill 的检查清单

- 触发条件明确。
- 工作流分步骤。
- 输出格式清楚。
- 权限边界清楚。
- 大资料拆到 `references/`。
- 可重复动作写脚本。
- 示例命令可复制。
- 不包含密钥。
- 不把所有任务都声明为适用。

