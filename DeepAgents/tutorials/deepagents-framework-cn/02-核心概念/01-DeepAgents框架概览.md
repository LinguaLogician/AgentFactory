# 01 DeepAgents 框架概览

DeepAgents 是面向复杂任务的 Agent 框架。它不是只让模型“调用几个工具”，而是把长任务执行中常见的能力预置进 Agent 运行时：规划、文件管理、上下文压缩、子 Agent 委派、人类审核和流式观察。

## 1. 适合 DeepAgents 的任务

DeepAgents 尤其适合这些任务：

- 需要多步调查：例如先查仓库，再查 release，再查 issue，再查新闻。
- 需要中间笔记：例如把不同来源证据保存到文件，最后汇总。
- 需要角色分工：例如仓库分析员、生态研究员、风险编辑。
- 需要长时间运行：例如多工具、多阶段、多子 Agent 的执行。
- 需要人工批准：例如创建 GitHub Issue、发送 Slack 通知、发起变更。
- 需要生产控制：例如权限、记忆、审计和后端持久化。

本仓库中的三个 Agent 正好覆盖这些典型模式：

```text
release_readiness.py  -> 多源调查 + 子 Agent 综合
field_operations.py   -> 地理/天气/新闻工具 + 作业计划
human_review.py       -> 写操作前人工审核
```

## 2. 与普通工具调用的区别

普通工具调用常见流程：

```text
用户问题 -> 模型决定工具 -> 工具返回 -> 模型回答
```

DeepAgents 更像一个任务工作台：

```text
用户目标
  -> 主 Agent 制定计划
  -> 调用内置规划工具维护待办
  -> 调用业务工具获取证据
  -> 必要时委派子 Agent
  -> 把中间结果写入虚拟文件系统
  -> 综合证据生成最终答案
  -> 遇到敏感写操作时触发人工审核
```

这种结构让 Agent 在处理长任务时不容易丢上下文，也更容易被观察和约束。

## 3. DeepAgents 的关键组成

### 模型

模型通过 `model` 参数指定：

```python
create_deep_agent(
    model="openai:gpt-5.4",
    system_prompt="...",
)
```

本仓库把模型放在 `.env` 中配置：

```python
agent_model=os.getenv("AGENT_MODEL", "openai:gpt-5.4")
```

### 系统提示词

系统提示词定义主 Agent 的身份、原则、输出格式和过程要求。本仓库的提示词普遍强调：

- 只使用真实工具结果。
- 不编造数据。
- 把中间结论写入虚拟文件。
- 最终答案必须包含证据、风险和建议。

### 工具

工具是 Agent 与外部世界交互的边界。例如：

```python
tools=[
    get_github_repository,
    get_github_releases,
    search_github_issues,
    search_gdelt_news,
]
```

### 子 Agent

子 Agent 是主 Agent 可以委派的专门角色：

```python
subagents=[
    {
        "name": "repository-analyst",
        "description": "Investigates repository health.",
        "system_prompt": "Save concise findings to repo_findings.md.",
        "tools": [get_github_repository, search_github_issues],
    }
]
```

### 虚拟文件系统

DeepAgents 提供内置文件工具，允许 Agent 写入和读取中间文件。例如系统提示词中可以要求：

```text
Save concise findings to repo_findings.md.
```

最终运行结果中可能出现：

```python
state = result if isinstance(result, dict) else result.value
files = state.get("files")
```

本仓库的 `runtime/output.py` 会把虚拟文件名打印出来，方便你知道 Agent 在执行过程中保存了哪些中间成果。

### 人类审核

通过 `interrupt_on` 可以让指定工具调用暂停，等待用户批准：

```python
interrupt_on={
    "create_github_issue": {
        "allowed_decisions": ["approve", "edit", "reject"],
    }
}
```

这对真实写操作非常重要，因为 Agent 可能会操作外部系统。

## 4. 框架心智模型

可以把 DeepAgents 看成四层：

```text
业务任务层：发布准备度、现场作业、事故响应
Agent 编排层：主 Agent、子 Agent、系统提示词、任务拆分
运行时能力层：规划、虚拟文件、流式、人类审核、checkpoint
工具接入层：GitHub、PyPI、npm、GDELT、Nominatim、Open-Meteo、Slack
```

写 DeepAgents 项目时，最重要的是保持这四层边界清晰：

- 不要让工具替 Agent 做推理。
- 不要让 Agent 编造工具没有返回的数据。
- 不要把写操作做成无审核的普通工具。
- 不要让所有事情都挤在一个超长系统提示词里。

## 5. 本教程的示例主线

后续章节会围绕本仓库中的三个真实 Agent 展开：

- `build_release_readiness_agent()`：讲多源证据调查和子 Agent 分工。
- `build_field_operations_agent()`：讲真实外部 API 工具和任务计划。
- `build_human_review_agent()`：讲人工审核、中断恢复和安全写操作。

