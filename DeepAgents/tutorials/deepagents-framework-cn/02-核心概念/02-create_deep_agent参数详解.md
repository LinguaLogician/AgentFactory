# 02 create_deep_agent 参数详解

`create_deep_agent` 是本项目创建 Agent 的核心入口。它来自：

```python
from deepagents import create_deep_agent
```

本仓库三个 Agent 都通过它创建：

```text
agents/release_readiness.py
agents/field_operations.py
agents/human_review.py
```

## 1. 最常用参数

### model

指定模型：

```python
create_deep_agent(
    model="openai:gpt-5.4",
    system_prompt="你是一个发布分析助手。",
)
```

本仓库使用配置对象传入：

```python
active_settings = settings or load_settings()

return create_deep_agent(
    model=active_settings.agent_model,
    system_prompt=SYSTEM_PROMPT,
)
```

优点是所有场景共享 `.env` 配置，切换模型时不用改业务代码。

### system_prompt

系统提示词决定主 Agent 的行为边界。好的 DeepAgents 提示词通常包含：

- 角色：你是谁。
- 证据原则：必须使用工具结果，不得编造。
- 过程要求：保存中间文件、先调查再综合。
- 最终输出格式：结论、证据、风险、建议。

示例：

```python
SYSTEM_PROMPT = """
You are a senior release readiness analyst for engineering leadership.

Use real tool results only. Do not invent metrics, incidents, package versions, or news.
Break the work into investigation notes, repository findings, ecosystem signals, and a final risk brief.
Write useful intermediate notes to the virtual file system before the final answer.
""".strip()
```

### tools

传入业务工具：

```python
tools=[
    get_github_repository,
    get_github_releases,
    get_recent_github_commits,
    search_github_issues,
]
```

工具会和 DeepAgents 的内置工具一起可用。内置工具负责规划、文件和委派，业务工具负责访问外部系统。

### subagents

传入子 Agent 配置：

```python
subagents=[
    {
        "name": "repository-analyst",
        "description": "Investigates repository health, recent commits, releases, and issue signals.",
        "system_prompt": (
            "Analyze only repository evidence. "
            "Save concise findings to repo_findings.md."
        ),
        "tools": [
            get_github_repository,
            get_github_releases,
            get_recent_github_commits,
            search_github_issues,
        ],
    }
]
```

字段含义：

- `name`：子 Agent 的稳定名字，建议使用短横线命名。
- `description`：告诉主 Agent 什么时候该委派给它。
- `system_prompt`：定义子 Agent 的职责和边界。
- `tools`：可选。不给时通常继承或只使用默认能力，具体以框架版本为准。

### interrupt_on

用于人类审核：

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

当 Agent 准备调用这些工具时，会先产生 interrupt。调用方必须恢复执行。

### checkpointer

中断恢复需要可恢复的状态。当前项目使用 LangGraph 的内存 checkpoint：

```python
from langgraph.checkpoint.memory import MemorySaver

create_deep_agent(
    model=active_settings.agent_model,
    system_prompt=SYSTEM_PROMPT,
    tools=[...],
    interrupt_on={...},
    checkpointer=MemorySaver(),
)
```

生产环境建议替换为持久化 checkpointer，避免进程退出后状态丢失。

## 2. 当前项目中的完整例子

发布准备度 Agent：

```python
def build_release_readiness_agent(settings: RuntimeSettings | None = None):
    active_settings = settings or load_settings()
    return create_deep_agent(
        model=active_settings.agent_model,
        system_prompt=SYSTEM_PROMPT,
        tools=[
            get_github_repository,
            get_github_releases,
            get_recent_github_commits,
            search_github_issues,
            get_pypi_package,
            get_npm_package,
            search_gdelt_news,
        ],
        subagents=[...],
    )
```

这个例子展示了三件事：

1. 配置从 `RuntimeSettings` 来。
2. 主 Agent 拥有完整工具集。
3. 子 Agent 根据职责拿到更窄的工具集。

## 3. invoke 输入格式

本仓库调用 Agent 时使用：

```python
result = agent.invoke(
    {"messages": [{"role": "user", "content": prompt}]},
    version="v2",
)
```

这是一种消息状态输入。`messages` 是对话历史，最后一条通常是用户任务。

带人类审核时还需要 config：

```python
config = {"configurable": {"thread_id": f"incident-{uuid4()}"}}

result = agent.invoke(
    {"messages": [{"role": "user", "content": prompt}]},
    config=config,
    version="v2",
)
```

`thread_id` 用于 checkpoint，把一次可恢复任务串起来。

## 4. stream 输入格式

流式运行使用相同 payload：

```python
payload = {"messages": [{"role": "user", "content": prompt}]}

for chunk in agent.stream(
    payload,
    stream_mode="updates",
    subgraphs=True,
    version="v2",
):
    print(chunk)
```

参数说明：

- `stream_mode="updates"`：关注每一步更新。
- `subgraphs=True`：包含子 Agent 的子图事件。
- `version="v2"`：使用当前 LangGraph 事件版本。

## 5. 设计建议

- `model` 从配置读取，不写死在每个案例里。
- `system_prompt` 写清边界，不写成泛泛的“你很聪明”。
- `tools` 按能力分组，读工具和写工具分开。
- `subagents` 的职责要互补，不要多个子 Agent 做同一件事。
- 对外部写操作使用 `interrupt_on`。
- 一旦使用 interrupt，必须配置 checkpointer 和稳定的 `thread_id`。

