# 05. HITL 人工审批

HITL 是 Human-in-the-loop 的缩写，指在 Agent 执行关键动作前暂停，让人类批准、修改或拒绝。DeepAgents 通过 LangGraph 的 interrupt 机制支持这类流程。

上一节：[04-记忆与Skills](./04-记忆与Skills.md)  
下一节：[06-流式事件与观测](./06-流式事件与观测.md)

## 为什么需要 HITL

Agent 可以自动生成计划和建议，但不应该默认拥有无限行动权。以下动作建议加入审批：

- 发送邮件、短信、聊天消息。
- 修改客户、订单、账单、库存。
- 创建、关闭或升级工单。
- 修改真实文件、提交代码、打开 PR。
- 执行 shell 命令。
- 写入长期记忆。
- 调用高成本外部 API。
- 触发部署、回滚、支付、权限变更。

## 最小审批配置

HITL 需要 checkpointer，因为运行会暂停，之后要恢复。

```python
from langgraph.checkpoint.memory import MemorySaver
from deepagents import create_deep_agent


def send_email(to: str, subject: str, body: str) -> dict:
    """Send an email to an external recipient."""
    return {"ok": True}


agent = create_deep_agent(
    model="openai:gpt-4o-mini",
    tools=[send_email],
    interrupt_on={
        "send_email": True,
        "edit_file": True,
    },
    checkpointer=MemorySaver(),
)
```

调用时使用稳定 `thread_id`：

```python
config = {"configurable": {"thread_id": "approval-demo-001"}}

result = agent.invoke(
    {"messages": [{"role": "user", "content": "给客户发送延期通知"}]},
    config=config,
)
```

当运行触发中断时，应用层读取中断信息，展示给审批人。

## 审批决策

常见决策：

- `approve`：按原参数继续执行。
- `edit`：审批人修改参数后继续。
- `reject`：拒绝该工具调用，让 Agent 调整方案或解释无法执行。

示意：

```python
from langgraph.types import Command

agent.invoke(
    Command(resume={"decisions": [{"type": "approve"}]}),
    config=config,
)
```

不同版本的 resume payload 结构可能变化。核心思想是：应用保存 thread，展示 pending action，人类提交决策，图从中断点恢复。

## 对不同工具使用不同规则

```python
interrupt_on = {
    "send_email": {
        "allowed_decisions": ["approve", "edit", "reject"],
    },
    "deploy_service": {
        "allowed_decisions": ["approve", "reject"],
    },
    "execute": True,
}
```

写邮件允许修改正文；部署只允许批准或拒绝；命令执行默认审批。

## UI 应该展示什么

审批界面至少展示：

- 工具名称。
- 参数摘要。
- Agent 为什么要执行该动作。
- 可能影响范围。
- 可选决策：批准、编辑、拒绝。
- 审批人和时间。
- 原始输入和相关证据链接。

不要只展示一大段 JSON。审批人需要理解风险。

## 工具设计配合审批

工具参数越清晰，审批越容易。

不推荐：

```python
def run_action(payload: dict) -> dict:
    """Run an action."""
```

推荐：

```python
def create_support_ticket(
    customer_id: str,
    severity: str,
    title: str,
    description: str,
    evidence_links: list[str],
) -> dict:
    """Create a support escalation ticket."""
```

审批界面能直接展示字段，而不是让人猜 payload 语义。

## 审批后的 Agent 行为

在系统提示词中规定：

```python
system_prompt = """
如果工具调用被拒绝，不要重复提交同一个请求。
你应该解释影响，提出替代方案，或向用户询问下一步。
如果工具参数被审批人修改，按修改后的参数继续，并在最终答案中说明已采用人工修改。
"""
```

否则 Agent 可能在被拒后反复尝试。

## 生产注意事项

- checkpointer 必须持久化。
- thread_id 要可追踪。
- 审批状态要有超时处理。
- 审批人权限要由应用后端验证。
- 审批记录要写审计日志。
- 参数修改要保留 diff。
- 被拒绝后的 fallback 路径要测试。
- 对外部副作用工具要做到幂等。

## 测试 HITL

准备测试场景：

- 工具调用被批准。
- 工具调用参数被修改。
- 工具调用被拒绝。
- 运行中断后进程重启，再恢复。
- 审批超时。
- 审批人没有权限。
- Agent 在拒绝后是否停止重复请求。

