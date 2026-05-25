# 05. 子 Agent 设计

子 Agent 是 DeepAgents 处理复杂任务的关键能力。它让主 Agent 把某些工作委派出去，减少主上下文负担，并为不同任务配置不同工具、提示词、模型和输出格式。

上一节：[04-上下文工程](./04-上下文工程.md)  
下一章：[03-能力专题](../03-能力专题/01-模型与Provider选择.md)

## 为什么需要子 Agent

没有子 Agent 时，主 Agent 会直接承担所有搜索、阅读、分析、草稿、审查和修正。复杂任务执行一段时间后，主上下文会混入大量细节，模型容易忘记目标、重复工作或被无关信息干扰。

子 Agent 解决三个问题：

- 上下文隔离：子 Agent 的工具调用过程不会全部污染主 Agent。
- 专门化：不同子 Agent 使用不同提示词和工具。
- 可维护性：每个子 Agent 的职责更清楚，便于测试和替换。

## 同步子 Agent

同步子 Agent 通过主 Agent 的 `task` 工具调用。主 Agent 会等待子 Agent 完成，然后拿到结果。

```python
from deepagents import create_deep_agent


def search_docs(query: str) -> list[dict]:
    """Search internal documentation."""
    return []


doc_researcher = {
    "name": "doc-researcher",
    "description": "查找内部文档并总结与问题相关的事实，返回来源路径。",
    "system_prompt": """
你是内部文档研究员。
只做资料检索和证据整理。
输出格式：
- 结论
- 证据列表，每条包含 source 和 quote_summary
- 不确定性
""",
    "tools": [search_docs],
    "model": "openai:gpt-4o-mini",
}


agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    system_prompt="你是主协调 Agent。复杂资料检索交给 doc-researcher。",
    subagents=[doc_researcher],
)
```

## 子 Agent 字段

常见字段：

| 字段 | 说明 |
| --- | --- |
| `name` | 唯一名称，主 Agent 调用时使用 |
| `description` | 让主 Agent 判断何时委派，必须具体 |
| `system_prompt` | 子 Agent 自己的行为规则，不自动继承主提示词 |
| `tools` | 子 Agent 可用工具，通常越少越好 |
| `model` | 可选，用不同模型处理不同任务 |
| `middleware` | 子 Agent 专属中间件 |
| `interrupt_on` | 子 Agent 专属人工审批配置 |
| `skills` | 子 Agent 专属 skills |
| `response_format` | 子 Agent 结构化输出 |
| `permissions` | 子 Agent 文件权限 |

## 写好 `description`

主 Agent 依赖 `description` 选择子 Agent。描述要说明能力边界和触发条件。

不推荐：

```python
{"name": "helper", "description": "Helps with tasks"}
```

推荐：

```python
{
    "name": "sql-analyst",
    "description": "当任务需要查询只读数据仓库、聚合指标或解释 SQL 结果时使用。不要用于写入数据库。",
}
```

## 最小工具集原则

子 Agent 不应该继承所有工具，除非它真的需要。给得越多，越难控制行为。

```python
security_reviewer = {
    "name": "security-reviewer",
    "description": "检查配置、权限和依赖风险。",
    "system_prompt": "你只做安全风险识别，不修改文件。",
    "tools": [scan_dependencies, inspect_permissions],
}
```

## 结构化子 Agent 输出

当主 Agent 需要稳定处理子 Agent 结果时，用 `response_format`：

```python
from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    claim: str
    source: str
    confidence: float = Field(ge=0, le=1)


class ResearchResult(BaseModel):
    summary: str
    evidence: list[EvidenceItem]
    open_questions: list[str]


researcher = {
    "name": "researcher",
    "description": "收集事实证据并返回结构化结果。",
    "system_prompt": "只返回符合 schema 的研究结论。",
    "tools": [web_search],
    "response_format": ResearchResult,
}
```

## 通用子 Agent

DeepAgents 通常会提供一个 `general-purpose` 子 Agent，用于没有特殊工具但需要隔离上下文的多步任务。你可以用同名子 Agent 替换默认版本：

```python
general_purpose = {
    "name": "general-purpose",
    "description": "执行需要上下文隔离的通用多步分析任务。",
    "system_prompt": "你是通用分析子 Agent。返回简洁结论和必要证据。",
    "tools": [search_docs],
    "model": "openai:gpt-4o-mini",
}

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    subagents=[general_purpose],
)
```

## 异步子 Agent

异步子 Agent 适合长时间、远程或并行任务，例如：

- 远程图服务。
- 后台研究任务。
- 需要取消、转向或持续观察的任务。
- 多个工作流并行推进。

概念上，异步子 Agent 不是简单函数调用，而是一个可以远程运行、流式反馈和独立生命周期管理的任务。生产系统中，它常和 LangGraph 部署、任务 ID、事件流、取消机制一起使用。

示意：

```python
async_researcher = {
    "name": "remote-researcher",
    "description": "远程执行长时间研究任务并返回报告。",
    "graph_id": "research_agent",
    "url": "https://agent-runtime.example.com",
    "headers": {"Authorization": "Bearer ${TOKEN}"},
}

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    subagents=[async_researcher],
)
```

实际字段和部署方式请以当前版本文档为准。设计上要重点考虑鉴权、超时、取消、幂等和结果持久化。

## 子 Agent 权限

子 Agent 默认可能继承主 Agent 的部分配置，但专门子 Agent 最好显式声明自己的工具和权限：

```python
from deepagents.middleware.filesystem import FilesystemPermission

writer = {
    "name": "draft-writer",
    "description": "根据证据写报告草稿，只能写 /drafts/。",
    "system_prompt": "你只写草稿，不做外部发送。",
    "tools": [],
    "permissions": [
        FilesystemPermission(path="/drafts/**", access="read_write"),
        FilesystemPermission(path="/reports/**", access="read"),
    ],
}
```

## 子 Agent 设计清单

- 名称是否稳定且唯一。
- 描述是否能帮助主 Agent 正确选择。
- 系统提示词是否说明职责边界。
- 工具是否最小化。
- 是否需要独立模型。
- 是否需要结构化输出。
- 是否需要文件权限隔离。
- 是否需要人工审批。
- 是否会写入与其他 Agent 冲突的路径。
- 是否有可测试的输入输出样例。

## 下一步

进入 [模型与Provider选择](../03-能力专题/01-模型与Provider选择.md)，学习如何为主 Agent 和子 Agent 选择模型。
