# 04. 记忆与 Skills

DeepAgents 把“长期知道什么”和“如何执行某类任务”拆成两类能力：记忆负责保存稳定上下文，Skills 负责封装可复用操作知识、脚本、模板和参考资料。

上一节：[03-权限与安全边界](./03-权限与安全边界.md)  
下一节：[05-HITL人工审批](./05-HITL人工审批.md)

## 记忆与普通对话历史的区别

| 类型 | 生命周期 | 内容示例 |
| --- | --- | --- |
| 对话历史 | 当前 thread | 用户刚刚说了什么，Agent 刚刚做了什么 |
| 虚拟文件 | 当前任务或 backend 决定 | 研究笔记、草稿、报告、临时数据 |
| 长期记忆 | 跨 thread | 用户偏好、团队规则、项目背景 |
| Skill | 跨项目复用 | 操作流程、脚本、模板、领域说明 |

记忆是 Agent “应该长期参考的事实或偏好”。Skills 是 Agent “在某类任务中该如何工作”。

## 记忆适合保存什么

适合：

- 用户偏好：中文回答、报告格式、喜欢表格。
- 团队规范：提交信息格式、发布审批规则。
- 项目事实：服务名、代码目录、关键联系人。
- 业务定义：风险等级含义、客户分层规则。

不适合：

- API Key、密码、token。
- 未验证的网页内容。
- 一次性临时任务资料。
- 过期指标。
- 用户没有授权保存的隐私信息。

## 通过文件路径组织记忆

推荐路径：

```text
/memories/user-preferences.md
/memories/team-guidelines.md
/memories/product-context.md
/memories/lessons-learned.md
```

系统提示词：

```python
system_prompt = """
启动任务时，如果可用，先读取 /memories/user-preferences.md 和 /memories/team-guidelines.md。
不要把临时搜索结果写入 /memories/。
只有用户明确要求保存长期偏好时，才更新 /memories/。
"""
```

配合 `StoreBackend`，这些记忆可以跨线程保存。

## 使用 `memory`

一些 DeepAgents 版本支持直接传入 memory 源。它适合加载稳定文本规则：

```python
agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    memory=["/memories/team-guidelines.md"],
)
```

如果当前版本的 memory API 有变化，可以用 backend 文件和系统提示词达到同样效果：把长期内容放到固定路径，要求 Agent 在任务开始时读取。

## AGENTS.md 风格记忆

`AGENTS.md` 适合保存 Agent 操作规范：

```markdown
# 团队 Agent 规范

## 输出
- 默认使用中文。
- 风险结论必须分为 low、medium、high、critical。

## 发布
- 生产发布需要检查最近 24 小时 incident。
- 涉及数据库 migration 必须标记为 high risk。
```

加载方式可以是 memory 参数、Skill 资源，或 backend 中的固定文件。

## Skills 是什么

Skill 是一个可发现、可加载的能力包。典型结构：

```text
release-readiness-skill/
├── SKILL.md
├── scripts/
│   └── parse_release_notes.py
├── templates/
│   └── release-report.md
└── references/
    └── risk-policy.md
```

`SKILL.md` 描述何时使用、如何使用、有什么限制。脚本和模板是可复用资产。

## 一个 `SKILL.md` 示例

```markdown
# Release Readiness Skill

Use this skill when asked to evaluate whether a software release is ready.

Workflow:
1. Read release notes.
2. Check incidents, failed tests and open blockers.
3. Compare with references/risk-policy.md.
4. Produce a report using templates/release-report.md.

Constraints:
- Do not approve production deployment.
- Mark database migrations as at least medium risk.
```

## 在 DeepAgents 中启用 Skills

```python
agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    skills=[
        "./skills/release-readiness-skill",
        "./skills/customer-support-skill",
    ],
)
```

实际项目建议：

- 一个 skill 只覆盖一类明确任务。
- `SKILL.md` 写触发条件，不写泛泛而谈的能力。
- 大型参考资料放 `references/`，让 Agent 按需读取。
- 脚本放 `scripts/`，避免模型手写复杂解析逻辑。
- 模板放 `templates/`，稳定输出格式。

## Skills 与子 Agent 结合

主 Agent 可以加载通用 skill，子 Agent 加载专门 skill：

```python
release_reviewer = {
    "name": "release-reviewer",
    "description": "评估发布准备度。",
    "system_prompt": "使用 release skill 生成风险结论。",
    "skills": ["./skills/release-readiness-skill"],
    "tools": [get_ci_status, get_incidents],
}

agent = create_deep_agent(
    model="openai:gpt-4o",
    skills=["./skills/common-reporting"],
    subagents=[release_reviewer],
)
```

这样主 Agent 不需要一直加载所有详细规则，专门知识可以按任务下沉到子 Agent。

## 记忆写入审批

长期记忆会影响未来行为，应该比普通临时文件更严格：

```python
agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    interrupt_on={
        "write_file": {
            "allowed_decisions": ["approve", "edit", "reject"],
        }
    },
    system_prompt="写入 /memories/ 前必须说明原因，并等待用户确认。",
)
```

如果当前版本不支持按路径细分审批，就在工具层或应用层拦截 `/memories/` 写入。

## 维护建议

- 定期清理过期记忆。
- 给长期记忆标注来源和日期。
- 不让模型自动保存敏感信息。
- 把团队规范和用户偏好分开。
- Skills 使用版本控制。
- 对 skill 脚本写单元测试。
- 避免一个巨大的“万能 skill”。

