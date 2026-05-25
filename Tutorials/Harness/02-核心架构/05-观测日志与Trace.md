# 05-观测、日志与 Trace

## 为什么观测是核心能力

Agent 的行为不是普通函数调用那么确定。模型输出、工具环境、检索结果、上下文裁剪都会影响结果。没有观测能力，就很难解释失败、比较版本和持续改进。

Harness 应该让每一次运行都能回答：

- 用户目标是什么？
- 模型看到了什么上下文？
- 模型选择了哪些工具？
- 工具返回了什么？
- 哪一步失败了？
- 总成本和耗时是多少？
- 最终结果是否通过评测？

## 事件模型

可以把运行记录成事件流。

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

@dataclass
class TraceEvent:
    run_id: str
    type: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    data: dict[str, Any] = field(default_factory=dict)
```

常见事件：

```text
run_started
context_built
model_called
model_returned
tool_called
tool_returned
approval_requested
approval_granted
eval_started
eval_finished
run_finished
run_failed
```

## 结构化日志

```python
import json
from datetime import datetime

def log_json(event_type: str, **data):
    record = {
        "ts": datetime.utcnow().isoformat(),
        "event": event_type,
        **data,
    }
    print(json.dumps(record, ensure_ascii=False))
```

工具调用日志：

```python
log_json(
    "tool_called",
    run_id=state.run_id,
    tool_name=call.name,
    arguments_summary=summarize_arguments(call.arguments),
)
```

## Trace 层次

一次运行通常可以拆成 Span：

```text
Run
├─ Build Context
├─ Model Call 1
├─ Tool Call: search_code
├─ Model Call 2
├─ Tool Call: read_file
├─ Model Call 3
└─ Eval
```

Span 应该记录：

- 开始时间和结束时间。
- 输入摘要。
- 输出摘要。
- 错误。
- 关联 ID。
- 成本或资源使用。

## 成本指标

```python
@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    model_calls: int = 0
    tool_calls: int = 0
    estimated_cost_usd: float = 0.0
```

运行结束时输出：

```python
log_json(
    "run_finished",
    run_id=state.run_id,
    status=state.status,
    input_tokens=usage.input_tokens,
    output_tokens=usage.output_tokens,
    tool_calls=usage.tool_calls,
    estimated_cost_usd=usage.estimated_cost_usd,
)
```

## 质量指标

Agent 质量不能只看是否有最终回答。建议记录：

- 任务成功率。
- 平均工具调用次数。
- 平均耗时。
- 重试次数。
- 人类接管率。
- 格式校验失败率。
- 回归评测通过率。
- 用户人工修正次数。

## 回放

回放是调试 Harness 的关键。

最小回放数据：

```json
{
  "run_id": "run_001",
  "goal": "修复登录测试失败",
  "model": "example-model",
  "messages": [],
  "tool_calls": [],
  "tool_results": [],
  "final_answer": "已修复并通过测试"
}
```

回放有两种模式：

| 模式 | 说明 |
| --- | --- |
| Deterministic Replay | 不重新调用模型，按原工具结果重建过程 |
| Live Replay | 使用当前 Harness 和模型重新执行任务 |

第一种适合调试 UI 和日志，第二种适合比较新版本质量。

## 保护隐私

观测数据很有价值，但也可能包含敏感信息。

建议：

- 日志中保存摘要而不是完整内容。
- 工具参数做脱敏。
- 用户上传文件按权限隔离。
- Trace 数据设置过期策略。
- 生产环境限制查看 Trace 的角色。
- 在评测集里避免使用真实敏感数据。

## 观测与评测的关系

观测告诉你“发生了什么”，评测告诉你“做得好不好”。两者应该连通：

```text
Trace → 提取失败样本 → 加入 Eval Dataset → 修改 Harness → 回归测试 → 比较指标
```

这会让 Harness 逐步从经验驱动变成数据驱动。

下一章：[03-工程实现](../03-工程实现/README.md)
