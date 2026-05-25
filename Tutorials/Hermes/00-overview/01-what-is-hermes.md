# 00.01 Hermes Agent 是什么

[返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：架构地图](02-architecture-map.md)

## 定位

Hermes Agent 是 Nous Research 开源的 AI Agent 框架。它不是单纯的聊天 UI，也不是只绑定某个 IDE 的代码补全工具，而是一个可以在终端、消息平台、IDE、API 服务和定时任务中运行的自治代理系统。

它的核心目标是让模型不仅“回答问题”，还可以：

- 读取和修改文件。
- 执行终端命令。
- 调用 Web 搜索、浏览器、图像、语音、MCP、Home Assistant 等工具。
- 通过 Skills 加载特定任务的操作方法。
- 通过 Memory 和 Session Search 跨会话保存重要经验。
- 通过 Cron 执行长期自动化任务。
- 通过 Gateway 在 Telegram、Discord、Slack、Signal、WhatsApp、Email、Teams 等平台中工作。
- 通过子代理并行处理独立任务。

可以把 Hermes 理解为一套“Agent 运行时”：模型只是推理核心，Hermes 负责把模型与工具、权限、上下文、记忆、执行环境和交互界面连接起来。

## 与普通聊天机器人的区别

普通聊天机器人通常围绕“输入文本 -> 模型回答”运转。Hermes 的运行方式更接近下面的循环：

```text
用户目标
  -> 构造系统提示、项目上下文、记忆和会话历史
  -> 模型判断下一步
  -> 调用工具，例如 read_file、terminal、web_search、delegate_task
  -> 读取工具结果
  -> 继续推理或给出最终答复
  -> 保存会话、可能更新记忆或技能
```

因此，Hermes 特别适合需要多步骤、可验证、会使用外部工具的任务。例如：

- 分析一个代码仓库并提出修复方案。
- 在隔离容器里运行测试、修改文件并解释结果。
- 每天定时抓取新闻、生成摘要并发到 Slack。
- 在 Telegram 里充当个人远程工作代理。
- 连接公司内部 MCP 服务，查询数据库或内部 API。
- 把常见运维流程写成 Skill，让 Agent 按固定流程执行。

## 主要能力地图

| 能力 | 说明 | 典型用途 |
| --- | --- | --- |
| CLI/TUI | 终端交互界面，支持多行输入、Slash Commands、会话恢复 | 日常使用、开发、调试 |
| Tools | 模型可调用的函数，例如终端、文件、搜索、浏览器 | 执行具体动作 |
| Toolsets | 工具集合，可按平台、会话、任务启用或禁用 | 控制权限和场景 |
| Skills | 按需加载的任务说明、脚本和参考资料 | 固化复杂工作流 |
| Memory | `MEMORY.md` 与 `USER.md` 保存关键长期信息 | 记住偏好和环境 |
| Context Files | `.hermes.md`、`AGENTS.md`、`CLAUDE.md` 等项目规则 | 让 Agent 遵守项目约定 |
| MCP | 连接外部工具服务器 | GitHub、数据库、内部 API |
| Gateway | 连接消息平台 | 团队机器人、移动端控制 |
| Cron | 定时执行任务 | 周报、监控、周期性研究 |
| Delegation | 创建子代理并行处理任务 | 多主题研究、大型代码审查 |
| Plugins/Hooks | 自定义工具、生命周期逻辑、守卫规则 | 企业集成、审计、策略控制 |

## 适合 Hermes 的任务

Hermes 适合“目标明确、步骤可拆、需要工具、可以验证”的任务：

```text
请在这个仓库中定位登录失败的原因，运行相关测试，给出最小修复，并说明改动。
```

```text
每天 9 点检查指定 RSS 源，筛出 AI Agent 相关内容，摘要后发到 Telegram。
```

```text
连接 GitHub MCP，列出本周未合并的安全相关 PR，按风险排序。
```

## 不适合直接交给 Hermes 的任务

以下任务需要谨慎处理，通常要先收紧工具集、使用容器或让人审批：

- 未审查的生产数据库写操作。
- 大范围删除、迁移、重命名文件。
- 使用管理员权限修改系统服务。
- 自动读取大量敏感文件。
- 在公共群聊中开放终端工具。
- 让模型自由决定付款、交易或高风险业务动作。

## Hermes 与模型提供商的关系

Hermes 自身不是大模型。它可以连接多种模型提供商或 OpenAI 兼容接口，包括 Nous Portal、OpenRouter、OpenAI、Anthropic、Gemini、Qwen、DeepSeek、Bedrock、本地 Ollama/vLLM/SGLang 等。

关键点：

- Hermes 需要足够大的上下文窗口。官方快速开始强调至少 64K token 上下文窗口。
- 你可以通过 `hermes model` 管理提供商和模型。
- 密钥和普通配置分开存放：密钥进入 `~/.hermes/.env`，非密钥配置进入 `~/.hermes/config.yaml`。
- 本地模型可用，但需要自己确保上下文长度、工具调用能力、速度和稳定性。

## 最小心智模型

学习 Hermes 时，记住四句话就够了：

1. Hermes 是 Agent 运行时，不只是聊天壳。
2. Tools 决定它能做什么，Toolsets 决定在哪些场景能做。
3. Skills、Memory、Context Files 决定它知道什么、遵守什么、长期记住什么。
4. Gateway、Cron、MCP、Plugins 决定它如何进入真实工作系统。

## 下一步

继续阅读 [02-architecture-map.md](02-architecture-map.md)，了解 Hermes 内部组件如何协作。

