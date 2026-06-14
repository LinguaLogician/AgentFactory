# Agent Harness 示例：生产事故分诊与处置

这个目录是一个独立的 Agent Harness 示例工程，不依赖其他示例目录的代码。它展示一个足够复杂的真实调用场景：Incident Commander Agent 调用真实 LLM HTTP 接口、读取本地 SQLite 运维库、检索本地 Markdown runbook、写入事故时间线、创建变更单，并基于执行轨迹做确定性评测。

## 架构

```text
Harness/
  .env                         # LLM 与 Harness 路径配置
  harness/
    config/                    # .env 加载与路径配置
    llm/                       # OpenAI-compatible HTTP Chat Client
    agents/                    # Agent Prompt 与 JSON 工具协议
    tools/                     # 工具定义、注册、SQLite 工具、知识库工具
    scenarios/                 # 可评测业务场景
    runtime/                   # Runner、策略、轨迹、评测、数据初始化
    reports/                   # Markdown 报告渲染
    cli.py                     # 统一命令行入口
  data/
    seed/ops_demo.sql          # 真实 SQLite schema + seed data
    knowledge_base/            # 本地 runbook 与服务文档
  outputs/                     # trace、report、SQLite DB 输出
  scripts/run_with_conda.ps1   # 使用本地 conda demo 环境运行
```

## 场景说明

默认场景是 `incident_payment_latency`：

- 事故：`INC-2026-0525-001` 支付确认超时激增。
- 数据源：服务目录、事故表、发布记录、指标、事件、支付流水、feature flag。
- Agent 需要完成：事故上下文收集、runbook 检索、客户影响评估、根因假设、事故更新写入、变更单创建、最终报告。
- Harness 能力体现：工具目录注入、风险等级策略、真实工具执行、JSON 协议校验、轨迹记录、确定性评测、Markdown 报告。

## 运行

在 `Harness` 目录执行：

```powershell
$PY = "D:\Softwares\ProgramFiles\Miniconda\envs\demo\python.exe"
& $PY -m harness.cli init --reset
& $PY -m harness.cli list-scenarios
& $PY -m harness.cli list-tools
& $PY -m harness.cli run --scenario incident_payment_latency --reset-db
```

也可以使用脚本：

```powershell
.\scripts\run_with_conda.ps1 -Command init -ResetDb
.\scripts\run_with_conda.ps1 -Command run -Scenario incident_payment_latency -ResetDb
```

`.env` 已按要求放置以下 LLM 配置：

```text
LLM_MODEL=qwen3-max
LLM_API_URL=https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions
LLM_API_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_API_KEY=999
```

`LLM_API_KEY=999` 会被真实发送到 DashScope 兼容接口；如果它不是有效 key，运行 Agent 场景时会返回真实的 HTTP 鉴权错误。`init`、`list-tools`、`query` 和本地测试不需要调用 LLM。

## 常用检查命令

```powershell
& $PY -m harness.cli query "SELECT * FROM incidents"
& $PY -m harness.cli query "SELECT name, enabled, description FROM feature_flags"
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
& $PY -m pytest
```

每次运行成功后会生成：

- `outputs/traces/*.jsonl`：逐步 LLM 响应、工具调用、观察结果、最终答案和评测。
- `outputs/reports/*.md`：可读的运行报告。
- `outputs/ops-demo.db`：真实 SQLite 状态，包括 Agent 写入的 incident updates 和 change requests。
