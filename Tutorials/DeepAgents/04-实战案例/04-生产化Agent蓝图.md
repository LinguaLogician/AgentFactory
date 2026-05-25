# 04. 生产化 Agent 蓝图

本节把前面案例组合成一个生产化蓝图：主 Agent 负责协调，多个子 Agent 处理研究、代码、安全和报告，backend 管理文件，HITL 管理外部副作用，LangSmith 管理观测。

上一节：[03-企业知识库Agent](./03-企业知识库Agent.md)  
下一章：[05-生产化与最佳实践](../05-生产化与最佳实践/01-部署架构与运行配置.md)

## 架构图

```mermaid
flowchart LR
    UI["Web / CLI / API"] --> API["Agent API 服务"]
    API --> Agent["DeepAgent 主图"]
    Agent --> Research["researcher 子 Agent"]
    Agent --> Code["code-reviewer 子 Agent"]
    Agent --> Sec["security-reviewer 子 Agent"]
    Agent --> Report["report-writer 子 Agent"]
    Agent --> FS["Backend: 文件与记忆"]
    Agent --> HITL["HITL 审批"]
    Agent --> LS["LangSmith 观测"]
    Research --> MCP["MCP / 搜索 / 文档"]
    Code --> Git["GitHub / GitLab"]
    Sec --> Scanner["安全扫描工具"]
```

## 配置分层

生产项目不要把所有配置写在一个文件里。建议分层：

```text
config/
├── models.yaml
├── tools.yaml
├── permissions.yaml
├── prompts/
│   ├── main.md
│   ├── researcher.md
│   └── code-reviewer.md
└── skills/
```

代码入口只负责加载配置并创建 Agent。

## Agent 工厂示例

```python
from deepagents import create_deep_agent
from deepagents.backends import StoreBackend
from deepagents.middleware.filesystem import FilesystemPermission


def build_agent(store, tools, prompts):
    researcher = {
        "name": "researcher",
        "description": "检索文档、网页和内部知识库，返回带来源事实。",
        "system_prompt": prompts["researcher"],
        "tools": [tools["search_docs"], tools["search_web"]],
        "model": "openai:gpt-4o-mini",
    }

    code_reviewer = {
        "name": "code-reviewer",
        "description": "审查代码变更、测试输出和潜在回归。",
        "system_prompt": prompts["code_reviewer"],
        "tools": [tools["read_pr_diff"], tools["read_ci_result"]],
        "model": "openai:gpt-4o",
    }

    backend = StoreBackend(store=store, namespace=("prod-agent",))

    return create_deep_agent(
        name="production-agent",
        model="openai:gpt-4o",
        tools=[tools["create_ticket"], tools["send_email"]],
        subagents=[researcher, code_reviewer],
        backend=backend,
        permissions=[
            FilesystemPermission(path="/notes/**", access="read_write"),
            FilesystemPermission(path="/reports/**", access="read_write"),
            FilesystemPermission(path="/memories/**", access="read"),
        ],
        interrupt_on={
            "create_ticket": True,
            "send_email": True,
            "edit_file": True,
        },
        system_prompt=prompts["main"],
    )
```

## API 层示例

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class AgentRequest(BaseModel):
    thread_id: str
    message: str
    user_id: str
    tenant_id: str


@app.post("/agent/invoke")
async def invoke_agent(req: AgentRequest):
    config = {"configurable": {"thread_id": req.thread_id}}
    result = await agent.ainvoke(
        {"messages": [{"role": "user", "content": req.message}]},
        config=config,
    )
    return {
        "message": result["messages"][-1].content,
        "files": list(result.get("files", {}).keys()),
    }
```

## 生产最小能力清单

- 持久 checkpointer。
- 持久 store 或 backend。
- 稳定 `thread_id`。
- 认证和租户隔离。
- 工具层权限校验。
- 高风险工具 HITL。
- 流式进度。
- LangSmith 或等价观测。
- 超时、重试、取消。
- 成本和速率限制。
- 测试评估集。

## 演进路线

1. 本地 `StateBackend` 跑通核心任务。
2. 加 `FilesystemBackend` 观察文件产物。
3. 增加子 Agent 隔离复杂任务。
4. 接入真实工具和 MCP。
5. 加权限和 HITL。
6. 加 LangSmith 观测和评估集。
7. 换持久 checkpointer 与 store。
8. 接入 API、队列和前端流式展示。
9. 做红队测试和安全审计。
10. 灰度发布。

