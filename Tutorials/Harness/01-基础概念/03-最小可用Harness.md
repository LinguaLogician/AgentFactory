# 03-最小可用 Harness

## 最小组成

一个最小可用 Harness 不需要一开始就包含长期记忆、多 Agent 或复杂评测。它至少要有五个部件：

1. 模型适配器：统一调用模型。
2. 消息状态：保存对话和工具结果。
3. 工具注册表：告诉模型可用工具。
4. 执行循环：根据模型输出调用工具或结束。
5. 终止条件：避免无限循环。

## 最小循环

```text
初始化消息
  ↓
调用模型
  ↓
模型是否请求工具？
  ├─ 是：执行工具 → 写入工具结果 → 回到模型
  └─ 否：返回最终答案
```

用伪代码表示：

```python
def run(goal: str):
    messages = [{"role": "user", "content": goal}]

    for step in range(MAX_STEPS):
        response = model.complete(messages, tools=tool_registry.schemas())

        if response.final_text:
            return response.final_text

        for call in response.tool_calls:
            result = tool_registry.execute(call.name, call.arguments)
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": result,
            })

    raise RuntimeError("Agent 超过最大步数，已停止")
```

## 最小状态模型

最小 Harness 的状态可以先定义为：

```python
from dataclasses import dataclass, field

@dataclass
class HarnessState:
    session_id: str
    messages: list[dict] = field(default_factory=list)
    tool_call_count: int = 0
    total_tokens: int = 0
    stopped_reason: str | None = None
```

状态的作用：

- 让模型看到历史上下文。
- 让系统知道执行进度。
- 让错误恢复和调试成为可能。
- 为日志和评测提供数据。

## 最小工具定义

工具要有三类信息：

- 名称：模型选择工具时使用。
- 描述：模型判断何时使用。
- 参数 Schema：模型知道如何传参，系统知道如何校验。

```python
from dataclasses import dataclass
from typing import Callable, Any

@dataclass
class Tool:
    name: str
    description: str
    schema: dict
    handler: Callable[..., Any]

def get_time(zone: str = "Asia/Shanghai") -> str:
    return f"当前时区是 {zone}，这里返回示例时间"

time_tool = Tool(
    name="get_time",
    description="查询指定时区的当前时间",
    schema={
        "type": "object",
        "properties": {
            "zone": {"type": "string", "description": "IANA 时区名称"}
        },
        "required": ["zone"],
    },
    handler=get_time,
)
```

## 最小安全边界

即使是最小 Harness，也应该有基本安全边界：

```python
MAX_STEPS = 12
MAX_TOOL_CALLS = 20
MAX_TOOL_OUTPUT_CHARS = 8000

BLOCKED_TOOLS = {"delete_file", "transfer_money", "send_email"}
```

工具执行前做检查：

```python
def execute_tool(tool_name: str, arguments: dict):
    if tool_name in BLOCKED_TOOLS:
        raise PermissionError(f"工具 {tool_name} 被禁用")

    if state.tool_call_count >= MAX_TOOL_CALLS:
        raise RuntimeError("工具调用次数超过限制")

    result = registry.execute(tool_name, arguments)
    return str(result)[:MAX_TOOL_OUTPUT_CHARS]
```

## 最小观测能力

不要等上线后才补日志。最小 Harness 也应该记录：

- 每次模型调用的输入摘要。
- 模型返回的工具调用。
- 每次工具调用的参数、耗时、结果摘要。
- 错误类型。
- 停止原因。

```python
def log_event(event_type: str, **data):
    print({
        "event": event_type,
        "session_id": state.session_id,
        **data,
    })
```

## 最小完成定义

Agent 的完成不应该只由模型说了算。至少要满足：

- 没有待执行工具调用。
- 输出符合预期格式。
- 没有超过错误阈值。
- 必要的检查已经完成。

```python
def is_done(response) -> bool:
    return bool(response.final_text) and not response.tool_calls
```

更严格的场景可以加入：

- 测试通过。
- 审批通过。
- 引用来源齐全。
- 变更文件数量在预期范围内。

## 最小 Harness 的局限

最小 Harness 可以让你跑通 Agent，但还不够生产化：

- 缺少上下文压缩，长任务容易超窗口。
- 缺少细粒度权限，不适合危险动作。
- 缺少评测，不知道质量是否变好。
- 缺少分布式运行，不适合大量并发。
- 缺少持久化，进程重启后状态丢失。

下一步可以进入 [核心架构](../02-核心架构/README.md)，逐个补齐这些能力。

下一篇：[04-Harness 与主流实现](./04-Harness与主流实现.md)
