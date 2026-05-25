# 01 权限、后端、记忆与 Skills

本章介绍 DeepAgents 的进阶能力，以及它们在生产环境中的作用。当前仓库主要使用了 `create_deep_agent`、工具、子 Agent、虚拟文件、流式和人类审核。本章中的部分能力属于可选扩展，落地前应以当前安装的 `deepagents` 版本和官方文档为准。

## 1. 权限控制

生产环境中，Agent 不应该拥有无限制工具权限。权限控制要回答三个问题：

- 谁可以调用工具。
- 哪些工具需要人工审核。
- 工具参数是否符合安全策略。

当前项目已经做了两层控制：

```python
subagents=[
    {
        "name": "signal-investigator",
        "tools": [
            get_github_platform_status,
            search_github_issues,
            get_recent_github_commits,
        ],
    },
    {
        "name": "action-writer",
        "tools": [create_github_issue, send_slack_notice],
    },
]
```

以及：

```python
interrupt_on={
    "create_github_issue": {
        "allowed_decisions": ["approve", "edit", "reject"],
    },
    "send_slack_notice": {
        "allowed_decisions": ["approve", "edit", "reject"],
    },
}
```

这是非常好的基础：子 Agent 最小权限，写工具人工审核。

## 2. 工具参数校验

人工审核不等于完全安全。写工具内部仍应校验参数：

```python
@tool
def create_github_issue(title: str, body: str, labels: list[str] | None = None) -> str:
    if len(title.strip()) < 8:
        raise RuntimeError("Issue title is too short.")
    if len(body.strip()) < 30:
        raise RuntimeError("Issue body is too short.")
    if labels and len(labels) > 5:
        raise RuntimeError("Too many labels.")
    ...
```

对于生产环境，建议加入：

- 目标仓库白名单。
- label 白名单。
- body 长度限制。
- 禁止泄露 token、邮箱、客户名等敏感信息。
- 对 Slack channel 或 webhook 的环境隔离。

## 3. 后端持久化

当前项目使用：

```python
from langgraph.checkpoint.memory import MemorySaver

checkpointer=MemorySaver()
```

内存 checkpointer 适合演示，但不适合生产：

- 进程重启后状态丢失。
- 多实例部署时无法共享状态。
- 审计和追踪困难。

生产环境应考虑持久化：

```python
# 伪代码，具体实现以你的 LangGraph checkpointer 后端为准
checkpointer = PostgresSaver.from_conn_string(os.environ["POSTGRES_URL"])

agent = create_deep_agent(
    model=settings.agent_model,
    system_prompt=SYSTEM_PROMPT,
    tools=[...],
    interrupt_on={...},
    checkpointer=checkpointer,
)
```

## 4. thread_id 设计

`thread_id` 不应随意生成后就丢弃。生产环境可以使用业务 ID：

```python
config = {
    "configurable": {
        "thread_id": f"incident-review:{incident_id}"
    }
}
```

好处：

- 可恢复同一次审核。
- 可关联业务记录。
- 可在日志和审计系统中查询。

不要把用户输入的任意字符串直接拼入 `thread_id`，应先清洗或使用数据库 ID。

## 5. 记忆能力

DeepAgents 可以与更长期的记忆机制配合。典型用途：

- 记住团队发布标准。
- 记住仓库风险偏好。
- 记住常用检查清单。
- 记住客户现场限制。

一个简单做法是把团队规则作为文件或配置注入 prompt：

```python
def build_release_prompt(repo: str, package_name: str | None, topic: str, days: int) -> str:
    policy = load_release_policy()
    return f"""
Team release policy:
{policy}

Assess release readiness for:
- GitHub repository: {repo}
- Topic: {topic}
...
""".strip()
```

更高级的做法是接入长期记忆存储，在 Agent 开始前检索相关规则，再把结果放入 prompt 或上下文。

## 6. Skills

Skills 可以理解为可复用的能力说明和资源包。适合沉淀：

- 固定操作流程。
- 团队规范。
- 常用代码模板。
- 特定领域的分析手册。

在 DeepAgents 项目中，你可以把“发布准备度分析规范”做成 Skill，然后在系统提示词中要求 Agent 使用该 Skill 的步骤。一个简化的 Skill 内容可能是：

```markdown
# Release Readiness Skill

Use this checklist:
1. Check repository metadata.
2. Check latest release.
3. Check recent commits.
4. Check open blocker issues.
5. Check package registry freshness.
6. Check external incident or ecosystem signals.
7. Produce go/no-go verdict with evidence.
```

如果框架版本支持直接加载 Skills，可以使用官方推荐方式接入；如果暂时不接入框架，也可以把 Skill 文件作为 prompt 片段读取。

## 7. 后端文件系统

默认虚拟文件系统通常存在于 Agent 状态中。生产中你可能希望：

- 把虚拟文件持久化。
- 将中间文件展示给审核者。
- 允许人工补充文件后恢复执行。
- 将最终文件归档。

设计方式：

```text
Agent virtual files
  -> checkpoint state
  -> backend store
  -> review UI
  -> audit archive
```

关键原则：虚拟文件是执行状态的一部分，不能只把最终答案存起来。

## 8. 生产架构建议

```text
Web/API
  -> 创建任务，分配 thread_id
  -> 调用 DeepAgent
  -> 流式推送事件
  -> 遇到 interrupt 进入审核队列
  -> 用户 approve/edit/reject
  -> 使用同一 thread_id 恢复
  -> 保存最终答案、虚拟文件、工具调用日志
```

核心工程要求：

- 持久化 checkpoint。
- 工具调用日志。
- 人工审核审计。
- 细粒度权限。
- 配置隔离。
- 模型和工具超时。
- 错误重试策略。

## 9. 本仓库可以如何演进

短期改造：

- 为写工具增加参数校验。
- 为 `resolve_interrupts()` 增加更友好的编辑提示。
- 打印虚拟文件内容的调试开关。

中期改造：

- 接入持久化 checkpointer。
- 增加结构化日志。
- 为工具添加单元测试。
- 增加 Web 流式界面。

长期改造：

- 加入团队发布政策 Skill。
- 加入长期记忆。
- 引入权限策略层。
- 把任务执行记录接入审计系统。

