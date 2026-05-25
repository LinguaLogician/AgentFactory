# 02 配置与 CLI

本仓库的配置集中在 `config.py`，命令行入口集中在 `cli.py`。这两个文件决定了 Agent 如何读取模型、密钥、超时设置，以及用户如何从终端启动不同场景。

## 1. RuntimeSettings

配置对象：

```python
@dataclass(frozen=True)
class RuntimeSettings:
    agent_model: str
    timeout_seconds: float
    user_agent: str
    github_token: str | None
    github_repository: str | None
    slack_webhook_url: str | None
```

设计优点：

- 配置字段集中可见。
- `frozen=True` 避免运行时意外修改。
- 类型标注让调用方更清晰。

## 2. load_settings

```python
def load_settings() -> RuntimeSettings:
    return RuntimeSettings(
        agent_model=os.getenv("AGENT_MODEL", "openai:gpt-5.4"),
        timeout_seconds=float(os.getenv("HTTP_TIMEOUT_SECONDS", "20")),
        user_agent=os.getenv("HTTP_USER_AGENT", "deepagents-scenarios/0.1"),
        github_token=_empty_to_none(os.getenv("GITHUB_TOKEN")),
        github_repository=_empty_to_none(os.getenv("GITHUB_REPOSITORY")),
        slack_webhook_url=_empty_to_none(os.getenv("SLACK_WEBHOOK_URL")),
    )
```

这里做了三类配置：

- 模型配置：`AGENT_MODEL`。
- HTTP 配置：超时和 User-Agent。
- 外部服务配置：GitHub token、目标仓库、Slack webhook。

## 3. .env 加载位置

```python
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")
```

`config.py` 位于：

```text
src/deepagents_workshop/config.py
```

`parents[2]` 会回到：

```text
DeepAgents/
```

所以 `.env` 应放在：

```text
DeepAgents/.env
```

## 4. 模型密钥检查

```python
def require_configured_model_key(settings: RuntimeSettings) -> None:
    required_by_prefix = {
        "openai:": "OPENAI_API_KEY",
        "anthropic:": "ANTHROPIC_API_KEY",
    }
    for prefix, env_name in required_by_prefix.items():
        if settings.agent_model.startswith(prefix) and not os.getenv(env_name):
            raise RuntimeError(
                f"{env_name} is required for AGENT_MODEL={settings.agent_model}. "
                f"Set it in {PROJECT_ROOT / '.env'}."
            )
```

这个检查让配置错误在启动时暴露，而不是等到 Agent 调用模型时才失败。

如果你增加新的模型提供商，也可以扩展映射：

```python
required_by_prefix = {
    "openai:": "OPENAI_API_KEY",
    "anthropic:": "ANTHROPIC_API_KEY",
    "google_genai:": "GOOGLE_API_KEY",
}
```

前提是你的 LangChain 模型标识和依赖支持该提供商。

## 5. CLI 结构

`build_parser()` 使用 argparse 创建子命令：

```python
parser = argparse.ArgumentParser(prog="deepagents-run")
subparsers = parser.add_subparsers(dest="command", required=True)

release = subparsers.add_parser("release", help="Analyze release readiness")
add_release_args(release)

stream_release = subparsers.add_parser("stream-release", help="Stream release readiness analysis")
add_release_args(stream_release)

field = subparsers.add_parser("field", help="Build a field operations plan")
field.add_argument("--place", required=True)
field.add_argument("--mission", required=True)
field.add_argument("--days", type=int, default=3)

review = subparsers.add_parser("review", help="Run an incident review with human approval")
review.add_argument("--repo", required=True)
review.add_argument("--incident", required=True)
review.add_argument("--days", type=int, default=14)
```

`main()` 负责分发：

```python
if args.command == "release":
    run_release(args)
elif args.command == "stream-release":
    run_stream_release(args)
elif args.command == "field":
    run_field(args)
elif args.command == "review":
    run_review(args)
```

## 6. release 参数复用

`release` 和 `stream-release` 参数一致，因此抽成：

```python
def add_release_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--repo", required=True, help="Repository in owner/name form")
    parser.add_argument("--package", dest="package_name")
    parser.add_argument("--topic", required=True)
    parser.add_argument("--days", type=int, default=14)
```

这种复用适合“同一业务任务，不同运行模式”的场景。

## 7. 项目脚本 run_case.ps1

```powershell
param(
  [Parameter(ValueFromRemainingArguments = $true)]
  [string[]]$CaseArgs
)

$root = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = Join-Path $root "src"

Push-Location $root
try {
  conda run -n deepagents-lab python -m deepagents_workshop.cli @CaseArgs
} finally {
  Pop-Location
}
```

关键点：

- `ValueFromRemainingArguments` 允许把所有后续参数转交给 Python CLI。
- `PYTHONPATH` 指向 `src`，方便源码运行。
- `Push-Location` 保证工作目录在 `DeepAgents`。
- `finally` 确保运行后回到原目录。

## 8. 新增 CLI 命令模板

假设新增 `dependency` 场景：

```python
from deepagents_workshop.agents.dependency_health import (
    build_dependency_health_agent,
    build_dependency_prompt,
)

dependency = subparsers.add_parser("dependency", help="Analyze dependency health")
dependency.add_argument("--repo", required=True)
dependency.add_argument("--manifest", default="pyproject.toml")


def run_dependency(args: argparse.Namespace) -> None:
    agent = build_dependency_health_agent()
    prompt = build_dependency_prompt(args.repo, args.manifest)
    result = agent.invoke(
        {"messages": [{"role": "user", "content": prompt}]},
        version="v2",
    )
    print_final(result, title="Dependency Health")
```

然后在 `main()` 中添加：

```python
elif args.command == "dependency":
    run_dependency(args)
```

这样就能通过：

```powershell
.\scripts\run_case.ps1 dependency --repo owner/name --manifest pyproject.toml
```

启动新场景。

