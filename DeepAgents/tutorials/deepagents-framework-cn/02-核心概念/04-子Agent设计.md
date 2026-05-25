# 04 子 Agent 设计

子 Agent 是 DeepAgents 处理复杂任务的核心机制之一。它不是为了“看起来高级”，而是为了把任务拆给更窄、更稳定的角色。

## 1. 子 Agent 适合解决什么

适合拆分成子 Agent 的情况：

- 信息来源不同：GitHub、包注册表、新闻、天气。
- 分析视角不同：调查、风险判断、行动建议。
- 工具权限不同：读工具、写工具、通知工具。
- 上下文需要隔离：某个子任务会产生大量中间信息。

不适合拆分的情况：

- 任务只有一步。
- 子任务之间高度依赖，无法并行或隔离。
- 子 Agent 只是换个名字做同一件事。

## 2. 子 Agent 配置结构

基本结构：

```python
{
    "name": "repository-analyst",
    "description": "Investigates repository health, recent commits, releases, and issue signals.",
    "system_prompt": (
        "Analyze only repository evidence. Prefer GitHub repository, release, commit, "
        "and issue tools. Save concise findings to repo_findings.md."
    ),
    "tools": [
        get_github_repository,
        get_github_releases,
        get_recent_github_commits,
        search_github_issues,
    ],
}
```

关键点：

- `name` 要稳定，方便调试流式事件。
- `description` 面向主 Agent，说明何时使用它。
- `system_prompt` 面向子 Agent，说明如何做事。
- `tools` 越少越好，避免越权和误用。

## 3. 本仓库的子 Agent 分工

### 发布准备度分析

```text
repository-analyst
  -> GitHub 仓库、release、commit、issue

ecosystem-researcher
  -> PyPI、npm、GDELT 新闻

risk-editor
  -> 读取已有文件，生成发布风险简报
```

这个分工的好处是：

- 仓库证据和生态证据互不干扰。
- 风险编辑不必重新抓取所有数据。
- 最终结论由一个专门角色收束。

### 现场作业规划

```text
weather-planner
  -> 地理编码和天气预报

local-risk-researcher
  -> 当地新闻和公共风险
```

这个分工将“确定性天气数据”和“开放新闻信号”分开，便于最终区分事实与假设。

### 人类审核

```text
signal-investigator
  -> 只读工具，收集平台状态、issue、commit

action-writer
  -> 起草 GitHub Issue 或 Slack 通知
```

这里的重点是权限隔离。调查角色不能调用写工具，写作角色负责动作草案，真正执行仍由 `interrupt_on` 控制。

## 4. 子 Agent 的系统提示词模板

可以使用以下模板：

```python
SUBAGENT_PROMPT = """
You are a {role}.

Scope:
- Only analyze {scope}.
- Prefer these evidence sources: {sources}.
- Do not make claims unsupported by tool results.

Output:
- Save concise findings to {file_name}.
- Include evidence, uncertainty, and recommended next steps.
""".strip()
```

中文团队也可以写中文提示词，但项目里已有英文提示词，建议保持统一，减少混用风格。

## 5. 工具授权原则

给子 Agent 配工具时遵循最小权限：

```python
{
    "name": "weather-planner",
    "tools": [geocode_place, get_weather_forecast],
}
```

不要因为方便就给所有子 Agent 全量工具：

```python
# 不建议
{
    "name": "weather-planner",
    "tools": [
        geocode_place,
        get_weather_forecast,
        create_github_issue,
        send_slack_notice,
    ],
}
```

最小权限能降低两个风险：

- Agent 误调用无关工具。
- 子任务结果混入不属于它的来源。

## 6. 子 Agent 与虚拟文件

让每个子 Agent 写固定文件，是最稳定的协作方式：

```text
repository-analyst -> repo_findings.md
ecosystem-researcher -> ecosystem_findings.md
risk-editor -> final_risk_brief.md
```

主 Agent 的最终综合提示可以写：

```text
Use the files already written by other agents and produce a crisp risk brief.
Do not fetch new data unless a cited claim needs verification.
```

这样可以避免最后阶段又重新发散。

## 7. 常见设计错误

### 子 Agent 过多

每多一个子 Agent，就多一层调度和上下文成本。不要把每个工具都包装成一个子 Agent。

### 职责重叠

如果两个子 Agent 都能查 issue、查 commit、写风险，主 Agent 很难稳定选择。

### 输出没有文件名

子 Agent 做完后不写文件，主 Agent 只能依赖消息上下文，长任务中容易丢细节。

### 写工具下放过宽

创建 Issue、发送通知、提交变更这类工具应谨慎授权，并配合 `interrupt_on`。

## 8. 一个新增子 Agent 示例

假设要给发布准备度分析增加“安全信号研究员”：

```python
subagents=[
    {
        "name": "security-signal-researcher",
        "description": "Searches issues and public news for security-related release risks.",
        "system_prompt": (
            "Focus only on security, vulnerability, exploit, and incident signals. "
            "Use issue and news tools. Save concise findings to security_signals.md."
        ),
        "tools": [search_github_issues, search_gdelt_news],
    }
]
```

同时在主系统提示词中补充：

```text
Include security signals when available, and explicitly state when no evidence is found.
```

这样主 Agent 才会把新子 Agent 的结果纳入最终答案。

