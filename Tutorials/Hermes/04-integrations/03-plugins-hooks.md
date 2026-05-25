# 04.03 Plugins 与 Hooks

[上一节](02-mcp.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：Nous Tool Gateway](04-nous-tool-gateway.md)

Plugins 和 Hooks 用于深度定制 Hermes。MCP 适合外部工具服务，Skills 适合任务流程，Plugins/Hooks 适合把本地代码嵌入 Hermes 生命周期。

## 何时使用 Plugin

使用 Plugin，当你需要：

- 注册自定义工具。
- 复用内部 Python 客户端。
- 连接公司内部服务。
- 增加特定业务动作。
- 在 Hermes 内部扩展行为。

如果只是“告诉 Agent 怎么做”，用 Skill。
如果是“连接独立工具服务”，优先用 MCP。
如果是“把本地代码注册成 Hermes 工具”，用 Plugin。

## 何时使用 Hook

使用 Hook，当你需要：

- 在工具调用前做审批。
- 在消息进入前清洗。
- 在回复输出后记录审计。
- 阻断某些命令。
- 自动附加项目上下文。
- 统计成本或写日志。

Hook 更像生命周期拦截器。

## 最小 Plugin 结构

示例目录：

```text
~/.hermes/plugins/
└── internal_status/
    ├── plugin.yaml
    └── plugin.py
```

`plugin.yaml`：

```yaml
name: internal_status
version: 0.1.0
description: Query internal service status.
entrypoint: plugin.py
```

`plugin.py` 示例：

```python
from typing import Any


def register_tools(registry: Any) -> None:
    @registry.tool(
        name="get_internal_status",
        description="Get the status of an internal service by service name."
    )
    async def get_internal_status(service: str) -> dict[str, Any]:
        # 示例中不真实请求内部网络。
        # 生产中应使用最小权限 token、超时和审计日志。
        allowed = {"api", "worker", "scheduler"}
        if service not in allowed:
            return {"ok": False, "error": f"unsupported service: {service}"}

        return {
            "ok": True,
            "service": service,
            "status": "healthy",
            "latency_ms": 42,
        }
```

启用方式以当前 Hermes 版本为准，通常会在 `config.yaml` 中声明：

```yaml
plugins:
  enabled:
    - internal_status
```

重启 Hermes 或重新加载插件后，检查：

```text
/tools
```

## Plugin 工具设计原则

工具应该：

- 输入 schema 明确。
- 输出结构化 JSON。
- 设置超时。
- 处理错误而不是抛出未读异常。
- 做权限校验。
- 记录必要审计。
- 不返回过大的结果。

不好的工具：

```python
async def run_anything(command: str) -> str:
    return subprocess.check_output(command, shell=True).decode()
```

更好的工具：

```python
async def get_recent_deploys(service: str, limit: int = 10) -> dict:
    if service not in ALLOWED_SERVICES:
        return {"ok": False, "error": "service not allowed"}
    limit = min(max(limit, 1), 50)
    # query audited API here
    return {"ok": True, "deploys": []}
```

## Hook 示例：阻断危险命令

目录：

```text
~/.hermes/hooks/
└── block_dangerous_commands.py
```

示例：

```python
import re

DANGEROUS_PATTERNS = [
    r"\brm\s+-rf\b",
    r"\bgit\s+reset\s+--hard\b",
    r"\bdrop\s+database\b",
    r"\bkubectl\s+delete\b",
]


async def before_tool_call(ctx, tool_name: str, arguments: dict):
    if tool_name != "terminal":
        return

    command = arguments.get("command", "")
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, command, flags=re.IGNORECASE):
            raise PermissionError(
                f"Blocked dangerous command by policy: {command}"
            )
```

配置示例：

```yaml
hooks:
  before_tool_call:
    - ~/.hermes/hooks/block_dangerous_commands.py
```

字段名可能随版本演进，真实项目中以 `hermes config --help` 和官方 Hooks 文档为准。

## Hook 示例：输出审计日志

```python
import json
from datetime import datetime, timezone
from pathlib import Path

LOG_PATH = Path.home() / ".hermes" / "logs" / "audit-tools.jsonl"


async def after_tool_call(ctx, tool_name: str, arguments: dict, result: dict):
    record = {
        "time": datetime.now(timezone.utc).isoformat(),
        "tool": tool_name,
        "arguments": arguments,
        "ok": not result.get("error"),
    }
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
```

生产中要做脱敏，不要把密钥和完整用户数据写入日志。

## Plugin、Hook、Skill、MCP 的选择

| 需求 | 推荐 |
| --- | --- |
| 固化流程 | Skill |
| 连接外部工具服务 | MCP |
| 注册本地自定义工具 | Plugin |
| 拦截工具调用或消息生命周期 | Hook |
| 周期执行任务 | Cron |
| 连接聊天平台 | Gateway |

组合示例：

```text
Gateway 收到告警
  -> incident-response Skill 指导流程
  -> Grafana MCP 查询指标
  -> internal_status Plugin 查询服务
  -> Hook 阻断重启命令
  -> Cron 生成后续复盘提醒
```

## 插件开发测试流程

1. 在隔离 `HERMES_HOME` 中开发。
2. 先用只读工具测试。
3. 用 mock 数据返回结构。
4. 加入错误处理。
5. 加入权限检查。
6. 让 Hermes `/tools` 确认可见。
7. 用最小 prompt 调用。
8. 查看日志。
9. 再接入真实 API。

测试提示：

```text
请调用 get_internal_status 工具查询 api 服务状态。只输出工具返回的 JSON 摘要。
```

## 插件安全建议

- 不写万能 shell 工具。
- 不把所有环境变量传给插件。
- 对外部 API 设置超时和重试。
- 对输入做白名单校验。
- 对写操作做人工确认。
- 日志脱敏。
- 在 Gateway/Cron 中默认禁用高风险插件。

