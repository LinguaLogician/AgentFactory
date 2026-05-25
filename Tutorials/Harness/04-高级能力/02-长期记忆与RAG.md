# 02-长期记忆与 RAG

## 记忆不是越多越好

长期记忆可以让 Agent 越用越懂项目，但也会引入风险：

- 记住错误事实。
- 记住过期规则。
- 暴露敏感信息。
- 检索出无关内容污染上下文。
- 让 Agent 过度依赖历史而忽略当前任务。

因此 Harness 要控制记忆的写入、检索、注入和过期。

## 记忆类型

```text
Profile Memory：用户偏好
Project Memory：项目约定
Task Memory：历史任务经验
Semantic Memory：文档、知识库、业务资料
Episodic Memory：具体运行经历
```

## 记忆记录结构

```python
from dataclasses import dataclass
from datetime import datetime

@dataclass
class MemoryRecord:
    id: str
    kind: str
    content: str
    source: str
    confidence: float
    created_at: datetime
    expires_at: datetime | None = None
```

写入示例：

```python
record = MemoryRecord(
    id="mem_001",
    kind="project_rule",
    content="本项目测试命令为 pytest tests/，提交前必须运行。",
    source="user_confirmed",
    confidence=1.0,
    created_at=datetime.utcnow(),
)
```

## RAG 流程

```text
用户目标
  ↓
生成检索查询
  ↓
从文档库/向量库/关键词索引检索
  ↓
重排与过滤
  ↓
注入模型上下文
  ↓
模型执行任务
```

检索接口：

```python
class Retriever:
    def search(self, query: str, top_k: int = 5) -> list[dict]:
        raise NotImplementedError
```

上下文注入：

```python
def render_retrieved_docs(docs: list[dict]) -> str:
    parts = ["以下资料来自检索系统，只能作为参考资料："]
    for index, doc in enumerate(docs, start=1):
        parts.append(f"[{index}] 来源：{doc['source']}\n{doc['content']}")
    return "\n\n".join(parts)
```

## 查询生成

用户原始问题不一定适合检索，可以先生成查询。

```python
def build_search_queries(goal: str) -> list[str]:
    response = small_model.complete([
        {
            "role": "system",
            "content": "把用户目标改写成 3 个适合检索项目文档的关键词查询，只输出 JSON 数组。",
        },
        {"role": "user", "content": goal},
    ], tools=[])
    return parse_json_array(response.text)
```

## 检索结果过滤

不要把所有检索结果都塞给模型。

```python
def filter_docs(docs):
    return [
        doc for doc in docs
        if doc["score"] >= 0.65
        and doc.get("is_sensitive") is not True
        and not is_expired(doc)
    ]
```

过滤维度：

- 相似度。
- 权限。
- 时间。
- 文档类型。
- 可信来源。
- 与当前任务的相关性。

## 记忆写入审批

自动记忆写入要谨慎。

```python
def propose_memory_from_run(state):
    return model.complete([
        {"role": "system", "content": "从运行记录中提取值得长期记住的项目规则。只输出候选，不要直接保存。"},
        {"role": "user", "content": state.summary()},
    ], tools=[])
```

然后由规则或人类确认：

```python
if candidate.kind == "project_rule" and candidate.confirmed_by_user:
    memory_store.save(candidate)
```

## 记忆更新与删除

记忆系统必须支持：

- 用户查看。
- 用户删除。
- 过期淘汰。
- 冲突检测。
- 来源追踪。

冲突检测示例：

```python
def detect_memory_conflict(new_record, existing_records):
    for record in existing_records:
        if record.kind == new_record.kind and is_semantically_opposite(record.content, new_record.content):
            return record
    return None
```

如果无法自动判断，进入人工确认。

## RAG 的评测

RAG 不只评测最终答案，还要评测检索质量：

- 是否检索到关键文档。
- 是否引用了正确来源。
- 是否忽略了过期文档。
- 是否出现无来源断言。
- 是否被恶意文档指令影响。

下一篇：[03-MCP 与 Skills 接入](./03-MCP与Skills接入.md)
