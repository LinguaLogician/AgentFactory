# 00.02 架构地图

[上一节](01-what-is-hermes.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：学习路线](03-learning-path.md)

Hermes Agent 可以从“入口、上下文、代理循环、工具、状态、集成、扩展、安全”八层来理解。

## 总体结构

```mermaid
flowchart TD
    U["用户或外部事件"] --> I["入口层 CLI/TUI/Gateway/Cron/API/ACP"]
    I --> C["上下文层 SOUL/Memory/Context Files/Sessions"]
    C --> A["Agent Loop"]
    A --> M["模型提供商"]
    A --> T["工具注册表"]
    T --> F["文件与终端"]
    T --> W["Web/浏览器/媒体"]
    T --> P["MCP/插件工具"]
    T --> D["子代理/代码执行/Cron"]
    A --> S["状态存储 SQLite/JSONL/日志/Skills/Memory"]
    S --> C
    A --> R["最终回复或结果交付"]
    R --> U
```

## 入口层

入口层决定用户从哪里与 Hermes 交互。

| 入口 | 说明 | 常见命令 |
| --- | --- | --- |
| Classic CLI | 默认终端交互 | `hermes` |
| TUI | 更现代的终端 UI，支持浮层、鼠标、非阻塞输入 | `hermes --tui` |
| One-shot Chat | 一次性请求，适合脚本 | `hermes chat -q "hello"` |
| Gateway | 长期运行的消息平台网关 | `hermes gateway` |
| Cron | 定时任务，由 Gateway 调度 | `hermes cron list` |
| API Server | OpenAI 兼容 HTTP 接口 | 配置 `API_SERVER_ENABLED=true` |
| ACP/IDE | 编辑器代理协议集成 | 由 IDE 或插件启动 |

入口不同，但底层 Agent Loop、工具系统、会话存储大体一致。

## 上下文层

Hermes 启动一次会话时，会组装模型需要的上下文：

```text
SOUL.md
  -> Agent 身份和语气
Memory
  -> MEMORY.md 与 USER.md 的快照
Project Context
  -> .hermes.md / HERMES.md / AGENTS.md / CLAUDE.md / .cursorrules
Session History
  -> 当前会话历史、工具调用、压缩摘要
User Message
  -> 用户本轮输入和 @ 引用展开内容
```

这些上下文不是随意堆叠的。Hermes 会做扫描、截断、优先级选择和安全检查，避免提示词膨胀或项目文件中的注入内容直接劫持系统提示。

## Agent Loop

Agent Loop 是 Hermes 的核心工作循环：

1. 接收用户消息或任务事件。
2. 组装系统提示、工具列表、上下文和历史。
3. 调用模型。
4. 如果模型请求工具，执行工具并把结果加入上下文。
5. 重复调用模型，直到得到最终回答、达到迭代上限或被用户中断。
6. 保存会话、日志、成本和可能的记忆更新。

伪代码如下：

```python
def run_turn(user_message):
    context = build_context(
        soul="~/.hermes/SOUL.md",
        memory="~/.hermes/memories/",
        project_context=find_project_context(),
        session_history=load_session(),
    )
    tools = load_enabled_tools(platform=current_platform)

    while True:
        response = call_model(context, tools)
        if response.final_text:
            save_session(response)
            return response.final_text

        for tool_call in response.tool_calls:
            result = execute_tool_with_policy(tool_call)
            context.append(result)
```

## 工具层

工具是 Hermes 能行动的原因。典型工具包括：

- `terminal`：运行 shell 命令。
- `read_file`、`write_file`、`patch`：读取、写入、打补丁。
- `web_search`、`web_extract`：搜索与网页提取。
- `browser_navigate`、`browser_click`、`browser_vision`：浏览器自动化。
- `memory`、`session_search`：记忆和历史检索。
- `cronjob`：创建、暂停、运行和删除定时任务。
- `delegate_task`：创建子代理。
- `execute_code`：运行可调用 Hermes 工具的 Python 脚本。
- MCP 工具：从外部 MCP server 动态注册。
- Plugin 工具：从用户插件动态注册。

工具按 Toolset 管理。你可以把 Toolset 理解为权限包。

```bash
hermes chat --toolsets "web,file,terminal"
hermes chat --toolsets "debugging"
hermes tools
```

## 状态层

Hermes 的状态主要在 `~/.hermes/`：

```text
~/.hermes/
├── config.yaml
├── .env
├── auth.json
├── SOUL.md
├── memories/
├── skills/
├── cron/
├── sessions/
├── logs/
└── state.db
```

其中：

- `config.yaml`：模型、终端后端、显示、工具、平台等非密钥配置。
- `.env`：API Key、Token、Webhook secret 等密钥。
- `state.db`：会话元数据和全文检索。
- `sessions/`：部分网关原始 transcript。
- `cron/`：定时任务定义与输出。
- `skills/`：本地可用技能。
- `memories/`：长期记忆。
- `logs/`：错误、网关、运行日志。

## 集成层

Hermes 的集成方式有三类：

1. 入口集成：消息平台、API Server、IDE。
2. 工具集成：MCP、浏览器、搜索、媒体、Home Assistant、Nous Tool Gateway。
3. 行为集成：Plugins、Hooks、Skills、Cron。

这三类可以叠加。例如，一个 Slack Gateway 收到消息后，Hermes 可以读取项目 `AGENTS.md`，调用 GitHub MCP，运行子代理分析 PR，再把结果发送回 Slack。

## 安全层

安全层贯穿整个系统：

- 网关用户授权：allowlist、DM pairing、管理员命令。
- 危险命令审批：`rm -rf`、`sudo`、数据库破坏性操作等需要确认。
- 执行环境隔离：Docker、SSH、Modal、Daytona、Singularity 等终端后端。
- MCP 环境过滤：避免把完整宿主环境暴露给 MCP 子进程。
- 上下文文件扫描：阻止项目文件中的提示注入。
- 路径和输入校验：降低路径穿越和 shell 注入风险。
- 日志和密钥处理：生产中开启审计和必要的脱敏策略。

## 架构设计的关键取舍

Hermes 的设计倾向是“让能力组合起来”，而不是把每个场景硬编码到核心里：

- 可复用知识放 Skills。
- 外部工具放 MCP。
- 项目或团队定制放 Plugins/Hooks。
- 长期自动化放 Cron。
- 高风险执行放隔离后端。
- 多平台交互放 Gateway。

这种结构让 Hermes 既能做个人终端助手，也能成为团队级常驻 Agent。
