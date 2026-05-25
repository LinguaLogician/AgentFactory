# 05. 安全与运维

Hermes 可以读文件、执行命令、连接消息平台和外部工具，所以安全不是附加主题，而是使用 Hermes 的基本功。

## 本章目录

1. [01-security-model.md](01-security-model.md)：用户授权、危险命令审批、容器隔离、上下文扫描与 SSRF 防护。
2. [02-production-deployment.md](02-production-deployment.md)：生产部署拓扑、服务化运行、日志、备份与更新。
3. [03-troubleshooting.md](03-troubleshooting.md)：诊断命令、常见故障、定位顺序和修复策略。

## 最小安全基线

- 生产网关必须显式配置允许用户，不要开放给所有人。
- 让终端执行在 Docker、SSH、Modal、Daytona 或 Singularity 这类隔离后端中运行。
- 密钥只放在 `.env` 或专用密钥管理系统中。
- 定期审计 `command_allowlist`、`~/.hermes/logs/` 和启用的插件。

[上一章](../04-integrations/00-README.md) | [返回总目录](../README.md) | [下一章](../06-projects/00-README.md)
