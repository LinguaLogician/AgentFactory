# 04.04 Nous Tool Gateway

[上一节](03-plugins-hooks.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一章：安全与运维](../05-security-ops/00-README.md)

Nous Tool Gateway 是 Hermes Agent 生态中的一类托管工具网关。它可以把一些复杂工具能力通过统一服务提供给 Hermes，减少本地安装和维护成本。

## 它解决什么问题

本地工具的痛点：

- 浏览器、搜索、媒体、第三方 API 依赖多。
- 每台机器都要装一堆系统包。
- 企业网络里依赖版本难管理。
- 工具调用需要鉴权、配额、日志。

Tool Gateway 的思路是：

```text
Hermes Agent
  -> Nous Tool Gateway
  -> 托管搜索、浏览器、媒体、外部工具能力
```

你可以把它理解成“远程工具后端”。

## 适合场景

- 本机不方便安装浏览器依赖。
- 需要稳定 Web 搜索和网页提取。
- 需要统一工具调用账单或配额。
- 多个 Hermes 实例共享一套工具服务。
- 服务器环境很轻，不想安装完整桌面依赖。

## 不适合场景

- 数据不能离开内网。
- 需要访问只能在内网解析的服务。
- 需要完全离线。
- 工具调用内容高度敏感，且没有企业协议或自托管。
- 已经有自己的 MCP 工具网关。

## 基础配置思路

通常你需要：

- Nous 账号或 API key。
- Hermes 中启用 gateway provider。
- 配置模型或工具 gateway 的凭据。

示例：

```bash
hermes model
# 选择 Nous Portal 或相关 provider
```

`.env`：

```bash
NOUS_API_KEY=sk-nous-xxxx
```

`config.yaml`：

```yaml
tool_gateway:
  enabled: true
  provider: nous
  api_key_env: NOUS_API_KEY
```

字段可能随版本变化，真实配置以 Hermes 当前文档和 `hermes config` 为准。

## 与本地工具的取舍

| 维度 | 本地工具 | Tool Gateway |
| --- | --- | --- |
| 安装复杂度 | 高 | 低 |
| 内网访问 | 好 | 取决于网络 |
| 数据控制 | 本地可控 | 需要信任服务 |
| 维护成本 | 用户承担 | 服务承担 |
| 延迟 | 本地快或不稳定 | 网络相关 |
| 多实例一致性 | 难 | 好 |

## 与 MCP 的关系

MCP 是开放协议，Tool Gateway 是一种托管工具能力。二者可以共存：

```text
Hermes
  -> Nous Tool Gateway：搜索、浏览器、通用工具
  -> MCP GitHub：代码托管
  -> MCP Postgres：只读数据库
  -> Plugin：内部服务状态
```

选择原则：

- 标准 SaaS 或通用工具：Tool Gateway 或 MCP 都可以。
- 公司内部系统：优先 MCP 或 Plugin。
- 高敏数据：优先内网 MCP。
- 临时个人使用：Tool Gateway 更省事。

## 使用示例：网页研究

提示：

```text
请使用可用 Web 工具研究 Hermes Agent 的 MCP 配置方式。
要求：
- 优先官方文档和 GitHub。
- 输出中文。
- 每条结论给来源链接。
- 不要使用非官方博客作为事实依据。
```

Hermes 可能通过本地 Web 工具，也可能通过 Tool Gateway 完成搜索和提取。

## 使用示例：浏览器检查

提示：

```text
请打开 https://example.com/login，检查页面是否能正常加载。
不要输入真实账号密码。
输出：
- 页面标题
- 是否有登录表单
- 截图或视觉描述
- 发现的问题
```

如果本地没有浏览器依赖，Tool Gateway 可以降低环境复杂度。

## 成本与配额

Tool Gateway 可能产生额外费用或配额消耗。生产中建议：

- 为 Cron 设置合理频率。
- 对网页抓取设置最大页数。
- 对浏览器任务设置超时。
- 给团队机器人设置用户配额。
- 对异常重试设置上限。

配置示例：

```yaml
tool_gateway:
  enabled: true
  provider: nous
  limits:
    max_web_pages_per_task: 20
    browser_timeout_seconds: 60
    max_retries: 2
```

## 安全建议

- 不通过外部 Tool Gateway 处理未获授权的敏感文档。
- 不把内部 URL、token、cookie 发给外部工具。
- 对 Gateway 的日志和审计要求明确。
- 如果使用企业账号，确认数据保留策略。
- 团队机器人中区分普通用户和管理员工具权限。

## 故障排查

```bash
hermes doctor
hermes config
tail -n 100 ~/.hermes/logs/errors.log
```

检查：

- API key 是否配置。
- 账号是否有权限。
- 配额是否耗尽。
- 网络是否能访问 gateway。
- 工具是否在 `/tools` 中可见。
- 是否被工具过滤规则禁用。

## 最佳实践

- 个人快速上手：可先使用 Tool Gateway。
- 生产内网：优先自建 MCP 或 Plugin。
- 研究任务：限制来源和页数。
- Cron：设置静默规则和配额。
- Gateway：按用户/频道限制可用工具。

