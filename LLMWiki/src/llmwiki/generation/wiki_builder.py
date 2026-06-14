from __future__ import annotations

import re
from pathlib import Path

from llmwiki.generation.prompts import ARTICLE_SYSTEM_PROMPT, build_article_prompt
from llmwiki.llm import LLMClient
from llmwiki.retrieval import Retriever


class WikiBuilder:
    def __init__(self, llm_client: LLMClient, retriever: Retriever, output_dir: Path) -> None:
        self.llm_client = llm_client
        self.retriever = retriever
        self.output_dir = output_dir

    def build_article(self, topic: str, output_name: str | None, top_k: int | None = None) -> Path:
        results = self.retriever.retrieve(topic, top_k=top_k)
        if not results:
            raise RuntimeError("No source material found. Run llmwiki index first.")

        prompt = build_article_prompt(topic, results)
        article = self.llm_client.chat(ARTICLE_SYSTEM_PROMPT, prompt).content
        self.output_dir.mkdir(parents=True, exist_ok=True)
        output_path = self.output_dir / (output_name or _safe_filename(topic))
        if output_path.suffix.lower() != ".md":
            output_path = output_path.with_suffix(".md")
        output_path.write_text(article + "\n", encoding="utf-8")
        return output_path


def _safe_filename(topic: str) -> str:
    lowered = topic.strip().lower()
    ascii_name = re.sub(r"[^a-z0-9]+", "-", lowered).strip("-")
    if ascii_name:
        return f"{ascii_name}.md"
    return "wiki-article.md"
