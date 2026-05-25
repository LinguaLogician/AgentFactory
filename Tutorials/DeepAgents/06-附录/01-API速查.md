# 01. API 速查

本附录汇总教程中最常用的 DeepAgents 写法。完整 API 请以当前安装版本和官方文档为准。

上一章：[生产化与最佳实践](../05-生产化与最佳实践/01-部署架构与运行配置.md)  
下一节：[02-代码片段索引](./02-代码片段索引.md)

## 创建 Agent

```python
from deepagents import create_deep_agent

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    tools=[...],
    system_prompt="...",
)
```

## 调用

```python
result = agent.invoke(
    {"messages": [{"role": "user", "content": "你的任务"}]}
)
```

## 异步调用

```python
result = await agent.ainvoke(
    {"messages": [{"role": "user", "content": "你的任务"}]}
)
```

## 流式

```python
for update in agent.stream(
    {"messages": [{"role": "user", "content": "你的任务"}]},
    stream_mode="updates",
):
    print(update)
```

## 事件流

```python
async for event in agent.astream_events(
    {"messages": [{"role": "user", "content": "你的任务"}]},
    version="v2",
):
    print(event["event"], event.get("name"))
```

## 文件权限

```python
from deepagents.middleware.filesystem import FilesystemPermission

permissions = [
    FilesystemPermission(path="/inputs/**", access="read"),
    FilesystemPermission(path="/notes/**", access="read_write"),
    FilesystemPermission(path="/secrets/**", access="forbidden"),
]
```

## Backend

```python
from deepagents.backends import FilesystemBackend

backend = FilesystemBackend(root_dir="./agent-workspace")

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    backend=backend,
)
```

## 子 Agent

```python
subagent = {
    "name": "researcher",
    "description": "检索资料并返回带来源事实。",
    "system_prompt": "你只做资料整理，不做最终决策。",
    "tools": [search_docs],
    "model": "openai:gpt-4o-mini",
}

agent = create_deep_agent(
    model="openai:gpt-4o",
    subagents=[subagent],
)
```

## HITL

```python
from langgraph.checkpoint.memory import MemorySaver

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    tools=[send_email],
    interrupt_on={"send_email": True},
    checkpointer=MemorySaver(),
)
```

## 结构化输出

```python
from pydantic import BaseModel


class Report(BaseModel):
    summary: str
    risks: list[str]
    next_steps: list[str]


agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    response_format=Report,
)
```

## 运行上下文

```python
from dataclasses import dataclass


@dataclass
class RunContext:
    user_id: str
    tenant_id: str


agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    context_schema=RunContext,
)
```

