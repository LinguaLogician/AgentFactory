# LLM Wiki 教程

本教程以当前项目代码为参照，说明如何构建一个真实调用 LLM 的 Wiki 系统。这里的 LLM Wiki 指一种面向团队知识库的应用形态：资料仍由人维护在本地文件中，系统负责入库、检索、引用和生成，从而把分散文档转化为可问答、可扩写、可追溯的 Wiki。

## 1. LLM Wiki 的核心思想

传统 Wiki 依赖人工查找目录和关键词。LLM Wiki 在此基础上增加三层能力：

第一层是语义索引。代码读取 `content/source` 下的资料，切分为片段，并调用 embedding 模型把文本转为向量。向量保存在 `storage/index.sqlite3`，对应代码是 `ingestion/loader.py`、`indexing/chunker.py` 和 `indexing/store.py`。

第二层是检索增强。用户提问或要求生成条目时，系统先把问题也转为向量，再从本地索引中找出最相关片段。对应代码是 `retrieval/retriever.py`。

第三层是受资料约束的生成。系统把检索结果放入 prompt，调用 chat 模型生成回答或 Wiki 条目，并要求模型标注引用编号。对应代码是 `generation/answerer.py`、`generation/wiki_builder.py` 和 `generation/prompts.py`。

这三个步骤让 Wiki 具备可追溯性：回答不是凭空生成，而是来自索引中的资料片段。

## 2. 环境与配置

项目的运行配置集中在 `.env`：

```dotenv
LLMWIKI_API_KEY=replace-with-your-api-key
LLMWIKI_BASE_URL=https://api.openai.com/v1
LLMWIKI_CHAT_MODEL=gpt-4o-mini
LLMWIKI_EMBEDDING_MODEL=text-embedding-3-small
LLMWIKI_SOURCE_DIR=content/source
LLMWIKI_STORAGE_PATH=storage/index.sqlite3
LLMWIKI_OUTPUT_DIR=knowledge
```

`config.py` 会读取 `.env` 并解析为 `Settings`。执行需要联网模型的命令时，`Settings.require_credentials()` 会检查 `LLMWIKI_API_KEY`。如果没有真实密钥，程序会停止并提示配置错误，不会回退到本地假数据。

如果使用 OpenAI 兼容网关，只需修改 `LLMWIKI_BASE_URL`、`LLMWIKI_CHAT_MODEL` 和 `LLMWIKI_EMBEDDING_MODEL`。只要网关支持 chat completions 与 embeddings 两类接口，代码无需改动。

## 3. 资料入库流程

入库命令是：

```powershell
llmwiki index
```

执行链路如下：

1. `cli.py` 中的 `index_sources()` 加载配置。
2. `load_documents()` 读取 `content/source` 中的资料。
3. `chunk_documents()` 将每篇资料切成较小片段。
4. `LLMClient.embed_texts()` 调用 embedding 接口。
5. `VectorStore.upsert_chunks()` 把片段和向量写入 SQLite。

切分参数由 `.env` 控制：

```dotenv
LLMWIKI_CHUNK_CHARS=1400
LLMWIKI_CHUNK_OVERLAP=180
```

`LLMWIKI_CHUNK_OVERLAP` 保留相邻片段的上下文重叠，有助于避免段落边界造成信息断裂。它必须小于 `LLMWIKI_CHUNK_CHARS`，否则 `config.py` 会报错。

## 4. 问答流程

提问命令是：

```powershell
llmwiki ask "订单服务发布前需要检查哪些事项？"
```

执行链路如下：

1. `Retriever.retrieve()` 调用 embedding 接口，把问题转为向量。
2. `VectorStore.search()` 计算余弦相似度，返回最相关片段。
3. `build_answer_prompt()` 将片段整理为带编号的上下文。
4. `LLMClient.chat()` 调用 chat 模型。
5. `Answerer.answer()` 返回中文答案。

检索数量由 `LLMWIKI_RETRIEVAL_TOP_K` 控制，也可以临时传入：

```powershell
llmwiki ask "支付链路 P1 如何判定？" --top-k 4
```

回答 prompt 要求模型为关键结论标注 `[1]`、`[2]` 这样的引用编号。编号来自检索结果，因此用户可以回到原文核对。

## 5. Wiki 条目生成

生成条目命令是：

```powershell
llmwiki write "订单服务发布准备清单" --output order-release-readiness.md
```

执行链路与问答类似，但 `WikiBuilder.build_article()` 会调用 `build_article_prompt()`，要求模型输出 Markdown，并包含背景、适用范围、核心流程、检查清单、常见风险和参考资料。生成文件会保存到 `knowledge`。

如果不传 `--output`，系统会根据主题生成英文安全文件名。中文主题无法转换时，会使用 `wiki-article.md`。

## 6. 模块说明

`llm/client.py` 是唯一直接访问 LLM 服务的模块。它封装了两个真实调用：`embed_texts()` 调 embeddings，`chat()` 调 chat completions。其他模块不关心服务端点、密钥或 SDK 细节。

`indexing/store.py` 使用 SQLite 保存向量。这样项目不依赖外部数据库，仍能体现真实检索流程。数据量增大后，可以把 `VectorStore` 替换为 PostgreSQL、Milvus、Qdrant 或 Elasticsearch 的向量能力。

`generation/prompts.py` 集中管理 prompt。这样可以独立调整回答风格、引用格式和条目结构，而不用改动 CLI 或索引代码。

`cli.py` 是应用入口。它只做编排：加载配置、调用模块、输出结果。业务逻辑放在模块中，便于测试和替换。

## 7. 常见扩展

可以增加增量索引：在 `VectorStore` 中记录文件修改时间和内容哈希，只对变化文件重新生成 embedding。

可以增加权限过滤：在 `Document.metadata` 中保存部门、密级和系统名，在检索结果进入 prompt 前过滤。

可以增加引用落点：在 chunk 中记录行号或标题层级，让生成结果引用到更精确的位置。

可以增加质量评估：保存问答记录、检索片段和模型输出，用人工评分或自动评测检查回答是否忠实于资料。

## 8. 运行检查

查看有效配置：

```powershell
llmwiki config
```

查看索引来源：

```powershell
llmwiki sources
```

运行本地测试：

```powershell
pytest
```

测试只覆盖不需要联网的模块，例如资料读取、切分和向量库行为。真实 LLM 调用由 `llmwiki index`、`llmwiki ask` 和 `llmwiki write` 触发。
