# LLM Wiki 项目文档

## 项目目标

LLM Wiki 用于把团队已有资料整理为可检索、可问答、可生成条目的知识库。项目强调真实调用、清晰分层和可替换接口：模型服务通过 `.env` 配置，本地向量库使用 SQLite，业务流程通过 CLI 暴露。

## 架构

```text
source files
  -> ingestion loader
  -> chunker
  -> embedding client
  -> vector store
  -> retriever
  -> prompt builder
  -> chat client
  -> answer or article
```

各模块职责如下：

- `config.py`：读取 `.env`，校验路径、模型和密钥配置。
- `ingestion/loader.py`：扫描本地资料并抽取标题。
- `indexing/chunker.py`：按长度和段落边界切分文本。
- `indexing/store.py`：保存片段、元数据和 embedding，并执行相似度检索。
- `llm/client.py`：封装 OpenAI 兼容接口的真实请求。
- `retrieval/retriever.py`：把查询向量化并获取相关片段。
- `generation/prompts.py`：管理问答和条目生成 prompt。
- `generation/answerer.py`：完成基于资料的问答。
- `generation/wiki_builder.py`：生成 Markdown Wiki 条目。
- `cli.py`：提供命令行入口。

## 数据流

### 索引

`llmwiki index` 会读取 `content/source`，调用 embedding 模型并写入 `storage/index.sqlite3`。默认会清空旧索引后重建，确保本地索引与资料内容一致。

### 问答

`llmwiki ask` 会先检索相关片段，再把带编号的资料交给 chat 模型。模型输出应包含引用编号，便于用户核查。

### 写作

`llmwiki write` 会按主题检索资料，然后生成结构化 Markdown 条目。输出目录由 `LLMWIKI_OUTPUT_DIR` 控制，默认是 `knowledge`。

## 配置项

| 配置 | 作用 |
| --- | --- |
| `LLMWIKI_API_KEY` | 模型服务密钥 |
| `LLMWIKI_BASE_URL` | OpenAI 兼容接口地址 |
| `LLMWIKI_CHAT_MODEL` | chat 模型名 |
| `LLMWIKI_EMBEDDING_MODEL` | embedding 模型名 |
| `LLMWIKI_TEMPERATURE` | 生成随机性 |
| `LLMWIKI_MAX_TOKENS` | 单次生成最大 token 数 |
| `LLMWIKI_REQUEST_TIMEOUT` | 请求超时时间 |
| `LLMWIKI_SOURCE_DIR` | 原始资料目录 |
| `LLMWIKI_STORAGE_PATH` | SQLite 索引路径 |
| `LLMWIKI_OUTPUT_DIR` | Wiki 条目输出目录 |
| `LLMWIKI_CHUNK_CHARS` | 单个片段目标长度 |
| `LLMWIKI_CHUNK_OVERLAP` | 相邻片段重叠长度 |
| `LLMWIKI_RETRIEVAL_TOP_K` | 默认检索片段数量 |
| `LLMWIKI_EMBEDDING_BATCH_SIZE` | embedding 批大小 |

## 真实调用说明

`LLMClient.embed_texts()` 调用：

```python
self.client.embeddings.create(
    model=self.settings.embedding_model,
    input=batch,
)
```

`LLMClient.chat()` 调用：

```python
self.client.chat.completions.create(
    model=self.settings.chat_model,
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ],
    temperature=self.settings.temperature,
    max_tokens=self.settings.max_tokens,
)
```

这两处是项目的外部模型边界。没有本地替代输出逻辑；缺少密钥时会报错。

## 开发与测试

安装：

```powershell
python -m pip install -e .
```

运行测试：

```powershell
pytest
```

测试覆盖资料读取、文本切分和本地向量检索。涉及外部模型的命令应在配置真实密钥后通过 CLI 验证。

## 生产化建议

- 将 `.env` 密钥迁移到密钥管理系统，运行时注入环境变量。
- 为 `llmwiki index` 增加定时任务，并保存索引构建日志。
- 为 `llmwiki ask` 增加请求记录，包括问题、检索片段、模型、耗时和 token 用量。
- 增加资料权限标签，避免不同团队资料互相泄露。
- 对生成条目增加人工审核流程，审核通过后再发布到正式 Wiki。
- 当资料规模增长时，将 `VectorStore` 替换为专用向量数据库。
