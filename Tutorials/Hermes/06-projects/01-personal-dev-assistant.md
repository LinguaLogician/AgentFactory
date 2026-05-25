# 06.01 项目：个人开发助手

[返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：团队运维机器人](02-team-ops-bot.md)

本项目把 Hermes 配成个人开发助手，用于代码库理解、bug 修复、测试、PR 描述和开发笔记。

## 项目目标

完成后你将拥有：

- 一个面向开发任务的 Hermes profile。
- 一个项目级 `.hermes.md`。
- 一个 PR 工作流 Skill。
- 一套安全的代码修改提示模板。
- 一组常用验证命令。

## 推荐目录

```text
~/workspace/my-project/
├── .hermes.md
├── src/
├── tests/
└── README.md

~/.hermes-dev/
├── config.yaml
├── .env
└── skills/
    └── pr-workflow/
        └── SKILL.md
```

使用独立 profile：

```bash
export HERMES_HOME="$HOME/.hermes-dev"
hermes model
```

## 配置 Hermes

`~/.hermes-dev/config.yaml`：

```yaml
model:
  provider: openrouter
  default: openrouter/anthropic/claude-sonnet-4.6
  context_length: 200000

terminal:
  backend: local
  timeout_seconds: 180
  shell_init_files:
    - ~/.bashrc
    - ~/.zshrc

tools:
  enabled_toolsets:
    - file
    - terminal
    - web
    - memory

security:
  require_approval_for_dangerous_commands: true
  command_allowlist:
    - git status
    - git diff
    - pytest
    - npm test
    - pnpm test
    - pnpm lint
```

个人本机可以用 `local` 后端，但如果项目复杂或命令风险高，改成 Docker。

## 项目上下文文件

在项目根目录创建 `.hermes.md`：

```markdown
# Hermes Project Rules

## Project Commands

- Install dependencies: `pnpm install`
- Run tests: `pnpm test`
- Run lint: `pnpm lint`
- Typecheck: `pnpm typecheck`

## Code Style

- Use TypeScript strict mode.
- Prefer existing utilities before adding new dependencies.
- Keep changes minimal and localized.

## Safety

- Do not run `git reset --hard`, `git clean`, or `git push` unless explicitly requested.
- Do not edit lockfiles unless dependency changes require it.
- Do not modify files under `src/generated/`.
- Before modifying files, summarize the plan and expected files.

## Final Response

When completing a code task, report:
- Files changed
- Behavior changed
- Tests run
- Remaining risks
```

## PR Workflow Skill

目录：

```bash
mkdir -p ~/.hermes-dev/skills/pr-workflow
```

`~/.hermes-dev/skills/pr-workflow/SKILL.md`：

```markdown
# PR Workflow

Use this skill when the user asks to prepare a pull request, review a diff,
summarize code changes, or write release notes from git changes.

## Workflow

1. Inspect `git status`.
2. Inspect `git diff --stat` and the relevant diff.
3. Identify behavior changes.
4. Identify tests run or tests missing.
5. Produce a PR description in Chinese.

## Output Format

## Summary

- ...

## Changes

- ...

## Tests

- ...

## Risks

- ...

## Rollback

- ...

## Safety

- Do not push.
- Do not create branches.
- Do not modify files unless the user explicitly asks.
```

启动：

```bash
HERMES_HOME="$HOME/.hermes-dev" hermes -s pr-workflow
```

## 工作流一：理解代码库

提示：

```text
请只读理解当前项目。

目标：
- 找出项目入口。
- 找出主要模块。
- 找出测试和构建命令。
- 总结开发者需要知道的 10 件事。

约束：
- 不要修改文件。
- 不要安装依赖。
- 运行命令前先说明目的。
```

预期输出：

- 项目类型。
- 入口文件。
- 关键目录。
- 运行命令。
- 风险点。

## 工作流二：修复 bug

提示：

```text
请修复登录失败时错误消息不显示的问题。

流程：
1. 先只读定位相关文件。
2. 列出计划修改文件。
3. 等我确认后再修改。
4. 做最小修改。
5. 运行相关测试。

约束：
- 不要重构表单组件。
- 不要修改样式系统。
```

确认后：

```text
确认。请只修改你列出的文件，并运行最小测试。
```

最终要求：

```text
请总结改动、测试结果和剩余风险。
```

## 工作流三：测试失败排查

提示：

```text
请排查当前测试失败。

可以运行：
- pnpm test
- pnpm test <specific>
- pnpm lint <file>

不能运行：
- pnpm install
- git reset
- 删除文件

请先运行最小必要命令，定位根因后给出修复方案。
```

如果测试慢：

```text
不要运行全量测试。先根据失败输出运行单个测试文件。
```

## 工作流四：只读代码审查

提示：

```text
请对 @git:diff 做只读代码审查。

重点：
- 行为回归
- 安全风险
- 边界条件
- 缺失测试

输出：
- Findings 优先，按严重程度排序。
- 每条 finding 引用文件路径。
- 没有问题就明确说没有。

不要修改文件。
```

## 工作流五：生成 PR 描述

```bash
HERMES_HOME="$HOME/.hermes-dev" hermes -s pr-workflow
```

提示：

```text
请使用 pr-workflow 技能，根据当前 git diff 生成中文 PR 描述。
不要修改文件，不要推送。
```

## 验收标准

项目完成后，你应该能：

- 在任意代码仓库运行 Hermes。
- 让它先只读分析再改文件。
- 让它自动运行相关测试。
- 避免覆盖已有用户修改。
- 生成 PR 描述和测试摘要。

## 扩展方向

- 增加 `release-checklist` Skill。
- 接入 GitHub MCP。
- 把终端后端切到 Docker。
- 创建每周代码仓库摘要 Cron。
- 用 Gateway 在手机上触发只读任务。

