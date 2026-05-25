# 02-工具注册与 Schema

## 为什么 Schema 很重要

工具调用的可靠性很大程度取决于 Schema。Schema 不只是给模型看的说明，它还是 Harness 校验参数、生成文档、控制权限和构建测试的基础。

## 用 dataclass 定义工具

```python
from dataclasses import dataclass
from typing import Any, Callable

@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]
    risk: str = "read"

@dataclass
class Tool:
    spec: ToolSpec
    handler: Callable[..., Any]
```

## 参数校验

轻量校验示例：

```python
def validate_required(parameters: dict[str, Any], arguments: dict[str, Any]):
    required = parameters.get("required", [])
    for key in required:
        if key not in arguments:
            raise ValueError(f"缺少必填参数：{key}")

def validate_type(parameters: dict[str, Any], arguments: dict[str, Any]):
    type_mapping = {
        "string": str,
        "integer": int,
        "number": (int, float),
        "boolean": bool,
        "object": dict,
        "array": list,
    }

    properties = parameters.get("properties", {})
    for key, value in arguments.items():
        expected = properties.get(key, {}).get("type")
        if expected and not isinstance(value, type_mapping[expected]):
            raise TypeError(f"参数 {key} 类型错误，期望 {expected}")
```

生产环境建议使用成熟 JSON Schema 校验器。轻量校验只适合教程或内部原型。

## 注册表增强版

```python
class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool):
        name = tool.spec.name
        if not name.replace("_", "").isalnum():
            raise ValueError("工具名只能包含字母、数字和下划线")
        if name in self._tools:
            raise ValueError(f"重复工具名：{name}")
        self._tools[name] = tool

    def get(self, name: str) -> Tool:
        try:
            return self._tools[name]
        except KeyError:
            raise KeyError(f"未注册工具：{name}") from None

    def model_schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "name": tool.spec.name,
                "description": tool.spec.description,
                "parameters": tool.spec.parameters,
            }
            for tool in self._tools.values()
        ]

    def execute(self, name: str, arguments: dict[str, Any]):
        tool = self.get(name)
        validate_required(tool.spec.parameters, arguments)
        validate_type(tool.spec.parameters, arguments)
        return tool.handler(**arguments)
```

## 文件读取工具示例

```python
from pathlib import Path

WORKSPACE = Path.cwd().resolve()

def safe_path(path: str) -> Path:
    target = (WORKSPACE / path).resolve()
    if not str(target).startswith(str(WORKSPACE)):
        raise PermissionError("路径越界")
    return target

def read_file(path: str, start_line: int = 1, limit: int = 120) -> dict:
    target = safe_path(path)
    lines = target.read_text(encoding="utf-8").splitlines()

    start = max(start_line - 1, 0)
    selected = lines[start:start + limit]

    return {
        "path": path,
        "start_line": start_line,
        "end_line": start_line + len(selected) - 1,
        "lines": [
            {"line": start_line + index, "text": text}
            for index, text in enumerate(selected)
        ],
    }

read_file_tool = Tool(
    spec=ToolSpec(
        name="read_file",
        description="读取工作区内的 UTF-8 文本文件，返回带行号的片段。",
        risk="read",
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "相对工作区路径"},
                "start_line": {"type": "integer", "description": "起始行，从 1 开始"},
                "limit": {"type": "integer", "description": "最多读取行数"},
            },
            "required": ["path"],
        },
    ),
    handler=read_file,
)
```

## 搜索工具示例

```python
import subprocess

def search_text(pattern: str, path: str = ".") -> dict:
    target = safe_path(path)
    completed = subprocess.run(
        ["rg", "--line-number", "--max-count", "20", pattern, str(target)],
        capture_output=True,
        text=True,
        timeout=10,
    )

    return {
        "ok": completed.returncode in {0, 1},
        "stdout": completed.stdout[:8000],
        "stderr": completed.stderr[:2000],
        "exit_code": completed.returncode,
    }
```

注意：

- 命令参数用列表，不拼接 Shell 字符串。
- 设置超时。
- 限制输出长度。
- 明确允许的命令。

## 工具文档自动生成

注册表可以生成工具说明，注入系统提示词。

```python
def render_tool_docs(registry: ToolRegistry) -> str:
    lines = ["可用工具："]
    for schema in registry.model_schemas():
        lines.append(f"- {schema['name']}: {schema['description']}")
    return "\n".join(lines)
```

这对于模型供应商不支持原生工具调用的场景很有用。

## 工具版本

工具一旦进入生产，建议加版本。

```python
@dataclass(frozen=True)
class ToolSpec:
    name: str
    version: str
    description: str
    parameters: dict[str, Any]
    risk: str = "read"
```

原因：

- Trace 可以复现当时使用的工具行为。
- 评测可以比较不同版本质量。
- 破坏性变更可以平滑迁移。

下一篇：[03-任务计划与执行循环](./03-任务计划与执行循环.md)
