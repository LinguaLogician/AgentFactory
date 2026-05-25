# 02 最小可运行 Agent

这一章从最小代码开始理解 DeepAgents。DeepAgents 的入口函数是 `create_deep_agent`。它会在普通聊天模型外层加入适合长任务的能力，例如规划、文件写入、上下文管理和子 Agent 调度。

## 1. 最小示例

新建一个临时文件，例如 `scratch_minimal_agent.py`：

```python
from deepagents import create_deep_agent


agent = create_deep_agent(
    model="openai:gpt-5.4",
    system_prompt=(
        "你是一个严谨的技术研究助手。"
        "回答前先整理调查计划，必要时把中间结论写入虚拟文件。"
    ),
)

result = agent.invoke(
    {
        "messages": [
            {
                "role": "user",
                "content": "请解释 DeepAgents 适合处理什么类型的任务。",
            }
        ]
    },
    version="v2",
)

print(result["messages"][-1].content)
```

运行：

```powershell
python .\scratch_minimal_agent.py
```

如果当前 shell 没有加载 `.env`，可以先设置：

```powershell
$env:OPENAI_API_KEY="你的密钥"
```

## 2. 加入一个工具

DeepAgents 兼容 LangChain 的工具定义。最简单方式是使用 `@tool`：

```python
from langchain_core.tools import tool
from deepagents import create_deep_agent


@tool
def calculate_release_score(open_bugs: int, stale_days: int) -> str:
    """根据缺陷数和停滞天数估算发布风险分。"""
    score = min(100, open_bugs * 8 + stale_days * 2)
    return f"risk_score={score}"


agent = create_deep_agent(
    model="openai:gpt-5.4",
    system_prompt="你是发布风险分析助手。必须使用工具计算风险分。",
    tools=[calculate_release_score],
)

result = agent.invoke(
    {
        "messages": [
            {
                "role": "user",
                "content": "有 4 个未关闭缺陷，最近 6 天无提交。请判断发布风险。",
            }
        ]
    },
    version="v2",
)

print(result["messages"][-1].content)
```

要点：

- 工具必须有清楚的函数名、参数和 docstring。
- 返回值建议是字符串，复杂结构可以返回 JSON 字符串。
- 工具应只做确定性工作，不要把“让模型猜”的逻辑放入工具。

## 3. 加入子 Agent

当任务天然可以拆分时，可以配置 `subagents`：

```python
from deepagents import create_deep_agent


agent = create_deep_agent(
    model="openai:gpt-5.4",
    system_prompt=(
        "你是总负责人。先拆分任务，再委派给合适的子 Agent，"
        "最后综合结果给出结论。"
    ),
    subagents=[
        {
            "name": "risk-researcher",
            "description": "收集风险信号并写出风险清单。",
            "system_prompt": "只关注风险事实，把发现写入 risk_notes.md。",
        },
        {
            "name": "action-planner",
            "description": "根据已有风险清单生成行动计划。",
            "system_prompt": "读取已有文件，输出可执行行动项。",
        },
    ],
)
```

主 Agent 会根据子 Agent 的 `name`、`description` 和任务描述决定何时委派。

## 4. DeepAgent 与普通 Agent 的差别

普通 Agent 往往直接围绕消息和工具循环。DeepAgents 更适合长任务，因为它强调：

- 明确的任务规划。
- 能保存中间结果的虚拟文件系统。
- 可配置的子 Agent。
- 长任务流式观察。
- 写操作前的人类审核。
- 后续可扩展的记忆、权限和后端。

一个经验判断是：如果任务只需要一次工具调用，普通工具调用足够；如果任务需要调查、比较、记录、综合、审核，DeepAgents 更合适。

