# 01-Python 最小 Harness

本篇实现一个完整但轻量的 Harness。它支持：

- 模型适配接口。
- FakeModel 测试模型。
- 工具注册。
- 工具调用循环。
- 最大步数限制。
- 结构化结果。

## 数据结构

```python
from dataclasses import dataclass, field
from typing import Any, Callable
from uuid import uuid4

@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]

@dataclass
class ModelResponse:
    text: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    usage: dict[str, int] = field(default_factory=dict)

@dataclass
class RunResult:
    run_id: str
    final_text: str
    tool_call_count: int
    stopped_reason: str
    messages: list[dict[str, Any]]
```

## 模型接口

```python
class ModelAdapter:
    def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> ModelResponse:
        raise NotImplementedError
```

测试模型：

```python
class FakeModel(ModelAdapter):
    def __init__(self, responses: list[ModelResponse]):
        self.responses = responses
        self.index = 0

    def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> ModelResponse:
        if self.index >= len(self.responses):
            return ModelResponse(text="没有更多预设响应")

        response = self.responses[self.index]
        self.index += 1
        return response
```

## 工具定义

```python
@dataclass
class Tool:
    name: str
    description: str
    schema: dict[str, Any]
    handler: Callable[..., Any]

class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool):
        if tool.name in self._tools:
            raise ValueError(f"重复工具名：{tool.name}")
        self._tools[tool.name] = tool

    def schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.schema,
            }
            for tool in self._tools.values()
        ]

    def execute(self, name: str, arguments: dict[str, Any]) -> Any:
        if name not in self._tools:
            raise KeyError(f"未知工具：{name}")
        return self._tools[name].handler(**arguments)
```

## Harness Runtime

```python
class Harness:
    def __init__(self, model: ModelAdapter, tools: list[Tool] | None = None, max_steps: int = 8):
        self.model = model
        self.registry = ToolRegistry()
        self.max_steps = max_steps

        for tool in tools or []:
            self.registry.register(tool)

    def run(self, goal: str) -> RunResult:
        run_id = f"run_{uuid4().hex[:8]}"
        messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": "你是受 Harness 管理的 Agent。需要时调用工具，完成后给出最终回答。",
            },
            {"role": "user", "content": goal},
        ]
        tool_call_count = 0

        for step in range(self.max_steps):
            response = self.model.complete(messages, tools=self.registry.schemas())

            if response.tool_calls:
                messages.append({
                    "role": "assistant",
                    "content": response.text or "",
                    "tool_calls": [call.__dict__ for call in response.tool_calls],
                })

                for call in response.tool_calls:
                    result = self.registry.execute(call.name, call.arguments)
                    tool_call_count += 1
                    messages.append({
                        "role": "tool",
                        "tool_call_id": call.id,
                        "name": call.name,
                        "content": str(result),
                    })
                continue

            final_text = response.text or ""
            messages.append({"role": "assistant", "content": final_text})
            return RunResult(
                run_id=run_id,
                final_text=final_text,
                tool_call_count=tool_call_count,
                stopped_reason="completed",
                messages=messages,
            )

        return RunResult(
            run_id=run_id,
            final_text="任务未完成：超过最大步数。",
            tool_call_count=tool_call_count,
            stopped_reason="max_steps",
            messages=messages,
        )
```

## 示例工具

```python
def calculator(expression: str) -> str:
    allowed = set("0123456789+-*/(). ")
    if not set(expression) <= allowed:
        raise ValueError("表达式包含不允许的字符")
    return str(eval(expression, {"__builtins__": {}}, {}))

calculator_tool = Tool(
    name="calculator",
    description="计算简单数学表达式，只支持数字和 + - * / 括号。",
    schema={
        "type": "object",
        "properties": {
            "expression": {"type": "string", "description": "要计算的表达式"}
        },
        "required": ["expression"],
    },
    handler=calculator,
)
```

## 运行示例

```python
model = FakeModel([
    ModelResponse(tool_calls=[
        ToolCall(id="call_1", name="calculator", arguments={"expression": "12 * 8 + 4"})
    ]),
    ModelResponse(text="计算结果是 100。"),
])

harness = Harness(model=model, tools=[calculator_tool])
result = harness.run("计算 12 * 8 + 4")

print(result.final_text)
print(result.tool_call_count)
```

输出：

```text
计算结果是 100。
1
```

## 这个最小版本缺少什么

这个版本能说明核心循环，但还不够真实：

- 没有 JSON Schema 完整校验。
- 工具错误会直接中断。
- 没有日志和 Trace。
- 没有权限策略。
- 没有上下文压缩。
- 没有持久化。
- 没有流式输出。
- 没有真实模型适配器。

后续章节会逐步补齐。

下一篇：[02-工具注册与 Schema](./02-工具注册与Schema.md)
