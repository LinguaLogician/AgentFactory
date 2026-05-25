# A2A Multi-Agent

这是一个可运行的 A2A 多 Agent 示例项目。代码已经按端侧拆分：客户端 CLI、服务端 Agent 服务、共享 A2A 协议与配置分别放在不同目录中。

## 目录结构

```text
A2A/
  client/                # 命令行客户端，只负责调用 orchestrator
  server/                # Starlette 服务、Agent Card、编排器、业务 Agent、领域数据
  common/                # Settings、A2A client pool、协议/JSON 辅助函数
  scripts/setup_env.ps1
  requirements.txt
  environment.yml
  .env.example
```

## 环境准备

在 `A2A` 目录下执行：

```powershell
Copy-Item .env.example .env
notepad .env
.\scripts\setup_env.ps1
```

如果 `a2a` conda 环境不存在，脚本会先按 `environment.yml` 创建环境，然后把运行依赖安装到该 conda 环境中。

如果需要手动安装依赖：

```powershell
conda env create -n a2a -f environment.yml
conda run -n a2a python -m pip install -r requirements.txt
conda run -n a2a python -c "import common; import client; import server; import a2a, openai, httpx, uvicorn; print('A2A environment is ready.')"
```

`.env` 中至少需要配置 `OPENAI_API_KEY`。如果使用本地 OpenAI-compatible 网关，也可以配置 `OPENAI_BASE_URL` 和对应模型名。

## 运行

启动服务端：

```powershell
conda run -n a2a python -m server
```

发送客户端请求：

```powershell
conda run -n a2a python -m client "Plan a North America and Europe launch for an AI support automation add-on for enterprise customers. Include pricing, logistics, compliance, and risks."
```

也可以使用一次性命令启动服务并发送请求：

```powershell
conda run -n a2a python -m client.run_once
```

## 端点

所有 Agent 挂载在同一个 Starlette 服务下：

```text
http://127.0.0.1:8010/health
http://127.0.0.1:8010/agents/{agent_name}/.well-known/agent-card.json
http://127.0.0.1:8010/agents/{agent_name}/
```

服务端的 orchestrator 会通过共享的 `common.client_pool.A2AClientPool` 调用各个专家 Agent；客户端也复用同一个调用池访问 orchestrator。
