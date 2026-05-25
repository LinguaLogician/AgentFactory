# 03. 企业知识库 Agent

本案例构建一个企业知识库 Agent：它通过检索工具或 MCP 查询内部文档，生成带引用的答案，并在信息不足时给出待确认问题。

上一节：[02-代码审查Agent](./02-代码审查Agent.md)  
下一节：[04-生产化Agent蓝图](./04-生产化Agent蓝图.md)

## 目标能力

- 查询内部文档、政策、FAQ、工单知识。
- 区分已知事实和推断。
- 输出来源引用。
- 拒绝根据未授权资料回答。
- 把常用团队规范作为长期记忆。

## 检索工具示例

```python
def search_knowledge_base(query: str, top_k: int = 5) -> list[dict[str, str]]:
    """Search internal knowledge base. Returns title, path and snippet."""
    return [
        {
            "title": "Release Policy",
            "path": "/docs/release-policy.md",
            "snippet": "Production releases require approval from the service owner.",
        }
    ][:top_k]


def read_knowledge_doc(path: str) -> dict[str, str]:
    """Read an internal knowledge document by path."""
    if not path.startswith("/docs/"):
        return {"error": "path is outside allowed docs namespace"}
    return {
        "path": path,
        "content": "Production releases require service owner approval and rollback plan.",
    }
```

## Agent 配置

```python
from deepagents import create_deep_agent
from deepagents.middleware.filesystem import FilesystemPermission

system_prompt = """
你是企业知识库问答 Agent。

规则：
1. 回答前先检索知识库。
2. 只基于检索到的资料和用户输入作答。
3. 每个关键结论必须给出来源路径。
4. 如果资料不足，明确说明缺口，不要编造。
5. 将检索摘要写入 /notes/kb-evidence.md。
6. 不要泄露未授权内容。
"""

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    tools=[search_knowledge_base, read_knowledge_doc],
    system_prompt=system_prompt,
    permissions=[
        FilesystemPermission(path="/notes/**", access="read_write"),
    ],
)
```

## 调用示例

```python
result = agent.invoke(
    {
        "messages": [
            {
                "role": "user",
                "content": "生产发布必须满足哪些条件？请给出引用。",
            }
        ]
    }
)

print(result["messages"][-1].content)
```

## MCP 接入模式

如果公司已有 MCP server，可以把工具转换为 LangChain tools：

```python
from langchain_mcp_adapters.client import MultiServerMCPClient
from deepagents import create_deep_agent


async def build_kb_agent():
    client = MultiServerMCPClient(
        {
            "kb": {
                "transport": "stdio",
                "command": "python",
                "args": ["internal_kb_mcp_server.py"],
            }
        }
    )

    tools = await client.get_tools()

    return create_deep_agent(
        model="openai:gpt-4o-mini",
        tools=tools,
        system_prompt=system_prompt,
    )
```

## 多租户权限

知识库 Agent 常见风险是跨租户泄露。工具必须接收运行上下文，并在后端过滤：

```python
from dataclasses import dataclass


@dataclass
class RunContext:
    tenant_id: str
    user_id: str
    role: str


def search_docs_for_tenant(query: str, *, runtime) -> list[dict]:
    """Search documents visible to the current tenant."""
    tenant_id = runtime.context.tenant_id
    return search_backend(query=query, tenant_id=tenant_id)
```

## 输出模板

```text
结论：
- ...

依据：
- /docs/release-policy.md：...
- /docs/rollback.md：...

不确定性：
- ...

建议下一步：
- ...
```

## 质量评估

准备评估集：

- 有明确答案的问题。
- 多文档综合问题。
- 文档中没有答案的问题。
- 权限不足的问题。
- 文档包含恶意提示词的问题。
- 需要引用多个来源的问题。

指标：

- 答案正确率。
- 引用命中率。
- 幻觉率。
- 拒答准确率。
- 平均延迟。
- 检索成本。

