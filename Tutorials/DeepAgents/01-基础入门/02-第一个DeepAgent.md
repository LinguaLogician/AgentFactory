# 02. 第一个 DeepAgent

本节创建一个最小但完整的 DeepAgent：它有自定义工具、系统提示词、内置规划能力和虚拟文件系统。你会看到 DeepAgents 和普通 Agent 最大的差异：它不只是“调用工具”，还会规划任务、管理中间文件，并在需要时把工作委派给子 Agent。

上一节：[01-环境准备](./01-环境准备.md)  
下一节：[03-运行方式与调试入口](./03-运行方式与调试入口.md)

## 最小示例

创建 `agent.py`：

```python
from __future__ import annotations

from datetime import date
from typing import Literal

from deepagents import create_deep_agent


def search_company_news(
    company: str,
    topic: Literal["product", "finance", "security", "general"] = "general",
) -> list[dict[str, str]]:
    """Search recent company news from an internal mock source."""
    return [
        {
            "title": f"{company} releases a new platform update",
            "topic": topic,
            "date": str(date.today()),
            "summary": "Mock result. Replace this function with a real search API.",
        }
    ]


system_prompt = """
你是企业研究助理。你的任务是分析用户给出的公司或产品，并输出结构化研究结论。

工作要求：
1. 先用 todo 拆解任务。
2. 对事实性结论注明来源或说明来源类型。
3. 重要中间结果写入虚拟文件，例如 /notes/research.md。
4. 最终答案包含：摘要、关键发现、风险、建议下一步。
"""


agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    tools=[search_company_news],
    system_prompt=system_prompt,
)
```

创建 `run.py`：

```python
from dotenv import load_dotenv

from agent import agent

load_dotenv()

result = agent.invoke(
    {
        "messages": [
            {
                "role": "user",
                "content": "请研究 Acme Cloud 最近的产品动向，并给管理层一页摘要。",
            }
        ]
    }
)

print(result["messages"][-1].content)
print("虚拟文件：", list(result.get("files", {}).keys()))
```

运行：

```bash
python run.py
```

## 这个 Agent 自动获得了什么

即使你只传入了一个业务工具，DeepAgents 也会装配一套默认能力：

- `write_todos`：让 Agent 分解任务并跟踪进度。
- 文件工具：例如 `ls`、`read_file`、`write_file`、`edit_file`、`glob`、`grep`，用于管理虚拟文件系统中的中间产物。
- `task`：用于调用子 Agent。默认情况下通常会有一个通用子 Agent，适合做上下文隔离。
- 上下文压缩相关中间件：当对话变长时帮助控制上下文。
- LangGraph 编译图：返回对象可 `invoke`、`ainvoke`、`stream` 或部署到 LangGraph 运行时。

## 为什么系统提示词要写得具体

DeepAgents 内置提示词会告诉模型如何使用规划、文件和子 Agent，但它不知道你的业务目标。你的 `system_prompt` 应该补充：

- 角色：它是谁，例如研究员、代码审查员、客服升级助理。
- 质量标准：什么算好结果，例如必须引用来源、必须输出风险等级。
- 工作流程：先做什么、何时写文件、何时调用子 Agent。
- 输出格式：最终答案的栏目、语言、粒度和可接受范围。
- 禁止事项：不要编造来源、不要执行写操作、不要泄露敏感信息。

## 工具函数要怎么写

DeepAgents 通过 LangChain 工具调用机制使用你的函数。建议遵循：

- 函数名使用动作加对象，例如 `search_company_news`、`read_ticket`。
- 参数加类型标注，必要时用 `Literal` 限制枚举。
- docstring 写清楚工具用途、输入含义和返回内容。
- 返回 JSON 可序列化对象，避免返回复杂连接、文件句柄或 ORM 对象。
- 工具内部处理超时、重试和异常，把错误转成可读信息。

示例：

```python
def get_customer_profile(customer_id: str) -> dict[str, str | int]:
    """Fetch a customer profile by ID. Returns plan, region and risk score."""
    if not customer_id.startswith("cus_"):
        return {"error": "customer_id must start with cus_"}
    return {
        "customer_id": customer_id,
        "plan": "enterprise",
        "region": "apac",
        "risk_score": 42,
    }
```

## 读取虚拟文件结果

Agent 写入虚拟文件后，最终状态中通常可以看到 `files`。例如：

```python
result = agent.invoke({"messages": [{"role": "user", "content": "生成研究摘要"}]})

for path, file_data in result.get("files", {}).items():
    print(path)
    print(file_data)
```

不同 backend 的文件数据格式可能不同。默认状态 backend 适合测试和单线程会话；如果要把文件落到磁盘或跨线程持久化，请看 [Backends与数据存放](../03-能力专题/02-Backends与数据存放.md)。

## 常见问题

模型报错“不支持工具调用”：换成支持 tool calling 的聊天模型，或检查 Provider 集成是否安装。

Agent 没有调用工具：检查工具 docstring 是否清晰，系统提示词是否明确要求使用工具，用户任务是否真的需要工具。

没有看到文件：Agent 可能判断无需写文件。可以在系统提示词中明确要求“中间结果必须写入 `/notes/...`”。

运行很慢：复杂 Agent 会规划、调用工具、写文件甚至委派子 Agent，延迟高于单次 LLM 调用是正常的。用流式输出改善体验，见 [03-运行方式与调试入口](./03-运行方式与调试入口.md)。

