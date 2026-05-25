# DeepAgents 实战样例

这一目录是一套自包含的 Deep Agents 样例工程：环境配置、运行脚本、业务场景代码、工具封装都在当前目录内，不依赖上级目录中的其他代码。

## 场景

- 发布准备度分析：读取真实 GitHub 仓库、发行版本、近期提交、Issue、PyPI 或 npm 包信息，并通过 GDELT 查询相关新闻。
- 现场作业计划：通过 Nominatim 获取地点坐标，通过 Open-Meteo 获取天气预报，并结合公开新闻生成作业风险计划。
- 人工确认动作：读取真实 GitHub 状态、Issue、提交信息，在创建 GitHub Issue 或发送 Slack Webhook 前触发人工确认。
- 流式运行：以 Deep Agents 的流式事件输出观察长任务执行过程。

## 目录结构

```text
DeepAgents/
  cases/                  # 可直接运行的场景入口
  scripts/                # 环境初始化与运行脚本
  src/deepagents_workshop/
    agents/               # Deep Agents 创建逻辑
    runtime/              # CLI 输出、流式事件、人工确认流程
    tools/                # 真实外部 API 工具
```

## 环境准备

```powershell
cd DeepAgents
.\scripts\init_env.ps1
Copy-Item .env.example .env
```

编辑 `.env`，至少填写一个可用模型对应的密钥。例如默认模型使用 `OPENAI_API_KEY`。如果要提高 GitHub API 限流或执行写入动作，可填写 `GITHUB_TOKEN`；如果要发送 Slack 通知，可填写 `SLACK_WEBHOOK_URL`。

## 运行

发布准备度分析：

```powershell
.\scripts\run_case.ps1 release --repo langchain-ai/deepagents --package deepagents --topic "Deep Agents Python SDK"
```

流式发布准备度分析：

```powershell
.\scripts\run_case.ps1 stream-release --repo langchain-ai/deepagents --package deepagents --topic "Deep Agents Python SDK"
```

现场作业计划：

```powershell
.\scripts\run_case.ps1 field --place "Shanghai, China" --mission "两天内完成客户现场 AI 平台巡检"
```

人工确认动作：

```powershell
.\scripts\run_case.ps1 review --repo langchain-ai/deepagents --incident "近期 issue 中是否存在需要维护者主动跟进的安装或兼容性风险"
```

人工确认场景只会在你批准后执行写入类工具。创建 GitHub Issue 时，目标仓库来自命令行 `--repo` 或 `.env` 中的 `GITHUB_REPOSITORY`。

## 外部服务

这些样例会调用真实服务：

- GitHub REST API：仓库、Issue、提交、发行版本、创建 Issue。
- GitHub Status API：平台状态。
- PyPI JSON API 与 npm Registry：包元数据。
- GDELT Doc API：公开新闻检索。
- Nominatim 与 Open-Meteo：地理编码与天气预报。
- Slack Incoming Webhook：人工批准后的通知发送。

## 说明

所有工具函数都直接访问外部服务；缺少令牌或目标配置时，写入类工具会明确报错。读取类工具在没有 GitHub 令牌时仍可使用公开访问，但会受到公开接口限流影响。
