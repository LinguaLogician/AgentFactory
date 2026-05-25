# 02.03 工具与工具集

[上一节](02-configuration-profiles.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：技能系统](04-skills.md)

Hermes 的工具系统决定 Agent 能做什么。Tool 是单个动作，Toolset 是一组工具的集合，Terminal Backend 决定命令在哪里执行。

## Tool、Toolset、Backend 的关系

```text
Tool
  单个能力，例如 read_file、terminal、web_search。

Toolset
  一组工具，例如 file、web、terminal、debugging、home_assistant。

Backend
  某类工具的实际执行环境，例如 terminal.backend = docker。
```

示例：

```bash
hermes chat --toolsets "file,web" -q "读取 README 并搜索官方文档"
```

这里 Hermes 可以读文件和搜索 Web，但不能运行终端命令。

## 查看工具

```bash
hermes tools
```

会话内：

```text
/tools
```

如果启用了 MCP、插件或 Gateway 平台工具，这里会看到更多动态工具。

## 常见工具类别

| 类别 | 常见用途 |
| --- | --- |
| File | 读写文件、打补丁、目录扫描 |
| Terminal | 运行 shell、测试、构建、Git |
| Web | 搜索、网页提取、下载信息 |
| Browser | 打开网页、点击、截图、视觉识别 |
| Memory | 读写长期记忆 |
| Session | 搜索历史会话 |
| Cron | 创建和管理定时任务 |
| Delegate | 启动子代理并行工作 |
| Media | 图像、音频、视频处理 |
| MCP | 外部 MCP server 工具 |
| Plugin | 本地插件注册的工具 |

## 启用工具集

一次性指定：

```bash
hermes chat --toolsets "file,web,terminal" -q "分析项目并运行测试"
```

配置默认工具集：

```yaml
tools:
  enabled_toolsets:
    - file
    - web
    - terminal
    - memory
```

只读场景建议：

```bash
hermes chat --toolsets "file,web" -q "只读分析这个项目"
```

代码修改场景：

```bash
hermes chat --toolsets "file,terminal" -q "定位测试失败并提出修复"
```

研究场景：

```bash
hermes chat --toolsets "web,file,memory" -q "研究这个主题并更新长期笔记"
```

## 终端后端

终端后端决定 `terminal` 工具在哪里运行。

| 后端 | 说明 | 适合场景 |
| --- | --- | --- |
| local | 宿主机本地 shell | 个人低风险任务 |
| docker | Docker 容器 | 隔离代码执行 |
| ssh | 远程主机 | 远程服务器任务 |
| modal | 云端短生命周期执行 | 弹性计算 |
| daytona | 云开发环境 | 沙箱开发 |
| singularity | HPC/科研环境 | 集群或受限容器 |

生产建议：不要让公共或团队 Gateway 直接使用 `local` 后端。

## local 后端

```yaml
terminal:
  backend: local
  shell: /bin/bash
  timeout_seconds: 120
```

优点：

- 简单。
- 能直接访问当前工作目录和本机工具。

风险：

- 模型可以请求影响宿主机的命令。
- 错误命令可能改动真实文件。
- 多用户 Gateway 场景尤其危险。

适合个人本机、明确可控的小任务。

## docker 后端

```yaml
terminal:
  backend: docker
  docker:
    image: python:3.12-bookworm
    workdir: /workspace
    network: bridge
    mount_current_dir: true
  timeout_seconds: 180
```

切换：

```bash
hermes config set terminal.backend docker
```

优点：

- 文件系统、网络、进程隔离更好。
- 可以为不同任务准备不同镜像。
- 更适合 Gateway、Cron、代码执行。

注意：

- 如果挂载当前目录，容器仍能修改挂载文件。
- 需要显式控制 Docker socket，不要随便把 `/var/run/docker.sock` 暴露给 Agent。
- 镜像中的依赖要提前准备。

## SSH 后端

```yaml
terminal:
  backend: ssh
  ssh:
    host: build-agent.internal.example.com
    user: hermes
    port: 22
    key_path: ~/.ssh/hermes_ed25519
    workdir: /home/hermes/workspace
```

适合：

- 把高风险命令放到专门机器。
- 使用企业已有堡垒机或跳板。
- 远程构建和测试。

安全建议：

- 使用低权限用户。
- 使用只允许必要命令的 shell 或容器。
- 对 SSH key 设置独立生命周期。

## 命令审批

Hermes 会对危险命令进行审批或阻断，尤其是删除、提权、系统修改、数据库破坏性操作。

你可以让 Agent 先解释命令：

```text
执行任何删除、迁移、重置命令前，先输出命令、风险和替代方案，等待我确认。
```

配置示例：

```yaml
security:
  require_approval_for_dangerous_commands: true
  command_allowlist:
    - git status
    - git diff
    - pytest
    - npm test
    - pnpm test
```

谨慎使用：

```bash
hermes --yolo
```

`--yolo` 适合临时沙箱实验，不适合真实项目和生产 Gateway。

## 文件工具使用建议

让 Hermes 修改代码时，最好限定范围：

```text
允许修改：
- src/auth/**
- tests/auth/**

不要修改：
- package-lock.json
- 数据库迁移文件
- CI 配置
```

要求先展示计划：

```text
先只读分析，列出将修改的文件和原因。等我确认后再修改。
```

要求补丁粒度小：

```text
请做最小修改，不要重构无关模块。每次修改后运行相关测试。
```

## Web 与 Browser 工具

Web 工具适合文本搜索和网页提取：

```text
请搜索 Hermes Agent 官方文档中 MCP 的最新配置方式，并给出链接。
```

Browser 工具适合交互页面：

```text
请打开本地 http://localhost:3000，检查登录按钮是否可点击，并截屏说明问题。
```

安全建议：

- 不要让浏览器工具自动提交付款、删除账号、发布生产公告。
- 不要把敏感 token 粘贴进第三方网页。
- 对需要登录的网站使用最小权限账号。

## 子代理工具

`delegate_task` 可以让 Hermes 创建子代理并行处理独立任务。例如：

```text
请并行完成：
1. 子代理 A 只读分析前端路由。
2. 子代理 B 只读分析后端认证。
3. 主代理汇总风险，不修改文件。
```

子代理适合：

- 大型代码库多模块审查。
- 多个独立研究主题。
- 文档、测试、配置分开分析。

不适合：

- 多个代理同时修改同一文件。
- 需要强一致性的迁移。
- 下一步被某个结果强阻塞的小任务。

## 代码执行工具

`execute_code` 允许 Agent 写 Python 脚本来调用 Hermes 工具，适合重复或批量任务。

示例思路：

```python
async def main(ctx):
    files = await ctx.tools.glob("src/**/*.py")
    results = []
    for path in files:
        text = await ctx.tools.read_file(path)
        if "TODO" in text:
            results.append(path)
    return {"todo_files": results}
```

适合：

- 批量扫描。
- 数据格式转换。
- 多工具流程编排。

风险：

- 代码执行能力很强，应放在隔离后端。
- 需要限制网络、文件系统和密钥暴露。

## 工具选择原则

- 能只读就先只读。
- 能用文件工具就不要让终端执行复杂 shell。
- 能用官方 API/MCP 就少解析网页。
- 能用隔离后端就不要直接用本机。
- Gateway 和 Cron 默认收紧工具集。
- 高风险任务要求 Agent 先输出计划和命令。
