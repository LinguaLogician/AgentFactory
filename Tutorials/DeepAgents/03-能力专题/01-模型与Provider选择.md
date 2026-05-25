# 01. 模型与 Provider 选择

DeepAgents 的能力上限很大程度取决于模型。复杂 Agent 需要模型会规划、会使用工具、能处理长上下文、能遵守结构化输出，并在多轮工具调用后保持目标稳定。

上一章：[核心概念](../02-核心概念/01-框架定位与整体架构.md)  
下一节：[02-Backends与数据存放](./02-Backends与数据存放.md)

## 基本接入方式

最简单写法：

```python
from deepagents import create_deep_agent

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    system_prompt="你是研究助理。",
)
```

显式初始化模型：

```python
from langchain.chat_models import init_chat_model
from deepagents import create_deep_agent

model = init_chat_model(
    "openai:gpt-4o-mini",
    temperature=0,
    max_retries=2,
    timeout=60,
)

agent = create_deep_agent(model=model)
```

## 选择模型的维度

| 维度 | 为什么重要 |
| --- | --- |
| 工具调用能力 | DeepAgents 依赖工具、文件工具和子 Agent 调用 |
| 推理稳定性 | 长任务需要模型持续按计划执行 |
| 上下文窗口 | 影响可容纳的历史、文件摘要和工具结果 |
| 结构化输出 | API 场景需要稳定 JSON 或 Pydantic 结果 |
| 延迟 | 流式体验、后台任务 SLA、用户等待时间 |
| 成本 | 多步 Agent 会产生多次模型调用 |
| Provider 生态 | 是否支持缓存、批量、审计、企业合规 |
| 多模态 | 是否需要读取图片、PDF、截图或音频 |

## 主 Agent 与子 Agent 不必使用同一个模型

常见策略：

- 主 Agent 使用更强模型，负责规划、协调和最终决策。
- 检索子 Agent 使用较便宜模型，负责资料摘要。
- 代码审查子 Agent 使用擅长代码的模型。
- 格式化子 Agent 使用低成本模型，负责改写和结构化。

```python
researcher = {
    "name": "researcher",
    "description": "检索资料并输出带来源摘要。",
    "system_prompt": "只做资料整理。",
    "tools": [search_web],
    "model": "openai:gpt-4o-mini",
}

agent = create_deep_agent(
    model="openai:gpt-4o",
    system_prompt="你是主分析 Agent。复杂检索交给 researcher。",
    subagents=[researcher],
)
```

## 动态模型路由

生产系统经常按用户等级、任务复杂度、预算或风险动态选择模型。可以通过 LangChain middleware 包装模型调用。

```python
from dataclasses import dataclass
from typing import Callable

from langchain.agents.middleware import ModelRequest, ModelResponse, wrap_model_call
from langchain.chat_models import init_chat_model


@dataclass
class RunContext:
    tier: str
    risk: str = "normal"


@wrap_model_call
def choose_model(request: ModelRequest, handler: Callable[[ModelRequest], ModelResponse]):
    ctx = request.runtime.context
    if ctx.risk == "high" or ctx.tier == "enterprise":
        model = init_chat_model("openai:gpt-4o", temperature=0)
    else:
        model = init_chat_model("openai:gpt-4o-mini", temperature=0)
    return handler(request.override(model=model))


agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    middleware=[choose_model],
    context_schema=RunContext,
)
```

## 温度与确定性

复杂业务 Agent 通常建议：

- 风险评估、代码审查、数据分析：`temperature=0` 或接近 0。
- 创意写作、营销文案：可以稍高。
- 多步工具调用：优先稳定，而不是随机性。

```python
model = init_chat_model("openai:gpt-4o-mini", temperature=0)
```

## 结构化输出模型要求

如果使用 `response_format`，模型需要可靠支持结构化输出或 tool calling。

```python
from pydantic import BaseModel


class FinalAnswer(BaseModel):
    summary: str
    risks: list[str]
    next_steps: list[str]


agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    response_format=FinalAnswer,
)
```

测试时不要只看单个样例，要准备边界输入：

- 用户给的信息不足。
- 工具返回错误。
- 子 Agent 给出冲突结论。
- 需要输出空数组。
- 字段内容很长。

## Provider 错误处理

Agent 调用通常包含多次模型请求，任何一次都可能遇到限流、网络错误或上下文超限。建议：

- 设置 `timeout` 和 `max_retries`。
- 对外部工具也设置超时。
- 对可重试错误做指数退避。
- 使用 LangSmith 查看失败节点。
- 在 UI 里展示“正在重试”而不是静默等待。

## 成本控制

可用策略：

- 主 Agent 使用强模型，子 Agent 使用便宜模型。
- 大文本先用工具侧摘要再给模型。
- 使用文件系统保存中间结果，避免重复推理。
- 给子 Agent 明确最大输出长度。
- 用 `interrupt_on` 阻止昂贵或危险工具无限执行。
- 对相同输入的只读工具加缓存。

## 选择建议

开发阶段先选一个稳定、支持工具调用、上下文足够的模型。不要太早做复杂模型路由。等任务链路跑通后，再根据日志里的 token、延迟和失败模式优化模型组合。

