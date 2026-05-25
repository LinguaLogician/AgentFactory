# 04-Harness 与主流实现

## Harness 是模式，不只是某个库

Harness 首先是一种工程分层：模型在中间，外部系统负责上下文、工具、执行、限制、观测和评测。因此不同平台和框架都会以不同方式实现 Harness。

你可以：

- 使用现成 Agent 框架。
- 在现有应用里自建轻量 Harness。
- 采用云厂商托管 Harness。
- 混合使用：框架负责循环，自建层负责权限、评测和业务工具。

## 常见实现类型

| 类型 | 代表 | 适合场景 | 注意点 |
| --- | --- | --- | --- |
| 轻量自研 Harness | 自己写循环和工具层 | 需求明确、希望强控制 | 需要自己补观测和评测 |
| Agent SDK | Pydantic AI、LangGraph、Semantic Kernel 等 | 快速开发 Agent 应用 | 要理解框架抽象边界 |
| Capability Harness | Pydantic AI Harness 等 | 复用记忆、Guardrail、上下文管理等能力 | 关注版本变化和能力成熟度 |
| Deep Agent Harness | DeepAgents、Coding Agent 框架 | 长任务、代码修改、文件系统任务 | 权限和运行环境要认真治理 |
| 托管 Harness | AWS AgentCore Harness 等 | 希望云端托管运行、会话、追踪 | 成本、区域、厂商绑定需要评估 |

## Pydantic AI Harness 思路

Pydantic AI Harness 把 Harness 看作 Agent 的能力库：核心 Agent 循环保留在 Pydantic AI 中，而记忆、Guardrails、上下文管理、文件系统访问、代码执行、多 Agent 编排等更独立的能力可以放在 Harness 包里快速演进。

这种分层适合学习：

```text
Agent Core：模型、Provider、基础循环、基础 Capability/Hook
Harness：可插拔能力，如记忆、文件、代码执行、上下文压缩、Guardrail
业务层：你的任务、工具、数据和权限规则
```

## LangChain / Deep Agent 思路

LangChain 生态常把 Harness 拆成模型、工具、状态图、Middleware、子 Agent、Tracing、评测等组合。它强调复杂目标拆解、并行委派、工具执行和可观测性。

在这种思路下，Harness 常常是：

```text
Graph / Runtime
  ├─ Model Node
  ├─ Tool Node
  ├─ Middleware
  ├─ State
  ├─ Subagent
  └─ Trace / Eval
```

适合需要复杂编排、可视化追踪、多节点工作流的团队。

## 云厂商托管 Harness 思路

托管 Harness 把运行时、会话、日志、模型调用、工具配置、权限角色等放到云平台。优势是启动快、部署和观测较完整；代价是需要接受平台抽象和区域、权限、成本约束。

典型使用方式：

```bash
agentcore create --name myresearchagent --model-provider bedrock
agentcore deploy
agentcore invoke --harness myresearchagent --session-id "..."
```

这类平台适合企业快速验证 Agent，但生产前仍需要明确：

- 工具权限和 IAM 边界。
- 会话数据保存策略。
- 审计日志保留周期。
- 失败重试和幂等策略。
- 与内部系统的网络连接方式。

## 自研 Harness 的价值

即使使用成熟框架，也建议保留一层业务 Harness，因为框架无法完全理解你的组织约束。

业务 Harness 可以负责：

- 公司内部工具注册。
- 权限审批和审计。
- 项目上下文注入。
- 统一日志格式。
- 任务评测集。
- 成本和速率限制。
- 失败降级策略。

## 选型建议

| 问题 | 建议 |
| --- | --- |
| 只是验证 Agent 概念 | 轻量自研或 Agent SDK |
| 要构建长期演进的内部平台 | 自研业务 Harness + 框架核心 |
| 任务主要是代码修改 | 重点关注文件系统、安全沙箱、测试反馈 |
| 任务主要是研究搜索 | 重点关注检索、引用、去重和事实校验 |
| 任务会执行真实业务动作 | 重点关注权限、审批、幂等、审计 |
| 团队缺少运维资源 | 可评估托管 Harness |

## 本教程采用的路线

本教程不会绑定某个库，而是先实现一个可理解的轻量 Harness，再把高级能力映射到主流实现上。这样你可以把知识迁移到任意框架：

```text
先理解模式 → 再实现最小版本 → 再接入框架或平台 → 最后生产化治理
```

下一章：[02-核心架构](../02-核心架构/README.md)
