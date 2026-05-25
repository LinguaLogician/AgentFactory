# 01. 研究报告 Agent

本案例构建一个“研究报告 Agent”：用户给一个主题，Agent 先规划，调用搜索工具，写研究笔记，再输出结构化报告。它适合作为市场研究、竞品分析、技术调研和供应商评估的基础模板。

上一章：[能力专题](../03-能力专题/01-模型与Provider选择.md)  
下一节：[02-代码审查Agent](./02-代码审查Agent.md)

## 目标能力

- 自动拆解研究任务。
- 使用搜索工具获取资料。
- 把中间证据写入 `/notes/`。
- 把最终报告写入 `/reports/final.md`。
- 最终回答给出摘要、关键发现、风险和建议。

## 完整代码

```python
from __future__ import annotations

from typing import Literal

from deepagents import create_deep_agent
from deepagents.middleware.filesystem import FilesystemPermission


def web_search(
    query: str,
    freshness: Literal["day", "week", "month", "any"] = "month",
) -> list[dict[str, str]]:
    """Search the web for recent information. Returns title, url and snippet."""
    # Demo only. Replace with Tavily, Exa, SerpAPI, Bing, internal search, etc.
    return [
        {
            "title": f"Mock result for {query}",
            "url": "https://example.com/source",
            "snippet": "This is a mock search result. Replace with a real search API.",
        }
    ]


def get_source_reputation(url: str) -> dict[str, str | float]:
    """Estimate source reputation for a URL."""
    if "example.com" in url:
        return {"url": url, "rating": "medium", "confidence": 0.6}
    return {"url": url, "rating": "unknown", "confidence": 0.3}


system_prompt = """
你是严谨的中文研究报告 Agent。

工作流程：
1. 先使用 todo 拆解任务。
2. 调用搜索工具收集资料，不要凭空编造事实。
3. 对重要来源调用 get_source_reputation。
4. 将证据摘要写入 /notes/evidence.md。
5. 将报告草稿写入 /reports/final.md。
6. 最终回答包含：摘要、关键发现、风险与不确定性、建议下一步。

质量要求：
- 区分事实、推断和建议。
- 对不确定信息明确标记。
- 引用来源 URL 或说明来源类型。
- 中文输出。
"""


agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    tools=[web_search, get_source_reputation],
    system_prompt=system_prompt,
    permissions=[
        FilesystemPermission(path="/notes/**", access="read_write"),
        FilesystemPermission(path="/reports/**", access="read_write"),
    ],
)
```

运行：

```python
from dotenv import load_dotenv

from research_agent import agent

load_dotenv()

result = agent.invoke(
    {
        "messages": [
            {
                "role": "user",
                "content": "研究 2026 年企业 Agent 平台的发展趋势，给 CTO 一份简报。",
            }
        ]
    }
)

print(result["messages"][-1].content)
print(result.get("files", {}).keys())
```

## 加入子 Agent

研究任务容易变长。可以让子 Agent 做资料检索，主 Agent 负责综合判断。

```python
researcher = {
    "name": "source-researcher",
    "description": "当需要收集外部资料、整理来源和摘要时使用。",
    "system_prompt": """
你是资料检索子 Agent。
只返回与问题相关的事实、来源 URL、可靠性判断和不确定性。
不要写最终报告。
""",
    "tools": [web_search, get_source_reputation],
    "model": "openai:gpt-4o-mini",
}

agent = create_deep_agent(
    model="openai:gpt-4o",
    system_prompt="""
你是主研究分析 Agent。资料检索交给 source-researcher。
最终报告要整合证据、判断趋势并给出建议。
""",
    subagents=[researcher],
)
```

## 加入结构化输出

API 场景可以要求最终输出 Pydantic schema：

```python
from pydantic import BaseModel, Field


class Finding(BaseModel):
    title: str
    evidence: list[str]
    confidence: float = Field(ge=0, le=1)


class ResearchReport(BaseModel):
    executive_summary: str
    findings: list[Finding]
    risks: list[str]
    next_steps: list[str]


agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    tools=[web_search],
    system_prompt=system_prompt,
    response_format=ResearchReport,
)
```

## 可改造点

- 把 `web_search` 替换成真实搜索 API。
- 加入公司内部知识库 MCP 工具。
- 把 `/reports/final.md` 存到对象存储。
- 对外部报告发送工具加 `interrupt_on`。
- 用 LangSmith 评估报告质量。
- 为不同研究类型配置不同子 Agent。

## 测试样例

```python
def test_report_has_required_sections():
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "研究低代码平台趋势"}]}
    )
    text = result["messages"][-1].content
    assert "摘要" in text
    assert "风险" in text
    assert "建议" in text
```

