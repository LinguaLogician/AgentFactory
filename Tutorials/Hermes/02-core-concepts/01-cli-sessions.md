# 02.01 CLI、TUI 与会话

[返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：配置与 Profiles](02-configuration-profiles.md)

Hermes 的日常入口主要是终端。理解 CLI、TUI、Slash Commands 和 Session，是高效使用 Hermes 的第一步。

## 三种使用形态

| 形态 | 命令 | 适合场景 |
| --- | --- | --- |
| 交互 CLI | `hermes` | 普通终端对话 |
| TUI | `hermes --tui` | 长任务、文件附件、非阻塞输入、多面板体验 |
| One-shot | `hermes chat -q "..."` | 脚本、自动化、CI、临时查询 |

示例：

```bash
hermes
hermes --tui
hermes chat -q "读取当前目录结构并总结"
```

## 常用启动参数

```bash
# 恢复最近会话
hermes --continue
hermes -c

# 恢复指定会话
hermes --resume 20260225_143052_abcd12
hermes -r 20260225_143052_abcd12

# 恢复指定标题
hermes --resume "weekly research"
hermes -c "weekly research"

# 指定模型
hermes --model "openrouter/anthropic/claude-sonnet-4.6"

# 指定工具集
hermes --toolsets "web,file,terminal"

# 预加载技能
hermes -s github-pr-workflow

# 使用 TUI
hermes --tui
```

## 会话是什么

一次 Hermes 会话包括：

- 用户消息。
- 模型响应。
- 工具调用和结果。
- 文件检查点。
- 会话标题。
- token 使用情况。
- 可能的压缩摘要。

会话数据通常保存在 `~/.hermes/` 下，并由 SQLite 和 transcript 文件共同管理。

## 会话命令

查看会话列表：

```bash
hermes sessions list
```

在会话中设置标题：

```text
/title refactor-auth-module
```

恢复：

```bash
hermes --continue
hermes --resume refactor-auth-module
```

搜索旧会话可以借助会话搜索工具，也可以让 Hermes 自己使用 `session_search`。

示例提示：

```text
请搜索我最近关于“gateway allowlist”的会话，总结当时的配置结论。
```

## Slash Commands 速览

| 命令 | 用途 |
| --- | --- |
| `/help` | 帮助和命令说明 |
| `/model` | 查看/切换模型 |
| `/tools` | 查看当前工具 |
| `/skills` | 管理技能 |
| `/new` | 新会话 |
| `/reset` | 重置当前会话 |
| `/save` | 保存对话 |
| `/title` | 设置标题 |
| `/usage` | token 和上下文使用 |
| `/compact` | 手动压缩上下文 |
| `/rollback` | 恢复文件检查点 |
| `/reasoning` | 设置推理强度 |
| `/voice` | 语音相关能力 |
| `/background` | 后台任务 |
| `/reload-mcp` | 重新加载 MCP 工具 |

命令格式示例：

```text
/reasoning high
/title mcp-github-debug
/background 每小时检查这个 API 是否返回 200
```

## TUI 快捷使用

TUI 适合长时间使用：

- 输入框、状态栏、历史区域更清晰。
- 支持附件和图片预览。
- 支持鼠标和浮层。
- 工具调用期间可以继续输入。
- 更适合 Gateway 或多任务状态观察。

推荐命令：

```bash
hermes --tui
```

如果 TUI 有显示问题，退回经典 CLI：

```bash
hermes --classic
```

或者检查终端：

```bash
echo "$TERM"
```

## 多行任务模板

长任务建议包含目标、范围、约束、输出格式、验收标准。

```text
目标：
请分析当前仓库的测试失败原因。

范围：
- 只查看 src/ 和 tests/。
- 不修改文件。

约束：
- 可以运行测试。
- 不要执行网络请求。

输出：
- 按可能性排序列出原因。
- 每个原因引用相关文件。
- 给出下一步最小修改建议。

验收：
- 如果无法定位，请说明还需要哪些日志或命令。
```

## @ 引用

Hermes 支持在提示中引用文件、目录、URL、Git diff 等上下文。具体可用形式随版本变化，常见模式如下：

```text
请阅读 @file:README.md，并总结安装步骤。
```

```text
请只分析 @folder:src/auth 目录，不要查看其它模块。
```

```text
请根据 @git:diff 生成本次修改的 PR 描述。
```

```text
请提取 @url:https://example.com/docs 的关键 API 参数。
```

建议：

- 引用大目录前先说明要找什么。
- 引用 URL 时要求 Hermes 摘要而不是全文搬运。
- 引用 diff 时要求按风险、测试、兼容性输出。

## 文件检查点与回滚

Hermes 修改文件前通常会创建检查点。你可以在会话中：

```text
/rollback
```

典型用法：

```text
请先保存当前检查点，然后只修改配置解析相关文件。
```

如果修改不理想：

```text
/rollback
```

生产建议：重要仓库仍应使用 Git 分支，不要只依赖工具检查点。

## One-shot 的脚本化用法

```bash
summary="$(hermes chat -q '用中文总结 README.md，最多 8 条')"
printf "%s\n" "$summary"
```

生成周报草稿：

```bash
hermes chat -q "
读取 git log --since='7 days ago' 的结果，
生成中文周报草稿。
不要修改文件。
"
```

在 CI 中做只读检查：

```bash
hermes chat \
  --toolsets "file,terminal" \
  -q "运行测试并总结失败，不要修改文件。"
```

CI 场景要特别小心：

- 明确只读还是可写。
- 禁用不必要工具。
- 不把密钥暴露给模型或日志。
- 对失败结果设置明确退出策略。

## 良好会话习惯

- 每个主题使用单独会话。
- 开始复杂任务时先 `/title`。
- 让 Hermes 先读和计划，再修改。
- 修改前明确“允许改哪些文件”。
- 长任务中途用 `/usage` 看上下文。
- 任务完成后要求它总结“改了什么、怎么验证、还有什么风险”。

