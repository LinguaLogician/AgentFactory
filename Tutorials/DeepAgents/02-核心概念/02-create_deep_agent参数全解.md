# 02. `create_deep_agent` 参数全解

`create_deep_agent` 是 Python 版 DeepAgents SDK 的核心入口。它接收模型、工具、提示词、子 Agent、backend、权限、记忆、skills 和运行时配置，返回一个可调用的 LangGraph 编译图。

上一节：[01-框架定位与整体架构](./01-框架定位与整体架构.md)  
下一节：[03-规划工具与虚拟文件系统](./03-规划工具与虚拟文件系统.md)

## 常用签名概览

不同版本的完整签名可能略有变化，但核心形态如下：

```python
from deepagents import create_deep_agent

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    tools=[...],
    system_prompt="...",
    middleware=[...],
    subagents=[...],
    skills=[...],
    memory=[...],
    permissions=[...],
    backend=None,
    interrupt_on=None,
    response_format=None,
    context_schema=None,
    checkpointer=None,
    store=None,
    debug=False,
    name="main-agent",
)
```

最常用的四个参数是 `model`、`tools`、`system_prompt`、`backend`。复杂应用会逐步加入 `subagents`、`interrupt_on`、`checkpointer`、`store`、`skills`、`memory` 和 `permissions`。

## `model`

指定 Agent 使用的聊天模型。可以传：

- `provider:model` 字符串，例如 `openai:gpt-4o-mini`。
- 已初始化的 LangChain ChatModel 实例。
- 通过 `init_chat_model` 构造的模型。

```python
from langchain.chat_models import init_chat_model
from deepagents import create_deep_agent

model = init_chat_model(
    model="openai:gpt-4o-mini",
    temperature=0,
    timeout=60,
)

agent = create_deep_agent(model=model)
```

选择模型时重点看：

- 是否支持工具调用。
- 上下文窗口是否足够。
- 推理质量是否适合规划和多步任务。
- 延迟和成本是否能接受。
- Provider 是否支持你需要的结构化输出、缓存或多模态能力。

## `tools`

传入自定义工具。工具可以是：

- 普通 Python 函数。
- 使用 LangChain `@tool` 装饰的工具。
- 兼容 LangChain 工具协议的对象或字典。

```python
def lookup_order(order_id: str) -> dict:
    """Look up order status by order ID."""
    return {"order_id": order_id, "status": "shipped"}


agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    tools=[lookup_order],
)
```

工具设计详见 [工具设计模式](./03-规划工具与虚拟文件系统.md#自定义工具设计)。

## `system_prompt`

自定义系统提示词会放在 DeepAgents 内置提示词之前。它应描述你的业务角色和约束，而不是复制框架内置提示词。

```python
system_prompt = """
你是发布经理助理。你要检查发布风险，输出 go/no-go 建议。
必须引用输入证据，不确定时明确写出需要人工确认的问题。
"""

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    system_prompt=system_prompt,
)
```

建议包含：

- 角色和目标。
- 使用工具的时机。
- 文件写入规则。
- 子 Agent 委派规则。
- 输出格式。
- 安全边界和拒绝策略。

## `middleware`

自定义中间件可以扩展或包装 Agent 行为，例如动态模型选择、工具调用审计、PII 过滤、限流、重试、错误改写。

```python
from typing import Callable
from langchain.agents.middleware import ModelRequest, ModelResponse, wrap_model_call
from langchain.chat_models import init_chat_model


@wrap_model_call
def route_model(request: ModelRequest, handler: Callable[[ModelRequest], ModelResponse]):
    user_tier = getattr(request.runtime.context, "tier", "standard")
    model_name = "openai:gpt-4o" if user_tier == "premium" else "openai:gpt-4o-mini"
    return handler(request.override(model=init_chat_model(model_name)))
```

```python
agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    middleware=[route_model],
    context_schema=RunContext,
)
```

## `subagents`

定义专门子 Agent，让主 Agent 通过 `task` 工具委派工作。

```python
researcher = {
    "name": "researcher",
    "description": "检索并总结外部资料，返回带来源的简明结论。",
    "system_prompt": "你是严谨的研究员。只返回结论、证据和不确定性。",
    "tools": [web_search],
    "model": "openai:gpt-4o-mini",
}

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    subagents=[researcher],
)
```

详见 [子Agent设计](./05-子Agent设计.md)。

## `skills`

Skills 是可复用能力包，通常由 `SKILL.md` 加脚本、参考资料、模板组成。传入的是 skill 源路径列表：

```python
agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    skills=["/skills/research/", "/skills/reporting/"],
)
```

详见 [记忆与Skills](../03-能力专题/04-记忆与Skills.md)。

## `memory`

`memory` 用于加载持久说明或记忆文件，通常是 `AGENTS.md` 风格内容。它适合保存会长期影响 Agent 行为的信息，例如用户偏好、团队规范、产品事实。

```python
agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    memory=["/memories/user-profile.md"],
)
```

长期记忆通常需要配合 backend 和 store 规划路径，详见 [Backends与数据存放](../03-能力专题/02-Backends与数据存放.md)。

## `permissions`

声明文件系统权限规则，用于约束内置文件工具能读写哪些路径。权限规则主要在工具层生效，不能替代真正的沙箱或操作系统隔离。

```python
from deepagents.middleware.filesystem import FilesystemPermission

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    permissions=[
        FilesystemPermission(path="/workspace/**", access="read_write"),
        FilesystemPermission(path="/secrets/**", access="forbidden"),
    ],
)
```

安全设计见 [权限与安全边界](../03-能力专题/03-权限与安全边界.md)。

## `backend`

控制虚拟文件系统的数据存放和执行能力。常见 backend：

- `StateBackend`：默认，文件存在当前图状态中，适合测试和短会话。
- `FilesystemBackend`：读写本地磁盘，适合本地开发和受控工作区。
- `StoreBackend`：写入 LangGraph Store，适合跨线程长期保存。
- `ContextHubBackend`：连接 LangChain Context Hub，用于上下文和知识资源管理。
- `CompositeBackend`：不同路径路由到不同 backend。
- `LocalShellBackend`：以本地 shell 为 backend，提供真实文件系统和 `execute`，只适合受控开发环境。
- Sandbox backend：通过沙箱提供隔离文件系统和 `execute` 执行能力。

详见 [Backends与数据存放](../03-能力专题/02-Backends与数据存放.md)。

## `interrupt_on`

配置哪些工具调用需要人工审批。常用于写文件、发邮件、提交 PR、执行命令、浏览器点击、支付或任何不可逆操作。

```python
from langgraph.checkpoint.memory import MemorySaver

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    tools=[send_email],
    interrupt_on={
        "send_email": True,
        "edit_file": True,
    },
    checkpointer=MemorySaver(),
)
```

HITL 需要 checkpointer，因为运行会暂停并在审批后恢复。详见 [HITL人工审批](../03-能力专题/05-HITL人工审批.md)。

## `response_format`

要求 Agent 最终输出结构化结果。适合 API 后端和自动化流程。

```python
from pydantic import BaseModel, Field


class RiskReport(BaseModel):
    summary: str
    risk_level: str = Field(description="low, medium or high")
    evidence: list[str]
    next_steps: list[str]


agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    response_format=RiskReport,
)
```

## `context_schema`

定义每次调用传入的运行上下文。上下文适合放用户 ID、租户 ID、权限等级、请求来源、模型选择等不应该写死在系统提示词里的信息。

```python
from dataclasses import dataclass


@dataclass
class RunContext:
    user_id: str
    tenant_id: str
    tier: str = "standard"


agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    context_schema=RunContext,
)

agent.invoke(
    {"messages": [{"role": "user", "content": "分析我的账户风险"}]},
    context=RunContext(user_id="u_123", tenant_id="t_acme"),
)
```

## `checkpointer` 与 `store`

- `checkpointer`：保存线程内状态，用于多轮会话、恢复、中断、HITL。
- `store`：保存跨线程数据，用于长期记忆、共享文件、用户偏好。

开发用内存实现，生产用持久实现。

```python
from langgraph.checkpoint.memory import MemorySaver
from langgraph.store.memory import InMemoryStore

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    checkpointer=MemorySaver(),
    store=InMemoryStore(),
)
```

## `debug` 与 `name`

`debug=True` 适合开发阶段观察内部过程。`name` 用于标识主 Agent，流式和追踪中能更容易区分主 Agent 与子 Agent。

```python
agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    name="release-readiness-agent",
    debug=True,
)
```

## 参数选择速记

| 需求 | 优先参数 |
| --- | --- |
| 换模型 | `model` |
| 接业务 API | `tools` |
| 约束行为和输出 | `system_prompt` |
| 长任务中间产物 | `backend` |
| 专门化分工 | `subagents` |
| 跨会话记忆 | `memory`、`store`、`backend` |
| 可复用工作流知识 | `skills` |
| 危险动作审批 | `interrupt_on`、`checkpointer` |
| 多租户运行数据 | `context_schema` |
| API 需要 JSON | `response_format` |
| 生产恢复 | `checkpointer` |
