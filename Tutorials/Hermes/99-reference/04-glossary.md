# 99.04 术语表

[上一节](03-source-links.md) | [返回本章目录](00-README.md) | [总目录](../README.md)

## Agent

能基于目标、上下文和工具进行多步推理与行动的系统。Hermes Agent 中的 Agent 可以聊天、调用工具、修改文件、运行命令和管理任务。

## Agent Loop

Agent 的运行循环：构造上下文、调用模型、执行工具、读取结果、继续推理，直到完成任务。

## CLI

命令行界面。Hermes 的基础入口是 `hermes`。

## TUI

终端用户界面。比传统 CLI 更像一个终端应用，通常支持面板、浮层、鼠标、附件等能力。

## Slash Command

会话内以 `/` 开头的命令，例如 `/model`、`/tools`、`/usage`、`/rollback`。

## Session

一次会话，包含消息、工具调用、结果、标题、检查点和上下文压缩信息。

## Tool

模型可调用的动作，例如读取文件、运行终端命令、搜索网页、调用 MCP server。

## Toolset

一组工具的集合，用于按场景控制能力和权限。例如 `file`、`web`、`terminal`。

## Terminal Backend

终端工具的实际执行环境，例如 `local`、`docker`、`ssh`、`modal`、`daytona`、`singularity`。

## Skill

可复用任务流程包，通常包含 `SKILL.md`、脚本、参考资料和模板。适合固定工作流。

## Progressive Disclosure

渐进披露。Skill 只在 `SKILL.md` 放核心说明，大资料放到 references，需要时再读取，避免上下文膨胀。

## Memory

长期记忆，用于保存用户偏好、环境信息、长期事实和项目经验。

## USER.md

用户偏好记忆文件，适合保存语言、风格、工作习惯等。

## MEMORY.md

长期事实记忆文件，适合保存稳定环境、团队流程、长期结论。

## SOUL.md

定义 Agent 身份、语气和长期行为偏好的文件。

## Context File

项目上下文文件，例如 `.hermes.md`、`AGENTS.md`、`CLAUDE.md`。用于告诉 Agent 项目命令、约定和限制。

## MCP

Model Context Protocol。用于让 Agent 连接外部工具服务器、资源和提示模板的协议。

## MCP Server

提供 MCP 工具、资源或提示模板的进程或 HTTP 服务。

## Plugin

Hermes 的本地扩展代码，用于注册自定义工具或扩展内部行为。

## Hook

生命周期拦截器，可以在消息、工具调用、输出等节点前后执行逻辑。

## Gateway

消息网关。把 Hermes 接入 Telegram、Discord、Slack、Signal、WhatsApp、Email、Teams 等平台。

## Cron

定时任务系统。让 Hermes 按自然语言计划周期执行任务并投递结果。

## Delegation

委派。主 Agent 创建子代理并行完成独立任务。

## Sub-agent

子代理。由主代理启动，执行独立任务并返回结果。

## Tool Gateway

托管工具网关，例如 Nous Tool Gateway。把搜索、浏览器、媒体等工具能力作为远程服务提供给 Hermes。

## Approval

审批机制。对危险命令或敏感操作要求用户确认。

## Allowlist

允许列表。Gateway、命令、MCP 工具等场景中用于明确允许谁或什么可以访问。

## Sandbox

沙箱。隔离执行环境，降低终端命令或代码执行对宿主机的风险。

## HERMES_HOME

Hermes 数据目录环境变量。用于指定配置、密钥、日志、会话、技能、记忆的位置。

## Provider

模型提供商，例如 OpenRouter、OpenAI、Anthropic、Nous Portal、本地 OpenAI 兼容 endpoint。

## Context Length

模型上下文窗口长度。Hermes Agent 类型任务通常需要较大的上下文窗口。

## Fallback Provider

备用模型提供商。主 provider 失败时用于继续完成任务。

## [SILENT]

Cron 任务中常用的静默标记。表示任务正常但不需要发送通知。
