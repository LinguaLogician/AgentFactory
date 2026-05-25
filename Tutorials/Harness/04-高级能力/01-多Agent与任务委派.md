# 01-多 Agent 与任务委派

## 为什么需要多 Agent

单个 Agent 可以完成很多任务，但复杂任务往往需要拆分：

- 一个 Agent 负责规划。
- 一个 Agent 负责搜索。
- 一个 Agent 负责代码修改。
- 一个 Agent 负责测试和 Review。
- 一个 Agent 负责总结给用户。

多 Agent 的核心价值不是“更多模型更聪明”，而是把职责边界、上下文和工具权限拆开。

## 常见模式

### Supervisor + Worker

```text
Supervisor
  ├─ Research Worker
  ├─ Coding Worker
  └─ Review Worker
```

Supervisor 负责目标拆解、分配任务、整合结果。Worker 负责具体子任务。

### Pipeline

```text
Planner → Executor → Reviewer → Reporter
```

适合固定阶段明确的任务。

### Debate / Critic

```text
Builder → Critic → Builder 修正 → Finalizer
```

适合需要质量审查、方案权衡的任务。

## Agent 定义

```python
from dataclasses import dataclass

@dataclass
class AgentSpec:
    name: str
    role: str
    system_prompt: str
    allowed_tools: list[str]
    max_steps: int = 8
```

示例：

```python
research_agent = AgentSpec(
    name="researcher",
    role="收集和核验资料",
    system_prompt="你只负责查找资料、提炼事实和列出来源，不做代码修改。",
    allowed_tools=["web_search", "read_docs"],
)

coding_agent = AgentSpec(
    name="coder",
    role="修改代码并运行测试",
    system_prompt="你负责在工作区内修改代码。修改后必须运行测试。",
    allowed_tools=["search_code", "read_file", "write_file", "run_tests"],
)
```

## 委派任务

```python
@dataclass
class DelegatedTask:
    task_id: str
    agent_name: str
    instruction: str
    expected_output: str
    status: str = "pending"
```

Supervisor 创建任务：

```python
task = DelegatedTask(
    task_id="task_001",
    agent_name="researcher",
    instruction="查找支付模块的接口约定，整理需要修改的字段。",
    expected_output="返回接口字段列表、相关文件路径和不确定项。",
)
```

## 上下文隔离

不要把所有上下文无脑传给所有 Agent。

| Agent | 应该看到 | 不应该看到 |
| --- | --- | --- |
| Researcher | 需求、资料、搜索结果 | 写入权限、生产密钥 |
| Coder | 相关代码、测试命令、约束 | 无关业务资料 |
| Reviewer | Diff、测试结果、需求 | 编辑工具 |
| Reporter | 最终结果、验证情况 | 内部审计细节 |

上下文隔离可以减少污染、降低成本，也能限制权限。

## 结果合并

Worker 输出必须结构化，方便 Supervisor 合并。

```python
{
    "status": "completed",
    "summary": "已定位支付字段校验逻辑",
    "artifacts": [
        {"type": "file", "path": "src/payment/validator.py"},
        {"type": "test", "command": "pytest tests/test_payment.py"}
    ],
    "open_questions": [
        "历史订单是否也需要迁移？"
    ]
}
```

## 并行与冲突

多 Agent 可以并行，但要避免写入冲突。

建议：

- 同一文件只分配给一个 Worker。
- 写入任务前先声明 ownership。
- Review Agent 只读。
- 合并前运行测试。
- 使用 Patch 或 Diff 作为产物，而不是直接覆盖。

冲突检测：

```python
def detect_conflicts(tasks):
    owners = {}
    for task in tasks:
        for path in task.write_scope:
            if path in owners:
                raise RuntimeError(f"文件 {path} 同时分配给 {owners[path]} 和 {task.agent_name}")
            owners[path] = task.agent_name
```

## 多 Agent 的成本风险

多 Agent 容易带来：

- Token 成本膨胀。
- 任务协调复杂。
- 结果互相矛盾。
- Debug 难度上升。
- 并发副作用难控制。

只有在单 Agent 明显吃力，或职责隔离很有价值时，才引入多 Agent。

下一篇：[02-长期记忆与 RAG](./02-长期记忆与RAG.md)
