# 01.03 模型提供商配置

[上一节](02-first-run.md) | [返回本章目录](00-README.md) | [总目录](../README.md) | [下一节：诊断与修复](04-diagnostics.md)

Hermes 需要连接一个模型提供商才能工作。你可以使用云端模型，也可以使用本地 OpenAI 兼容接口。

## 推荐起步方式

运行交互配置：

```bash
hermes model
```

这个命令用于：

- 添加新 provider。
- 输入或更新 API Key。
- 进行 OAuth 登录。
- 配置自定义 OpenAI 兼容 endpoint。
- 选择默认模型。
- 设置模型上下文长度。

已经进入 Hermes 会话后，可以用：

```text
/model
```

区别是：`hermes model` 更适合新增和配置 provider，`/model` 更适合在当前会话中切换已配置模型。

## 密钥与普通配置的分离

Hermes 会把密钥和普通配置放到不同文件：

```text
~/.hermes/.env          # API Key、Token、Secret
~/.hermes/config.yaml   # 模型名、provider、终端后端、显示、工具等
```

通过 CLI 设置时，Hermes 会自动把值写到合适位置：

```bash
hermes config set OPENROUTER_API_KEY sk-or-v1-xxxx
hermes config set model.default anthropic/claude-sonnet-4.6
hermes config set terminal.backend docker
```

不要把 `.env` 提交到 Git。

## 常见 provider

| Provider | 适合场景 | 配置方式 |
| --- | --- | --- |
| Nous Portal | 使用 Nous 账号、Tool Gateway、订阅能力 | `hermes model` |
| OpenRouter | 多模型路由、快速尝试不同模型 | `OPENROUTER_API_KEY` |
| OpenAI | 直接使用 OpenAI 模型 | `OPENAI_API_KEY` |
| Anthropic | Claude 系列模型 | API Key 或 OAuth/兼容路由 |
| Gemini | Google Gemini 系列 | Provider 配置或兼容路由 |
| DeepSeek/Qwen/Kimi/MiniMax | 区域或任务偏好的模型 | 对应 API Key |
| Bedrock | 企业 AWS 环境 | AWS 凭据和 region |
| Custom Endpoint | Ollama、vLLM、SGLang、LM Studio 等 | base URL + API Key |

Hermes 的 provider 列表会随版本变化，实际以 `hermes model` 中展示为准。

## OpenRouter 示例

```bash
hermes config set OPENROUTER_API_KEY sk-or-v1-xxxxxxxx
hermes config set model.provider openrouter
hermes config set model.default openrouter/anthropic/claude-sonnet-4.6
```

启动测试：

```bash
hermes chat -q "只回复：OpenRouter 配置成功"
```

如果失败：

```bash
hermes config
hermes doctor
hermes model
```

检查 API Key 是否有效、账户是否有余额、模型 ID 是否存在。

## OpenAI 示例

```bash
hermes config set OPENAI_API_KEY sk-xxxxxxxx
hermes config set model.provider openai
hermes config set model.default openai/gpt-5.4
```

如果你使用 OpenAI 兼容网关，也可以配置 base URL：

```bash
hermes config set OPENAI_BASE_URL https://api.example.com/v1
hermes config set OPENAI_API_KEY your-api-key
```

## Ollama 本地模型示例

先启动 Ollama：

```bash
ollama serve
ollama pull qwen3.5:27b
```

再使用 Hermes 的 custom endpoint：

```bash
hermes model
# 选择 Custom endpoint
# API base URL: http://localhost:11434/v1
# API key: ollama
# Model name: qwen3.5:27b
# Context length: 65536
```

也可以直接写配置：

```yaml
model:
  provider: custom
  default: qwen3.5:27b
  base_url: http://localhost:11434/v1
  context_length: 65536
```

注意：

- Hermes 需要至少 64K token 上下文窗口。小上下文模型不适合多步工具工作流。
- 本地模型的工具调用能力差异很大。若工具调用不稳定，优先换更强模型或通过 OpenRouter/Nous Portal 试验。
- 如果 Ollama 实际运行时设置了 `num_ctx`，Hermes 中的 context length 要与真实值匹配。

## 自定义 provider 模板

`~/.hermes/config.yaml` 示例：

```yaml
model:
  provider: custom
  default: my-agent-model
  base_url: https://llm.internal.example.com/v1
  context_length: 131072

custom_providers:
  - name: internal-vllm
    base_url: https://llm.internal.example.com/v1
    api_key_env: INTERNAL_LLM_API_KEY
    models:
      my-agent-model:
        context_length: 131072
```

`~/.hermes/.env` 示例：

```bash
INTERNAL_LLM_API_KEY=sk-internal-xxxx
```

## 上下文长度配置

Hermes 会尽量自动检测模型上下文。如果检测错误，手动设置：

```yaml
model:
  default: your-model-name
  context_length: 131072
```

为什么重要：

- 上下文长度太小：多轮工具调用很快溢出。
- 上下文长度配置过大：模型实际不支持时可能 API 报错。
- 压缩和历史恢复依赖准确的上下文窗口。

查看当前使用情况：

```text
/usage
```

## Fallback provider

生产任务建议配置备用 provider，避免某个 API 临时失败导致 Cron 或 Gateway 不可用。

示例：

```yaml
fallback_providers:
  - provider: openrouter
    model: openrouter/google/gemini-3-flash-preview
  - provider: custom
    model: local-backup-model
    base_url: http://localhost:8000/v1
```

策略建议：

- 主模型用高质量模型。
- 备用模型用稳定且成本可控的模型。
- Cron 任务使用备用链，避免日报或监控任务无声失败。

## Provider routing

如果使用 OpenRouter，Hermes 支持更细粒度的 provider routing。适合：

- 优先选择低延迟 provider。
- 避开特定 provider。
- 控制成本。
- 指定数据驻留或合规偏好。

配置方式会随 OpenRouter 和 Hermes 版本演进，建议通过 `hermes model` 和官方 provider 文档确认最新字段。

## 模型选择建议

| 任务 | 建议模型能力 |
| --- | --- |
| 日常问答 | 中等推理、低成本 |
| 代码修改 | 强工具调用、长上下文、稳定 JSON/tool call |
| 研究摘要 | 长上下文、Web 提取质量好 |
| Cron 自动化 | 稳定、成本可控、可 fallback |
| Gateway 团队机器人 | 低延迟、可控权限、日志清晰 |
| 本地私有部署 | OpenAI 兼容接口、64K+ 上下文 |

## 验证配置

```bash
hermes config
hermes doctor
hermes chat -q "只输出当前模型提供商和模型名"
```

会话内：

```text
/model
/usage
```

## 故障处理顺序

1. 运行 `hermes doctor`。
2. 运行 `hermes config` 查看当前 provider 和 model。
3. 运行 `hermes model` 重新选择 provider。
4. 检查 `~/.hermes/.env` 是否有正确 key。
5. 用 provider 自己的 dashboard 或 curl 测试 key。
6. 换一个已知可用模型做最小测试。

