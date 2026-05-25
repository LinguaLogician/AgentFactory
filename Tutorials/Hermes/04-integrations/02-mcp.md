# 04.02 MCP 集成

[上一节](01-messaging-gateway.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：插件与 Hooks](03-plugins-hooks.md)

MCP，即 Model Context Protocol，是一种让 Agent 连接外部工具、资源和提示模板的协议。Hermes 可以把 MCP server 中的工具注册为可调用工具。

## MCP 能带来什么

通过 MCP，Hermes 可以接入：

- GitHub、GitLab、Linear、Jira。
- Postgres、SQLite、Elasticsearch。
- 文件系统、浏览器、搜索服务。
- 公司内部 API。
- 文档、知识库、资源库。
- 自定义业务工具。

MCP 的价值在于：工具逻辑由独立 server 提供，Hermes 只负责发现和调用。

## MCP 基本配置

在 `~/.hermes/config.yaml` 中配置：

```yaml
mcp_servers:
  github:
    command: npx
    args:
      - -y
      - "@modelcontextprotocol/server-github"
    env:
      GITHUB_PERSONAL_ACCESS_TOKEN: ${GITHUB_TOKEN}
```

`.env`：

```bash
GITHUB_TOKEN=ghp_xxxx
```

进入会话后：

```text
/reload-mcp
/tools
```

## stdio server

stdio 是最常见 MCP server 形式：

```yaml
mcp_servers:
  filesystem:
    command: npx
    args:
      - -y
      - "@modelcontextprotocol/server-filesystem"
      - /home/user/workspace
```

适合本地工具、Node/Python 包、内部脚本。

## HTTP server

如果 MCP server 以 HTTP/SSE/Streamable HTTP 暴露：

```yaml
mcp_servers:
  internal_docs:
    url: https://mcp.internal.example.com/mcp
    headers:
      Authorization: Bearer ${INTERNAL_MCP_TOKEN}
```

`.env`：

```bash
INTERNAL_MCP_TOKEN=xxxx
```

适合：

- 团队共享 MCP 服务。
- 需要统一鉴权和审计。
- 不希望每个 Hermes 实例本地启动工具进程。

## 工具过滤

MCP server 可能暴露很多工具。生产中应该只允许必要工具。

允许列表：

```yaml
mcp_servers:
  github:
    command: npx
    args: ["-y", "@modelcontextprotocol/server-github"]
    env:
      GITHUB_PERSONAL_ACCESS_TOKEN: ${GITHUB_TOKEN}
    tools:
      include:
        - list_repositories
        - get_file_contents
        - list_pull_requests
        - get_pull_request
```

排除列表：

```yaml
mcp_servers:
  github:
    command: npx
    args: ["-y", "@modelcontextprotocol/server-github"]
    tools:
      exclude:
        - delete_repository
        - create_or_update_file
```

原则：

- 默认只读。
- 写操作单独启用。
- 删除、发布、生产变更类工具默认禁用。

## 环境变量隔离

不要把完整宿主环境泄露给 MCP 子进程。只传必要变量：

```yaml
mcp_servers:
  jira:
    command: node
    args: ["/opt/mcp/jira-server.js"]
    env:
      JIRA_BASE_URL: https://jira.example.com
      JIRA_TOKEN: ${JIRA_TOKEN}
```

`.env`：

```bash
JIRA_TOKEN=xxxx
```

避免：

```yaml
env: inherit_all
```

除非你非常确定安全边界。

## GitHub MCP 使用示例

提示：

```text
请通过 GitHub MCP 查询当前仓库最近 10 个 open PR。
按风险排序，并标出哪些 PR 缺少测试说明。
不要发布评论。
```

如果允许写评论：

```text
请先生成评论草稿，不要提交。等我确认后再调用 GitHub MCP 发布。
```

## 数据库 MCP 使用示例

只读配置：

```yaml
mcp_servers:
  readonly_postgres:
    command: uvx
    args:
      - mcp-server-postgres
      - postgresql://readonly:${PG_PASSWORD}@db.example.com:5432/app
    tools:
      include:
        - query
```

提示：

```text
请查询过去 24 小时订单失败率。
只能执行 SELECT，不要执行 INSERT、UPDATE、DELETE、DDL。
输出 SQL、结果摘要和不确定点。
```

安全建议：

- 使用只读数据库账号。
- 设置查询超时。
- 限制返回行数。
- 审计所有 SQL。

## 资源与提示模板

MCP 不只提供工具，还可以提供 resources 和 prompt templates。Hermes 可以读取这些资源作为上下文。

示例：

```text
请读取 internal_docs MCP 中的“支付状态机说明”资源，并总结状态迁移。
```

适合：

- 公司内部文档。
- API schema。
- 运行手册。
- 标准提示模板。

## MCP 与 Skills 组合

Skill 定义流程，MCP 提供工具。

示例：

```text
请使用 incident-response 技能。
通过 Grafana MCP 查看延迟指标，通过 Loki MCP 查询错误日志。
不要重启服务。
```

Skill 中可以写：

```markdown
When using Grafana MCP, first inspect dashboard "api-latency".
When querying logs, restrict the time range to the incident window.
```

## 动态重载

修改 MCP 配置后，重新加载：

```text
/reload-mcp
/tools
```

如果 server 无法启动，查看日志：

```bash
tail -n 200 ~/.hermes/logs/errors.log
```

也可以独立运行 MCP server 命令测试：

```bash
npx -y @modelcontextprotocol/server-github
```

## 常见错误

### 工具没出现

检查：

- server 是否启动成功。
- `command` 和 `args` 是否正确。
- Node/Python 依赖是否存在。
- API token 是否有效。
- `tools.include` 是否过窄。
- 会话是否执行过 `/reload-mcp`。

### 权限错误

检查：

- token scope。
- 组织 SSO。
- API endpoint。
- 只读账号权限。

### 工具调用返回太大

处理：

- 限制查询行数。
- 让工具支持分页。
- 让 Hermes 先列目录，再按需读取。
- 对搜索结果只取 top N。

## MCP 安全清单

- 使用最小权限 token。
- 只传必要环境变量。
- 默认启用只读工具。
- 写操作需要人工确认。
- 数据库使用只读账号。
- 远程 MCP 使用 TLS。
- 对内部 MCP 增加鉴权和审计。
- 定期检查启用工具列表。

