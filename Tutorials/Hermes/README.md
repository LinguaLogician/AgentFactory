# Hermes Agent 完整中文教程

> 版本说明：本文档基于 2026-05-22 可访问的 Hermes Agent 官方文档整理与扩展，主题特指 Nous Research 的 `Hermes Agent`，即一个带有工具、技能、记忆、MCP、消息网关、定时任务与多执行后端的自学习 AI Agent 框架。

本教程是一套独立教程包，所有内容均位于 `Tutorials/Hermes/` 目录下，不依赖本仓库其它教程文件。你可以按顺序阅读，也可以直接跳到具体主题。

## 学习路线

1. [00-overview/00-README.md](00-overview/00-README.md)：了解 Hermes Agent 是什么、适合哪些场景、整体架构如何分层。
2. [01-getting-started/00-README.md](01-getting-started/00-README.md)：完成安装、模型提供商配置、第一次对话与基础诊断。
3. [02-core-concepts/00-README.md](02-core-concepts/00-README.md)：掌握 CLI、配置、工具集、技能、记忆与上下文文件。
4. [03-usage-patterns/00-README.md](03-usage-patterns/00-README.md)：学习实际工作流，包括文件操作、终端任务、Cron 自动化与并行代理。
5. [04-integrations/00-README.md](04-integrations/00-README.md)：连接消息平台、MCP 服务器、插件、Hooks 与 Nous Tool Gateway。
6. [05-security-ops/00-README.md](05-security-ops/00-README.md)：理解安全边界、部署方式、生产运维与故障排查。
7. [06-projects/00-README.md](06-projects/00-README.md)：跟着三个完整项目把知识串起来。
8. [99-reference/00-README.md](99-reference/00-README.md)：查阅命令速查、配置模板、术语表与官方资料链接。

## 目录结构

```text
Tutorials/Hermes/
├── README.md
├── 00-overview/
├── 01-getting-started/
├── 02-core-concepts/
├── 03-usage-patterns/
├── 04-integrations/
├── 05-security-ops/
├── 06-projects/
└── 99-reference/
```

## 你将学到什么

- 如何安装 Hermes Agent，并在 Linux、macOS、WSL2、Windows 原生和 Termux 场景中选择合适路径。
- 如何配置模型提供商、API Key、OpenAI 兼容端点和本地模型。
- 如何使用 `hermes` CLI、TUI、Slash Commands、会话恢复与多行输入。
- 如何理解 Tools、Toolsets、Skills、Memory、Context Files、MCP、Plugins、Hooks、Cron、Gateway 这些核心概念。
- 如何把 Hermes 作为个人开发助手、团队运维机器人、长期研究自动化系统来落地。
- 如何用 Docker、SSH、Modal、Daytona、Singularity 等后端隔离命令执行。
- 如何规划生产部署的安全边界、权限、日志、密钥与网络策略。

## 推荐环境

```text
操作系统：Linux、macOS、WSL2 或 Windows 原生 PowerShell
Python：3.11+
模型：至少 64K 上下文窗口
可选依赖：Docker、Node.js、ripgrep、ffmpeg、Git
```

官方安装脚本通常会自动处理大部分依赖。本教程仍会解释这些依赖的作用，便于你在企业网络、离线环境或生产服务器上手动排查。

## 阅读约定

- `~/.hermes/` 表示 Hermes 默认的用户数据目录。
- `$HERMES_HOME` 表示你自定义的 Hermes 数据目录。
- `.env` 中放密钥，`config.yaml` 中放非密钥配置。
- 示例中的 Token、Key、用户 ID、Webhook 地址均为占位符，不要直接提交到代码仓库。
- 标有“生产建议”的内容优先用于长期运行、多人可访问、带终端执行能力的部署。

## 下一步

从 [00-overview/01-what-is-hermes.md](00-overview/01-what-is-hermes.md) 开始。
