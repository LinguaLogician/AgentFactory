from __future__ import annotations

from llmwiki.domain import SearchResult


ANSWER_SYSTEM_PROMPT = """你是企业知识库助手。请只依据给定资料回答问题。
要求：
1. 回答使用中文，结构清晰。
2. 每个关键结论都标注引用编号，例如 [1]。
3. 如果资料不足，说明缺口，不要编造。
"""

ARTICLE_SYSTEM_PROMPT = """你是资深技术写作者，负责把零散资料整理成可维护的企业 Wiki 条目。
要求：
1. 输出 Markdown。
2. 以事实资料为依据，避免没有出处的断言。
3. 保留关键流程、检查项、角色职责和风险提示。
4. 使用中文，语气专业、简洁。
"""


def build_answer_prompt(question: str, results: list[SearchResult]) -> str:
    return f"""问题：
{question}

资料：
{build_context_block(results)}

请给出答案。"""


def build_article_prompt(topic: str, results: list[SearchResult]) -> str:
    return f"""条目主题：
{topic}

资料：
{build_context_block(results)}

请生成一篇完整 Wiki 条目，至少包含：
- 背景
- 适用范围
- 核心流程
- 检查清单
- 常见风险
- 参考资料
"""


def build_context_block(results: list[SearchResult]) -> str:
    lines: list[str] = []
    for index, result in enumerate(results, start=1):
        chunk = result.chunk
        lines.append(
            f"[{index}] {chunk.document_title} | {chunk.source_path.as_posix()} | "
            f"score={result.score:.4f}\n{chunk.text}"
        )
    return "\n\n---\n\n".join(lines)
