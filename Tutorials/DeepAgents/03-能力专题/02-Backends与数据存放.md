# 02. Backends 与数据存放

Backend 决定 DeepAgents 的虚拟文件系统把数据放在哪里，以及是否能执行命令。选对 backend，Agent 才能在“临时原型、本地工作区、长期记忆、生产沙箱”之间平滑演进。

上一节：[01-模型与Provider选择](./01-模型与Provider选择.md)  
下一节：[03-权限与安全边界](./03-权限与安全边界.md)

## Backend 负责什么

DeepAgents 的内置文件工具会对 backend 发出读写请求。不同 backend 可以提供：

- 文件列表、读取、写入、编辑、搜索。
- 是否持久化。
- 文件是否跨线程共享。
- 文件是否映射到真实磁盘。
- 是否支持 `execute` 命令执行。
- 是否和外部上下文平台同步。

## 常见 backend

| Backend | 数据位置 | 适合场景 | 注意事项 |
| --- | --- | --- | --- |
| `StateBackend` | 当前 LangGraph 状态 | 快速 demo、短会话、测试 | 不适合长期共享 |
| `FilesystemBackend` | 本地目录 | 本地开发、受控工作区 | 需要路径隔离和备份 |
| `StoreBackend` | LangGraph Store | 跨线程记忆、共享上下文 | 依赖 store 配置 |
| `ContextHubBackend` | LangChain Context Hub | 管理外部上下文资源 | 适合平台化知识管理 |
| `CompositeBackend` | 多 backend 路由 | 不同路径不同存储 | 需要清晰路径规划 |
| `LocalShellBackend` | 本地 shell 工作区 | 本地文件读写和执行 | 风险高，只适合受控开发 |
| Sandbox backend | 隔离环境 | 代码执行、文件生成 | 需要沙箱服务或运行时 |

## 默认：`StateBackend`

不传 `backend` 时通常使用状态 backend。文件保存在图状态里：

```python
agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    system_prompt="中间结果写入 /notes/。",
)
```

适合：

- 快速验证。
- 单次任务。
- 不需要真实文件落盘。
- 单元测试。

不适合：

- 文件很大。
- 需要跨线程共享。
- 需要真实文件交付。
- 需要命令执行。

## 本地文件：`FilesystemBackend`

当你希望 Agent 在一个真实目录读写文件时使用：

```python
from deepagents.backends import FilesystemBackend
from deepagents import create_deep_agent

backend = FilesystemBackend(root_dir="./agent-workspace")

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    backend=backend,
    system_prompt="报告写入 /reports/final.md。",
)
```

路径 `/reports/final.md` 会映射到 `./agent-workspace/reports/final.md` 之类的位置。生产使用时要确认：

- `root_dir` 不指向项目根目录或用户主目录。
- 写入目录可以被清理。
- 文件名做了规范化。
- 敏感文件不在可读范围内。
- 配合 `permissions` 限制路径。

## 长期共享：`StoreBackend`

当文件或记忆需要跨线程、跨会话保存时，可以接入 LangGraph Store。

```python
from langgraph.store.memory import InMemoryStore
from deepagents.backends import StoreBackend

store = InMemoryStore()
backend = StoreBackend(store=store, namespace=("deepagents-demo",))

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    store=store,
    backend=backend,
)
```

真实生产环境应使用持久 Store，而不是 `InMemoryStore`。命名空间建议包含应用名、环境、租户或用户：

```python
namespace = ("my-app", "prod", tenant_id, user_id)
```

## 多路径路由：`CompositeBackend`

常见需求：

- `/tmp/` 放状态或临时目录。
- `/workspace/` 映射本地工作区。
- `/memories/` 写入 Store。
- `/artifacts/` 写入沙箱或对象存储。

示意：

```python
from deepagents.backends import CompositeBackend, FilesystemBackend, StoreBackend

backend = CompositeBackend(
    routes={
        "/workspace/": FilesystemBackend(root_dir="./workspace"),
        "/memories/": StoreBackend(store=store, namespace=("memories",)),
    },
    default=FilesystemBackend(root_dir="./scratch"),
)
```

路径路由越复杂，越需要文档化。建议在系统提示词中告诉 Agent 哪些路径对应什么生命周期。

## 本地执行：`LocalShellBackend`

`LocalShellBackend` 允许 Agent 在本地 shell 中读写和执行命令。它对开发很方便，但风险最高。

```python
from deepagents.backends import LocalShellBackend

backend = LocalShellBackend(root_dir="./sandbox-workspace")

agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    backend=backend,
    system_prompt="只能在 /workspace/ 下创建和修改文件。",
)
```

使用建议：

- 只在临时、隔离、可删除的目录中使用。
- 配合 `permissions` 和 `interrupt_on={"execute": True}`。
- 不要让它访问真实凭据、生产代码库或用户主目录。
- 对命令执行设置超时和日志审计。

## Context Hub

Context Hub 适合把外部上下文、记忆、文档或团队规范平台化管理。Agent 可以通过 backend 读取这些资源，而不是把所有资料硬编码进 prompt。

适合：

- 多 Agent 共享团队规则。
- 多项目共享产品资料。
- 文档频繁变化，需要集中维护。
- 希望对上下文资源做版本管理。

## Backend 与权限的关系

Backend 决定“能做什么”，权限决定“允许做什么”。例如：

- `FilesystemBackend` 有能力读写磁盘。
- `FilesystemPermission` 可以限制只能读 `/inputs/**`、写 `/reports/**`。
- `interrupt_on` 可以在写文件前暂停审批。
- 操作系统权限和沙箱才是最后防线。

详见 [权限与安全边界](./03-权限与安全边界.md)。

## 选择路径

原型阶段：

```python
backend = None  # 默认 StateBackend
```

本地生成文件：

```python
backend = FilesystemBackend(root_dir="./agent-workspace")
```

长期记忆：

```python
backend = StoreBackend(store=store, namespace=("app", "user-123"))
```

代码执行：

```python
backend = SandboxBackend(...)  # 选择你部署的沙箱后端
```

## 最佳实践

- 路径命名从第一天开始规范化。
- 临时文件和长期记忆分开。
- 让 Agent 写入 `/reports/` 或 `/artifacts/`，不要随处写。
- 文件权限先收紧，再按需求放开。
- 对写操作、执行操作和外部副作用设置审批。
- 生产系统将 backend 配置放到应用配置，而不是散落在 prompt 中。

