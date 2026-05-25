# 02. 代码审查 Agent

本案例构建一个代码审查 Agent：读取变更摘要、测试输出和代码片段，生成风险优先的审查意见。它适合 PR Review、发布前检查和自动化质量门禁。

上一节：[01-研究报告Agent](./01-研究报告Agent.md)  
下一节：[03-企业知识库Agent](./03-企业知识库Agent.md)

## 设计目标

- 先理解变更意图。
- 检查高风险行为回归。
- 优先输出 bug、风险和缺失测试。
- 把长 diff 或测试输出写入 `/notes/`。
- 不自动修改代码，除非用户明确要求。

## 工具定义

```python
from pathlib import Path


def read_pr_diff(pr_id: str) -> dict[str, str]:
    """Read a pull request diff by ID. Returns a unified diff string."""
    # Demo only. Replace with GitHub/GitLab API.
    return {
        "pr_id": pr_id,
        "diff": """
diff --git a/app/billing.py b/app/billing.py
@@
- if amount > 0:
+ if amount >= 0:
     charge(amount)
""",
    }


def read_ci_result(pr_id: str) -> dict:
    """Read CI status and failed test names for a pull request."""
    return {
        "pr_id": pr_id,
        "status": "failed",
        "failed_tests": ["test_zero_amount_is_rejected"],
    }


def read_file_from_repo(path: str) -> str:
    """Read a repository file by relative path."""
    allowed_root = Path("./repo-snapshot").resolve()
    target = (allowed_root / path).resolve()
    if not str(target).startswith(str(allowed_root)):
        return "permission denied"
    if not target.exists():
        return "file not found"
    return target.read_text(encoding="utf-8")
```

## Agent 配置

```python
from deepagents import create_deep_agent
from deepagents.middleware.filesystem import FilesystemPermission

system_prompt = """
你是资深代码审查 Agent。

审查规则：
1. 先识别变更意图和风险区域。
2. 优先报告可能导致行为错误、数据损坏、安全问题或测试缺失的问题。
3. 不要把风格建议放在前面，除非它会导致实际问题。
4. 对每个问题给出文件、位置、原因、影响和建议。
5. 如果没有发现明确问题，说明没有发现阻塞项，并指出剩余风险。
6. 长 diff 和 CI 输出摘要写入 /notes/review-notes.md。
"""

agent = create_deep_agent(
    model="openai:gpt-4o",
    tools=[read_pr_diff, read_ci_result, read_file_from_repo],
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
                "content": "请审查 PR-123，重点关注账单金额和边界条件。",
            }
        ]
    }
)

print(result["messages"][-1].content)
```

## 输出格式建议

可以要求模型遵循代码审查格式：

```text
发现：
1. [P1] 零金额可能被错误扣款
   文件：app/billing.py
   原因：条件从 > 0 改成 >= 0 后，amount=0 会进入 charge。
   影响：可能创建无效扣款记录或触发下游异常。
   建议：恢复 > 0，并保留 test_zero_amount_is_rejected。

开放问题：
- 负数金额在入口层是否已经校验？

剩余风险：
- 未看到完整账单服务上下文。
```

## 加入安全子 Agent

```python
security_reviewer = {
    "name": "security-reviewer",
    "description": "当变更涉及认证、权限、加密、依赖、网络或文件系统时使用。",
    "system_prompt": "你只审查安全风险，按严重度排序。",
    "tools": [read_file_from_repo],
    "model": "openai:gpt-4o",
}

agent = create_deep_agent(
    model="openai:gpt-4o",
    tools=[read_pr_diff, read_ci_result],
    system_prompt="你是主代码审查 Agent。安全相关问题交给 security-reviewer。",
    subagents=[security_reviewer],
)
```

## 生产增强

- 接 GitHub/GitLab MCP 或 API。
- 将审查评论发送前设置 `interrupt_on`。
- 将 PR diff 截断和摘要化，避免上下文超限。
- 对高风险文件增加规则，例如 billing、auth、migration。
- 保存历史审查结论，用于回归学习。
- 用测试集评估误报率和漏报率。

