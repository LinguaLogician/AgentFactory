# 01.02 第一次运行

[上一节](01-installation.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：模型提供商配置](03-provider-config.md)

## 启动方式

Hermes 有经典 CLI 和现代 TUI 两种终端界面。它们共享会话、配置、Slash Commands 和工具。

```bash
# 经典 CLI
hermes

# 推荐尝试的现代 TUI
hermes --tui

# 一次性问题
hermes chat -q "你好，请用三句话介绍 Hermes Agent"
```

第一次启动时，你通常会看到欢迎信息、当前模型、可用工具和已安装技能。

## 第一个提示词

不要一开始就给复杂任务。先确认模型、工具、会话都能工作。

```text
请检查当前工作目录，告诉我这里看起来像什么类型的项目，并给出 5 个要点。
```

或者：

```text
请不要修改任何文件。只读取当前目录结构，判断项目入口可能在哪里。
```

观察点：

- Hermes 是否成功调用模型。
- 是否能读取当前目录。
- 是否能正确区分“只读”和“修改文件”。
- 是否能在多轮对话中保持上下文。

## 恢复最近会话

退出后，使用：

```bash
hermes --continue
hermes -c
```

恢复特定会话：

```bash
hermes --resume 20260225_143052_a1b2c3
hermes -r 20260225_143052_a1b2c3
```

按标题恢复：

```bash
hermes --resume "auth refactor"
hermes -c "auth refactor"
```

在会话中设置标题：

```text
/title auth refactor
```

查看会话：

```bash
hermes sessions list
```

## Slash Commands

在交互界面输入 `/` 会出现命令补全。常用命令：

| 命令 | 用途 |
| --- | --- |
| `/help` | 查看帮助 |
| `/model` | 查看或切换模型 |
| `/tools` | 查看当前可用工具 |
| `/skills browse` | 浏览技能 |
| `/new` 或 `/reset` | 新建会话 |
| `/save` | 保存当前对话 |
| `/title <name>` | 设置会话标题 |
| `/usage` | 查看 token 和上下文使用 |
| `/reasoning high` | 调整推理强度 |
| `/voice on` | 开启语音输入相关能力 |
| `/rollback` | 查看或恢复文件检查点 |
| `/background <prompt>` | 后台运行一个任务 |

示例：

```text
/tools
/model
/title hermes-first-test
/usage
```

## 多行输入

长任务建议使用多行输入：

```text
请完成一个只读代码审查：

目标：
- 找出认证模块的潜在风险。
- 不修改任何文件。
- 输出按严重程度排序。

验收标准：
- 每个问题都要引用文件路径。
- 如果没有明显问题，请说明剩余风险。
```

常见换行按键：

- `Alt+Enter`
- `Ctrl+J`
- `Shift+Enter`，取决于终端是否支持独立序列。

TUI 中还可以使用编辑器编辑长输入：

```text
Ctrl+G
Ctrl+X Ctrl+E
```

## 中断与改向

当 Hermes 正在工作时，你可以发送新消息改变方向。典型用法：

```text
先暂停，不要继续修改。只总结目前发现的内容。
```

在 CLI 中也可以使用 `Ctrl+C`。在消息平台中，默认行为通常是新消息中断当前任务，也可以配置为 queue 或 steer，详见 [../04-integrations/01-messaging-gateway.md](../04-integrations/01-messaging-gateway.md)。

## 单次命令模式

脚本或 CI 中常用：

```bash
hermes chat -q "列出当前目录中最重要的 5 个文件，不要修改任何内容"
```

指定模型：

```bash
hermes chat --model "openrouter/google/gemini-3-flash-preview" -q "解释这个仓库的结构"
```

指定工具集：

```bash
hermes chat --toolsets "web,file" -q "读取 README 并搜索相关官方文档"
```

预加载技能：

```bash
hermes -s github-pr-workflow
hermes chat -s github-pr-workflow -q "帮我准备一个草稿 PR"
```

## 第一次验证任务

建议按这个顺序验证：

```bash
hermes chat -q "只回复 OK"
hermes chat -q "当前目录下有哪些文件？只列出前 10 个。"
hermes --continue
```

然后在交互界面中输入：

```text
/tools
/usage
/title first-hermes-session
```

如果都正常，说明你的基础环境可用了。

## 新手常见误区

### 一上来就让 Hermes 改大量文件

先让它只读分析，再让它提出方案，最后再批准修改。这样可以减少误改。

推荐提示：

```text
先不要改文件。请阅读相关代码，列出你打算修改的文件和原因，等我确认后再动手。
```

### 把密钥直接发给模型

密钥应该使用：

```bash
hermes config set OPENROUTER_API_KEY sk-or-...
```

而不是写进对话、项目文件或 Git。

### 忽略会话标题

当你开始长期使用 Hermes，会话很多。及时设置标题可以让恢复和搜索容易很多。

```text
/title weekly-news-automation
```

## 下一步

继续阅读 [03-provider-config.md](03-provider-config.md)，完成模型提供商和密钥配置。

