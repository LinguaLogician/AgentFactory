# Skills 使用场景用例

## Skills 如何被使用

Skills 是给 Codex 使用的能力包。每个 Skill 至少包含一个 `SKILL.md`，也可以带有脚本、引用资料、配置和资源文件。

典型使用流程：

1. 用户提出任务。
2. Codex 根据 Skill 的 `name` 和 `description` 判断是否需要使用某个 Skill。
3. 如果命中，Codex 读取该 Skill 的 `SKILL.md`。
4. Codex 按 `SKILL.md` 的流程选择是否继续读取 `references`、执行 `scripts`、使用 `config` 或其他资源。
5. Codex 执行真实任务，并把关键结果反馈给用户。

## 用例 1：用户直接点名 Skill

### 场景

用户明确要求使用某个 Skill 操作本地 Agent 服务。

### 用户请求

```text
请使用 agent-service-operator 检查当前本地 Agent 服务是否可用。
```

### Codex 行为

1. 识别用户直接点名 `agent-service-operator`。
2. 读取 `Skills/agent-service-operator/SKILL.md`。
3. 根据 Quick Start 使用 Skill 自带脚本。
4. 执行健康检查：

```powershell
Set-Location .\Skills\agent-service-operator
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py health
```

### 预期结果

Codex 返回 MCP 和 A2A 两类服务的实际连通状态。如果服务未启动，应报告真实连接错误和目标端点，不伪造成功结果。

## 用例 2：用户没有点名 Skill，但任务意图匹配

### 场景

用户没有说 Skill 名称，但请求内容与 Skill 描述匹配。

### 用户请求

```text
帮我看一下本地 MCP 有哪些工具可以调用。
```

### Codex 行为

1. 判断这是“列出 MCP 工具”的任务。
2. 命中 `agent-service-operator` 的描述：可列出 MCP tools。
3. 读取 `SKILL.md`，使用其中约定的脚本。
4. 执行：

```powershell
Set-Location .\Skills\agent-service-operator
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py mcp list
```

### 预期结果

Codex 输出 MCP 服务实际返回的工具名、描述和输入 schema。例如 `calculate`、`get_weather` 等实际暴露的工具。

## 用例 3：通过 Skill 脚本调用真实工具

### 场景

用户要求进行一次实际工具调用，而不是只查看说明。

### 用户请求

```text
调用本地 MCP 计算 sqrt(144)+pow(2,3) 的结果。
```

### Codex 行为

1. 命中 `agent-service-operator`。
2. 读取配置 `config/service-endpoints.json`。
3. 使用 `scripts/service_cli.py` 发起真实 MCP 调用：

```powershell
Set-Location .\Skills\agent-service-operator
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py mcp call calculate --arg "expression=sqrt(144)+pow(2,3)"
```

### 预期结果

Codex 汇报工具返回的实际 JSON 结果，并说明调用的 endpoint、工具名和入参。

## 用例 4：通过 Skill 调用 A2A 编排 Agent

### 场景

用户希望把业务问题交给本地多 Agent 编排服务处理。

### 用户请求

```text
让本地 Agent 帮我规划一个企业客户支持自动化产品的双区域上线方案，包含定价、物流、合规和风险。
```

### Codex 行为

1. 命中 `agent-service-operator`。
2. 默认选择 `orchestrator`，除非用户指定其他 Agent。
3. 执行：

```powershell
Set-Location .\Skills\agent-service-operator
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py a2a send "Plan a two-region rollout for an enterprise support automation add-on. Include pricing, logistics, compliance, and risks."
```

### 预期结果

Codex 返回 A2A 服务生成的最终文本、任务 id 和目标 Agent endpoint。如果服务依赖 LLM 配置而配置缺失，应报告真实错误。

## 用例 5：使用 Skill 内部配置切换环境

### 场景

本地服务端口或地址与默认值不同。

### 用户请求

```text
我的 A2A 服务运行在 8020 端口，请用这个地址检查服务。
```

### Codex 行为

1. 命中 `agent-service-operator`。
2. 优先使用环境变量覆盖配置，而不是改动业务脚本。
3. 执行：

```powershell
Set-Location .\Skills\agent-service-operator
$env:A2A_BASE_URL="http://127.0.0.1:8020"
.\scripts\run_with_conda.ps1 python .\scripts\service_cli.py health
```

### 预期结果

Codex 使用新端口检查 A2A 服务，同时 MCP 仍使用 `config/service-endpoints.json` 中的默认地址。

## 用例 6：按需读取 references

### 场景

用户想知道完整操作路径，而不是立即执行命令。

### 用户请求

```text
请说明本地 Agent 服务从启动到调用的完整步骤。
```

### Codex 行为

1. 命中 `agent-service-operator`。
2. 先读取 `SKILL.md`。
3. 因为用户需要完整步骤，再读取 `references/scenarios.md`。
4. 汇总启动 MCP 服务、启动 A2A 服务、健康检查、工具调用和 Agent 调用的步骤。

### 预期结果

Codex 给出可执行的顺序命令，并说明每一步验证什么。不需要读取无关源码。

## 用例 7：失败时保留真实错误

### 场景

服务没有启动、端口不通、依赖未安装或 endpoint 配置错误。

### 用户请求

```text
帮我检查为什么本地 Agent 服务不可用。
```

### Codex 行为

1. 使用 `agent-service-operator` 运行健康检查。
2. 如果返回 `ok: false`，查看错误字段。
3. 根据错误类型判断是连接失败、依赖缺失、服务异常还是配置问题。
4. 给出下一步修复建议。

### 预期结果

Codex 不把失败改写成成功，也不只说“可能有问题”。它应引用实际 endpoint 和错误内容，例如连接失败、模块缺失或 HTTP 状态异常。

## 用例 8：扩展新的 Skill

### 场景

用户希望为另一个真实系统建立 Skill。

### 用户请求

```text
请为内部订单系统编写一个 Skill，用来查询订单状态、检查库存和生成处理建议。
```

### Codex 行为

1. 明确业务系统的真实入口、认证方式、数据格式和常见任务。
2. 新建 Skill 目录。
3. 在 `SKILL.md` 中写清触发条件和工作流。
4. 在 `scripts` 中实现真实 API 调用或命令调用。
5. 在 `references` 中放接口契约、字段说明和业务规则。
6. 运行语法检查和 Skill 结构校验。

### 推荐目录结构

```text
Skills/
  order-service-operator/
    SKILL.md
    agents/
      openai.yaml
    config/
      endpoints.json
      runtime.env.sample
    references/
      api-contracts.md
      business-rules.md
    scripts/
      service_cli.py
      order_service_operator/
        __init__.py
        config.py
        client.py
        reporting.py
    environment.yml
    requirements.txt
```

## 用例设计原则

- 触发条件写在 `SKILL.md` 的 `description` 中。
- 常用流程写在 `SKILL.md` 中。
- 复杂接口、字段、业务规则放进 `references`。
- 可重复、容易出错或需要稳定执行的逻辑放进 `scripts`。
- 环境配置和端点配置放进 Skill 自己的 `config` 或环境文件中。
- 运行结果必须来自真实服务、真实文件或真实命令输出。
- 失败信息要保留原始上下文，便于定位问题。
