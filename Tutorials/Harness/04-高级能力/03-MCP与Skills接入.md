# 03-MCP 与 Skills 接入

## MCP 与 Skills 在 Harness 中的位置

Harness 需要工具和能力。MCP 与 Skills 是两种常见扩展方式：

- MCP：让 Agent 通过标准协议访问外部工具、资源和提示。
- Skills：把某类任务的操作步骤、约束、脚本、模板沉淀成可复用能力包。

它们都可以接入 Harness 的工具层，但关注点不同。

## MCP 适合什么

MCP 更适合把外部系统封装成标准接口：

- 数据库。
- 文件系统。
- Git 服务。
- 浏览器。
- 工单系统。
- 企业知识库。
- 云平台 API。

Harness 视角：

```text
Harness ToolRegistry
  ├─ Local Tool
  ├─ HTTP Tool
  └─ MCP Tool Adapter
        ├─ list_tools
        ├─ call_tool
        ├─ list_resources
        └─ read_resource
```

## MCP 工具适配器伪代码

```python
class McpToolAdapter:
    def __init__(self, client):
        self.client = client

    def discover_tools(self) -> list[Tool]:
        mcp_tools = self.client.list_tools()
        return [
            Tool(
                spec=ToolSpec(
                    name=f"mcp_{tool.name}",
                    description=tool.description,
                    parameters=tool.input_schema,
                    risk=infer_risk(tool),
                ),
                handler=lambda **kwargs: self.client.call_tool(tool.name, kwargs),
            )
            for tool in mcp_tools
        ]
```

实际实现时要注意闭包变量绑定，建议用工厂函数：

```python
def make_mcp_handler(client, tool_name):
    def handler(**kwargs):
        return client.call_tool(tool_name, kwargs)
    return handler
```

## Skills 适合什么

Skills 适合把“怎么做好某类任务”沉淀下来：

- 代码审查流程。
- 生成 PPT 的步骤。
- 数据清洗模板。
- 安全扫描规范。
- 前端视觉验收方法。
- 某业务域的操作手册。

Skill 可以包含：

- 说明文档。
- 脚本。
- 模板。
- 示例输入输出。
- 校验清单。

## Skill 作为 Harness 能力

Harness 可以把 Skill 变成上下文或工具。

### 作为上下文

```python
def load_skill_instruction(skill_name: str) -> str:
    return skill_store.read(f"{skill_name}/SKILL.md")

messages.insert(1, {
    "role": "system",
    "content": load_skill_instruction("code_review"),
})
```

### 作为工具

```python
def run_skill_script(skill_name: str, script: str, args: dict):
    path = skill_store.resolve_script(skill_name, script)
    return sandbox.run_script(path, args)
```

## 能力发现

Harness 可以根据任务选择能力。

```python
def select_capabilities(goal: str) -> list[str]:
    if "审查" in goal or "review" in goal.lower():
        return ["code_review"]
    if "PPT" in goal or "slides" in goal.lower():
        return ["slides"]
    return []
```

更高级的做法是用检索或模型分类，但最终启用哪些能力仍应由策略层控制。

## 安全边界

接入 MCP 和 Skills 时要注意：

- 外部 MCP Server 是否可信。
- 工具 Schema 是否过宽。
- Skill 脚本是否可审计。
- 是否会读取敏感资源。
- 是否会执行高风险动作。
- 工具权限是否按用户隔离。

建议：

```text
发现能力 → 安全扫描 → 风险标记 → 注册工具 → 策略层授权 → Trace 记录
```

## 组合示例

一个 Coding Harness 可以组合：

```text
基础工具：
- search_code
- read_file
- apply_patch
- run_tests

MCP 工具：
- github_get_issue
- jira_update_ticket

Skills：
- code_review
- frontend_visual_check
- release_note_writer
```

执行时：

```python
capabilities = select_capabilities(goal)
context = [load_skill_instruction(name) for name in capabilities]
tools = base_tools + discover_allowed_mcp_tools(user)
```

下一篇：[04-人类介入与审批流](./04-人类介入与审批流.md)
