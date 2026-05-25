# 05.03 故障排查

[上一节](02-production-deployment.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一章：综合项目](../06-projects/00-README.md)

排查 Hermes 问题时，先确定问题发生在哪一层：CLI、模型、配置、工具、Gateway、Cron、MCP、终端后端还是系统服务。

## 总排查流程

```text
1. 最小 CLI 测试
2. 配置与模型检查
3. 日志检查
4. 工具可见性检查
5. 具体入口检查：Gateway/Cron/MCP
6. 执行环境检查：terminal backend
7. 生产服务检查：systemd/docker/network
```

命令：

```bash
hermes --version
hermes doctor
hermes config
hermes config check
hermes chat -q "只回复 OK"
```

## 场景一：CLI 能打开，但模型调用失败

症状：

- 401/403。
- model not found。
- context length too small。
- rate limit。

检查：

```bash
hermes model
hermes config
grep -E "OPENROUTER|OPENAI|NOUS|ANTHROPIC|GEMINI" ~/.hermes/.env
```

修复：

- 重新运行 `hermes model`。
- 检查 key 对应的 provider。
- 更换可用模型。
- 降低请求频率或配置 fallback。
- 手动设置 context length。

## 场景二：工具没有出现

会话内：

```text
/tools
```

命令行：

```bash
hermes tools
hermes config
```

检查：

- 工具集是否启用。
- 平台是否限制工具。
- MCP 是否加载成功。
- 插件是否启用。
- 当前会话是否需要 `/reload-mcp`。

示例：

```yaml
tools:
  enabled_toolsets:
    - file
    - web
    - terminal
```

## 场景三：终端命令失败

症状：

- 依赖找不到。
- 权限拒绝。
- Docker 启动失败。
- SSH 连接失败。

检查：

```bash
hermes config
docker ps
docker run --rm hello-world
which node
which python3
```

如果 systemd 中失败，检查服务环境：

```bash
systemctl cat hermes-gateway
journalctl -u hermes-gateway -n 200
```

修复方向：

- 配置 `terminal.shell_init_files`。
- 修复 Docker 权限。
- 使用低权限 SSH key。
- 给容器镜像安装必要依赖。
- 增加 timeout。

## 场景四：Gateway 不响应

检查：

```bash
hermes gateway status
tail -n 200 ~/.hermes/logs/gateway.log
journalctl -u hermes-gateway -n 200
```

常见原因：

- Bot token 错误。
- 服务没启动。
- 用户不在 allowlist。
- 频道不在 allowed_channels。
- 平台权限不足。
- 模型 provider 调用失败。

定位方法：

1. 先前台运行 `hermes gateway`。
2. 给 bot 发一条简单消息。
3. 看 gateway log 是否收到事件。
4. 如果收到但无回复，查模型和工具错误。
5. 如果没收到，查平台 token、权限、网络。

## 场景五：Cron 不执行

检查：

```bash
hermes cron status
hermes cron list
hermes gateway status
tail -n 200 ~/.hermes/logs/gateway.log
```

常见原因：

- Gateway 没运行。
- schedule 写错或时区误解。
- 任务已执行完。
- delivery 目标无效。
- 任务返回 `[SILENT]`。
- provider 出错。

手动触发：

```bash
hermes cron run <job-id>
```

查看输出：

```bash
find ~/.hermes/cron/output -type f | sort | tail -n 10
```

## 场景六：MCP server 启动失败

检查：

```bash
node --version
npx --version
uv --version
hermes config
tail -n 200 ~/.hermes/logs/errors.log
```

会话内：

```text
/reload-mcp
/tools
```

独立运行：

```bash
npx -y @modelcontextprotocol/server-github
```

常见原因：

- Node/Python 不在服务 PATH。
- token 未传入。
- server 包名错误。
- HTTP endpoint 无法访问。
- tools include/exclude 过滤错误。

## 场景七：上下文或记忆导致奇怪行为

让 Hermes 解释上下文来源：

```text
请说明你本轮读取了哪些上下文文件、技能和记忆。不要执行工具。
```

检查文件：

```bash
ls ~/.hermes/memories
find . -maxdepth 3 \( -name '.hermes.md' -o -name 'AGENTS.md' -o -name 'CLAUDE.md' -o -name 'HERMES.md' \)
```

修复：

- 删除过期记忆。
- 缩短项目上下文文件。
- 修改 `SOUL.md` 中冲突指令。
- 陌生仓库先检查 prompt injection。

## 场景八：升级后配置坏了

```bash
hermes backup
hermes config check
hermes config migrate
hermes doctor
```

查看变更：

```bash
diff -u ~/.hermes/config.yaml.bak ~/.hermes/config.yaml
```

如果生产服务：

```bash
sudo systemctl restart hermes-gateway
sudo systemctl status hermes-gateway
journalctl -u hermes-gateway -f
```

## 场景九：成本或 token 消耗过高

检查：

```text
/usage
```

优化：

- 缩短上下文文件。
- 避免把大目录一次性加入 @ 引用。
- 使用 Skills 的 progressive disclosure。
- Cron 任务限制搜索页数。
- Gateway 中设置用户/频道配额。
- 低风险摘要任务使用更便宜模型。
- 大任务拆成阶段。

## 场景十：文件被改坏

第一步：不要继续扩大修改。

```text
暂停。请只总结刚才修改了哪些文件，不要再动手。
```

检查：

```bash
git status
git diff
```

如果 Hermes 有检查点：

```text
/rollback
```

如果使用 Git：

```bash
git diff > /tmp/hermes-bad-change.patch
```

不要急着 `git reset --hard`，除非你确定没有其它用户修改。

## 故障报告模板

```text
问题描述：
发生时间：
Hermes 版本：
操作系统：
启动方式：
HERMES_HOME：
模型 provider：
终端 backend：
是否使用 Gateway/Cron/MCP：
复现命令或提示词：
关键日志：
已尝试修复：
```

隐去：

- API Key。
- Token。
- 个人信息。
- 私有 URL。
- 数据库连接串。

## 快速命令速查

```bash
hermes doctor
hermes config
hermes config check
hermes config migrate
hermes model
hermes tools
hermes sessions list
hermes gateway status
hermes cron status
hermes cron list
```

