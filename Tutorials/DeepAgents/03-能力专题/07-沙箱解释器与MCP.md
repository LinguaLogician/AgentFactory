# 07. 沙箱、解释器与 MCP

当 DeepAgent 需要运行代码、生成文件、调用外部系统或接入现有工具生态时，沙箱、代码解释器和 MCP 会成为关键能力。本节讲的是设计思路和常见接入方式。

上一节：[06-流式事件与观测](./06-流式事件与观测.md)  
下一章：[04-实战案例](../04-实战案例/01-研究报告Agent.md)

## 沙箱解决什么问题

模型可以写代码，但运行代码需要环境。直接让 Agent 在本机执行命令风险很高。沙箱用于提供隔离的执行环境：

- 限制文件系统访问。
- 限制网络访问。
- 限制 CPU、内存和运行时间。
- 清理临时文件。
- 审计执行命令。
- 避免生产凭据泄露。

## 代码解释器适合的任务

- 解析 CSV、JSON、日志。
- 生成图表。
- 运行小型数据分析。
- 验证代码片段。
- 转换文件格式。
- 生成临时报告附件。

不适合：

- 连接生产数据库。
- 执行未知来源脚本。
- 长时间训练模型。
- 操作用户主目录。
- 直接部署服务。

## `LocalShellBackend`

本地开发可用 `LocalShellBackend` 快速验证文件读写和命令执行：

```python
from deepagents.backends import LocalShellBackend
from deepagents.middleware.filesystem import FilesystemPermission
from deepagents import create_deep_agent

backend = LocalShellBackend(root_dir="./agent-shell-workspace")

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    backend=backend,
    permissions=[
        FilesystemPermission(path="/workspace/**", access="read_write"),
        FilesystemPermission(path="/secrets/**", access="forbidden"),
    ],
    interrupt_on={"execute": True},
    system_prompt="需要执行命令前说明目的。只在 /workspace/ 中读写文件。",
)
```

这不是生产安全沙箱。它适合个人开发和受控 demo。

## 生产沙箱建议

生产可选方案：

- 容器沙箱：每次任务启动独立容器，任务结束销毁。
- Firecracker / microVM：更强隔离。
- 云服务沙箱：由托管平台提供资源限制。
- LangGraph Platform 沙箱：与 LangGraph 运行时结合。

最低配置：

- 禁止挂载敏感目录。
- 只注入任务所需文件。
- 网络按白名单开放。
- 资源限制和超时。
- 命令和 stdout/stderr 记录。
- 输出文件经过扫描后再交付用户。

## MCP 是什么

MCP，全称 Model Context Protocol，是一种让模型应用连接外部工具和数据源的协议。它把工具服务做成标准 server，Agent 客户端可以发现并调用这些工具。

适合把以下能力接入 DeepAgents：

- GitHub、GitLab、Jira、Confluence。
- 数据库只读查询。
- 内部文档检索。
- 浏览器或网页自动化。
- 云平台操作。
- 企业内部服务。

## DeepAgents 接入 MCP 的基本思路

通过 `langchain-mcp-adapters` 把 MCP server 暴露的工具转成 LangChain 工具，再传给 `create_deep_agent`。

```python
from langchain_mcp_adapters.client import MultiServerMCPClient
from deepagents import create_deep_agent


async def build_agent():
    client = MultiServerMCPClient(
        {
            "docs": {
                "transport": "stdio",
                "command": "python",
                "args": ["mcp_docs_server.py"],
            }
        }
    )

    tools = await client.get_tools()

    return create_deep_agent(
        model="openai:gpt-4o-mini",
        tools=tools,
        system_prompt="你可以使用 MCP 文档工具检索内部资料。引用来源路径。",
    )
```

真实项目中要处理 MCP server 生命周期、认证、超时和错误。

## MCP 工具的安全边界

MCP 只是工具接入协议，不自动保证业务安全。你仍然需要：

- 给 MCP server 自己做鉴权。
- 区分只读工具和写工具。
- 对写工具加 `interrupt_on`。
- 限制 MCP server 能访问的数据范围。
- 记录工具调用审计。
- 对返回内容做 prompt injection 防护。

## 工具命名规范

MCP 工具很多时，名称和描述会影响模型选择。建议：

- 名称包含系统和动作，例如 `jira_search_issues`。
- 描述说明只读还是写入。
- 参数 schema 有枚举和限制。
- 高风险工具名称明确，例如 `github_merge_pull_request`。
- 不暴露内部实现细节。

## 沙箱与 MCP 的组合

常见组合：

- MCP 工具检索资料。
- Agent 把资料摘要写入虚拟文件。
- 沙箱执行数据分析脚本。
- Agent 读取输出图表或 JSON。
- 人工审批后发送报告或创建工单。

这种结构把“访问外部世界”和“执行临时代码”分开，权限更清晰。

## 设计清单

- 是否真的需要执行代码。
- 执行环境是否隔离。
- 运行时间、内存、磁盘是否限制。
- MCP server 是否最小权限。
- 写操作是否人工审批。
- 工具返回是否结构化。
- 外部内容是否可能 prompt injection。
- 输出文件是否需要扫描或脱敏。

