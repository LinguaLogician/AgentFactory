# Harness 完整教程

> 本教程位于 `Tutorials/Harness`，是一个独立的 Harness 学习资料集，不依赖本仓库其他教程或代码。

## 教程定位

这里的 Harness 指 **AI Agent Harness / Harness Engineering**：围绕大模型构建的一层工程外壳，用来把“会生成文本的模型”组织成“能持续完成任务的 Agent”。它通常包含提示词、工具、状态、记忆、权限、沙箱、执行循环、观测、评测、恢复、人类审批、多 Agent 编排等能力。

一个简化公式是：

```text
Agent = Model + Harness
```

模型提供推理与生成能力，Harness 负责把模型连接到真实任务环境，并用确定性的工程手段提升可控性、可观测性和可靠性。

## 适合读者

- 想系统理解 Agent 为什么不只是一次模型调用的开发者。
- 想搭建企业内部 Coding Agent、Research Agent、自动化运营 Agent 的工程团队。
- 已经使用过 Agent SDK，但希望掌握状态、工具、记忆、评测和上线治理的人。
- 想比较 Pydantic AI Harness、LangChain/DeepAgents、AWS AgentCore Harness 等思路的架构师。

## 学习路径

建议按编号顺序阅读：

1. [01-基础概念](./01-基础概念/README.md)：先理解 Harness 的边界、价值和最小循环。
2. [02-核心架构](./02-核心架构/README.md)：拆解模型适配、工具、状态、权限、观测。
3. [03-工程实现](./03-工程实现/README.md)：用 Python 逐步实现一个轻量 Harness。
4. [04-高级能力](./04-高级能力/README.md)：加入多 Agent、长期记忆、MCP/Skills、人类审批和评测。
5. [05-生产化](./05-生产化/README.md)：关注安全、部署、CI、成本、性能和事故处理。
6. [06-示例与模板](./06-示例与模板/README.md)：复用项目模板、配置模板、评测模板。
7. [07-参考资料](./07-参考资料/README.md)：查术语、FAQ、检查清单与外部资料。

## 与其他概念的区别

| 概念 | 重点 | 与 Harness 的关系 |
| --- | --- | --- |
| LLM | 生成文本、推理、调用工具参数 | 被 Harness 调度的核心能力 |
| Agent | 面向目标持续行动的系统 | Harness 是 Agent 除模型外的工程部分 |
| Agent SDK | 提供 Agent 开发 API 的库 | SDK 可以实现 Harness 的一部分 |
| Workflow | 预定义步骤流转 | Harness 可以包含 Workflow，也可以支持动态循环 |
| Context Engineering | 组织上下文进入模型 | 是 Harness 的关键工作之一 |
| Eval Harness | 评测执行器 | 是 Harness 质量控制的一部分 |
| Harness.io | DevOps 平台产品 | 名称相同，但本教程不以 Harness.io 为主线 |

## 本教程的代码约定

文档中的示例以 Python 为主，尽量只使用标准库和少量通用接口，方便迁移到任意模型供应商。

示例采用三层设计：

```text
应用层：任务入口、用户界面、API
Harness 层：循环、状态、工具、权限、观测、评测
模型层：OpenAI-compatible、本地模型、云模型或测试用 FakeModel
```

## 推荐阅读顺序

如果你时间有限，可以先读这五篇：

- [什么是 Harness](./01-基础概念/01-什么是Harness.md)
- [最小可用 Harness](./01-基础概念/03-最小可用Harness.md)
- [工具系统](./02-核心架构/02-工具系统.md)
- [Python 最小实现](./03-工程实现/01-Python最小Harness.md)
- [生产化检查清单](./07-参考资料/02-生产化检查清单.md)

如果你要直接做项目，可以从模板开始：

- [完整项目模板](./06-示例与模板/01-完整项目模板.md)
- [Coding Agent 模板](./06-示例与模板/02-CodingAgent模板.md)
- [评测集模板](./06-示例与模板/05-评测集模板.md)

## 版本说明

本文档生成时间：2026-05-22。Agent Harness 是快速发展的领域，具体库 API 可能变化，但本文重点放在可迁移的架构原则与工程模式上。
