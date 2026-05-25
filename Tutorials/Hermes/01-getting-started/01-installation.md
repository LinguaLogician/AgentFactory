# 01.01 安装 Hermes Agent

[返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：第一次运行](02-first-run.md)

## 平台支持概览

| 平台 | 推荐方式 | 说明 |
| --- | --- | --- |
| Linux | 官方安装脚本 | 最推荐，适合本地和服务器 |
| macOS | 官方安装脚本 | 适合个人开发环境 |
| WSL2 | 官方安装脚本 | Windows 用户推荐走 WSL2 |
| Windows 原生 | PowerShell 安装脚本 | 早期 beta，适合尝鲜；生产和重度开发仍建议 WSL2 |
| Android Termux | 官方脚本自动识别 | 会走 Termux 专用依赖路径 |
| Docker | 镜像运行或终端后端 | 可用于隔离或部署 |

如果你在 Windows 上使用本教程，建议优先使用 WSL2。PowerShell 原生安装已提供早期 beta 入口，但许多 Unix 风格开发工具、容器和 shell 初始化逻辑在 WSL2 下仍更顺。

## 快速安装

Linux、macOS、WSL2 和 Termux 可以使用官方脚本：

```bash
curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash
```

Windows 原生 PowerShell 早期 beta 安装：

```powershell
iex (irm https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.ps1)
```

安装后刷新 shell：

```bash
source ~/.bashrc
# 或
source ~/.zshrc
```

验证：

```bash
hermes --version
hermes doctor
```

## 安装布局

常见安装后文件分布如下：

```text
~/.local/bin/hermes
~/.hermes/
├── hermes-agent/
├── config.yaml
├── .env
├── SOUL.md
├── memories/
├── skills/
├── sessions/
└── logs/
```

你需要区分两类目录：

- Hermes 代码目录：通常在 `~/.hermes/hermes-agent/`。
- Hermes 数据目录：通常就是 `~/.hermes/`，包含配置、密钥、记忆、会话和技能。

如果设置了 `HERMES_HOME`，数据目录会被重定向：

```bash
export HERMES_HOME="$HOME/.hermes-work"
hermes doctor
```

这对多实例、多 profile 或服务化部署很有用。

## 依赖说明

官方安装脚本会尽量自动安装或准备依赖。你仍然应该知道它们的作用：

| 依赖 | 用途 |
| --- | --- |
| Python 3.11+ | Hermes 主运行时 |
| Git | 安装、更新、技能和代码任务 |
| uv | Python 包管理和虚拟环境 |
| Node.js | 浏览器、部分 MCP、WhatsApp bridge、前端相关工具 |
| ripgrep | 快速搜索文件 |
| ffmpeg | 语音和音频格式处理 |
| Playwright/Chromium | 浏览器自动化 |
| Docker | 可选，隔离终端后端 |

手动检查：

```bash
python3 --version
git --version
node --version
rg --version
ffmpeg -version
docker --version
```

并不是每个依赖都必须预装。很多情况下安装脚本会处理，但生产服务器和企业镜像经常需要手动准备。

## 跳过浏览器依赖

如果服务器只跑文本、终端、文件、MCP、Cron，不需要浏览器自动化，可以跳过浏览器安装：

```bash
curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash -s -- --skip-browser
```

后续需要浏览器时再补装相应依赖。

## 非 sudo 用户安装

如果你把 Hermes 跑在专门的低权限用户下，例如 `hermes` service account，安装脚本可以在没有 sudo 的情况下工作。但浏览器依赖中的系统库可能需要管理员预先安装。

Debian/Ubuntu 示例：

```bash
sudo npx playwright install-deps chromium
```

然后切换到低权限用户执行安装：

```bash
curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash
```

确保 `~/.local/bin` 在 PATH 中：

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

## Docker 的两种用法

Hermes 和 Docker 有两个不同关系：

1. Hermes 本体运行在 Docker 容器中。
2. Hermes 本体运行在宿主机，但终端命令在 Docker sandbox 中执行。

第一种适合部署，第二种适合安全隔离。很多个人用户先在宿主机安装 Hermes，再配置：

```bash
hermes config set terminal.backend docker
```

更完整的 Docker 终端后端配置见 [../02-core-concepts/03-tools-toolsets.md](../02-core-concepts/03-tools-toolsets.md)。

## 常见安装问题

### `hermes: command not found`

通常是 PATH 没刷新：

```bash
source ~/.bashrc
# 或重新打开终端
```

检查：

```bash
ls ~/.local/bin/hermes
echo "$PATH"
```

如果 PATH 没有 `~/.local/bin`：

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

### Python 版本过旧

Hermes 需要 Python 3.11+。如果手动安装时报错：

```bash
python3 --version
```

Ubuntu/Debian 示例：

```bash
sudo apt update
sudo apt install python3.12 python3.12-venv
```

macOS 示例：

```bash
brew install python@3.12
```

### 配置缺失或升级后异常

```bash
hermes config check
hermes config migrate
hermes doctor
```

### 终端工具找不到 `node`、`nvm`、`pyenv`

Hermes 会构造一个会话环境快照。有些 shell 初始化只写在 `~/.zshrc` 或 `~/.bashrc`，服务化运行时可能不会读到。

可以在 `~/.hermes/config.yaml` 中指定额外初始化文件：

```yaml
terminal:
  shell_init_files:
    - ~/.bashrc
    - ~/.zshrc
    - ~/.nvm/nvm.sh
```

## 安装后检查清单

```bash
hermes --version
hermes doctor
hermes config
hermes model
```

你应该确认：

- `hermes` 命令可执行。
- `hermes doctor` 没有关键错误。
- `~/.hermes/` 已创建。
- `~/.hermes/config.yaml` 和 `~/.hermes/.env` 能被写入。
- 至少完成一个模型提供商配置。
