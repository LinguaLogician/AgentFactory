# LLM Wiki

LLM Wiki 是一个完整的知识库生成项目：它读取本地资料，调用真实 LLM embedding 接口生成向量索引，再通过检索增强生成 Wiki 条目或回答问题。项目不包含本地伪造回答逻辑；只要执行索引、问答或写作命令，就会按 `.env` 中的配置访问真实模型服务。

## 能力

- 从 `content/source` 读取 Markdown、文本和 reStructuredText 资料。
- 将资料切分为可追踪的片段，保存到 SQLite 向量库。
- 使用 OpenAI 兼容 embedding 接口构建索引。
- 使用 OpenAI 兼容 chat 接口生成中文 Wiki 条目和带引用的问答。
- 通过 CLI 完成入库、检索、问答、条目生成和索引查看。

## 目录

```text
LLMWiki/
  content/source/        原始资料
  docs/                  教程和项目文档
  knowledge/             生成的 Wiki 条目
  scripts/               运行脚本
  src/llmwiki/           应用代码
  storage/               本地索引库
  tests/                 非联网单元测试
  .env                   模型与路径配置
```

## 快速运行

1. 进入项目目录并安装依赖。

```powershell
cd LLMWiki
python -m pip install -e .
```

2. 编辑 `.env`，填入真实服务配置。

```dotenv
LLMWIKI_API_KEY=replace-with-your-api-key
LLMWIKI_BASE_URL=https://api.openai.com/v1
LLMWIKI_CHAT_MODEL=gpt-4o-mini
LLMWIKI_EMBEDDING_MODEL=text-embedding-3-small
```

3. 构建索引。

```powershell
llmwiki index
```

4. 提问。

```powershell
llmwiki ask "订单服务发布前需要检查哪些事项？"
```

5. 生成 Wiki 条目。

```powershell
llmwiki write "订单服务发布准备清单" --output order-release-readiness.md
```

## 使用脚本

也可以通过 `scripts/run.ps1` 指定 conda 环境运行。脚本会自动设置 `PYTHONPATH`。

```powershell
.\scripts\run.ps1 -EnvName llmwiki index
.\scripts\run.ps1 -EnvName llmwiki ask "支付链路告警升级条件是什么？"
```

## 文档

- `docs/tutorial.md`：从概念、配置、代码到运行流程的完整教程。
- `docs/project.md`：工程结构、模块职责、运维建议和扩展方向。

## 注意

`.env` 中的密钥不要提交到公共仓库。当前仓库的根级忽略规则会忽略 `.env`，因此项目同时提供 `.env.example` 作为可共享模板。
