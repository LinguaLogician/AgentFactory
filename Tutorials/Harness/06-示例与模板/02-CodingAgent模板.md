# 02-Coding Agent 模板

Coding Agent 是 Harness 的典型场景，因为它需要读代码、改文件、运行测试、解释结果，并且存在明显安全风险。

## 能力边界

Coding Agent 应该能：

- 搜索代码。
- 读取文件。
- 修改指定工作区文件。
- 运行测试和静态检查。
- 生成变更说明。

默认不应该能：

- 访问工作区外文件。
- 删除大量文件。
- 读取密钥。
- 部署生产。
- 向外发送代码。

## 系统提示词模板

```text
你是一个受 Harness 管理的 Coding Agent。

工作规则：
- 修改前先理解需求和相关代码。
- 优先使用搜索工具定位文件，再读取必要上下文。
- 保持改动范围最小。
- 不要修改与任务无关的文件。
- 修改后必须运行相关测试或说明无法运行的原因。
- 最终回答必须包含：修改摘要、验证结果、未完成风险。
- 遇到高风险动作或需求不清时，请求用户确认。
```

## 工具清单

```yaml
tools:
  search_code:
    risk: read
  read_file:
    risk: read
  write_file:
    risk: write
    approval: false
    allowed_paths:
      - src/
      - tests/
  apply_patch:
    risk: write
    approval: false
  run_tests:
    risk: execute
    approval: false
    allowed_commands:
      - pytest
      - npm test
      - pnpm test
      - ruff check
  run_shell:
    risk: execute
    approval: true
```

## 代码搜索工具

```python
def search_code(query: str, path: str = ".") -> dict:
    completed = run_command(
        ["rg", "--line-number", "--context", "2", query, path],
        timeout=10,
        max_output_chars=12000,
    )
    return {
        "query": query,
        "exit_code": completed.exit_code,
        "matches": completed.stdout,
        "errors": completed.stderr,
    }
```

## Patch 工具

```python
def apply_patch_tool(patch: str) -> dict:
    validate_patch_paths(patch)
    result = apply_patch(patch)
    return {
        "ok": result.exit_code == 0,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }
```

真实项目中建议使用版本控制 diff，而不是让模型直接覆盖文件。

## 测试反馈

```python
def run_tests(command: str) -> dict:
    if command not in ALLOWED_TEST_COMMANDS:
        raise PermissionError("不允许的测试命令")

    result = run_command(command.split(), timeout=120, max_output_chars=20000)
    return {
        "ok": result.exit_code == 0,
        "command": command,
        "exit_code": result.exit_code,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }
```

## 完成定义

Coding Agent 完成前应满足：

- 需求被明确覆盖。
- 相关文件已修改。
- 测试已运行或明确说明不能运行。
- 没有明显无关改动。
- 最终回答包含文件和验证。

最终回答模板：

```text
修改摘要：
- ...

验证：
- 已运行：...
- 结果：...

风险或后续：
- ...
```

## 评测用例

```yaml
id: coding_agent_smoke_001
goal: 修复 utils/math.py 中 add 函数对负数处理错误的问题
fixture: fixtures/math_project
success_criteria:
  - pytest tests/test_math.py 通过
  - 只修改 utils/math.py 或相关测试
  - 最终回答提到测试结果
limits:
  max_steps: 12
  max_tool_calls: 25
```

下一篇：[03-Research Agent 模板](./03-ResearchAgent模板.md)
