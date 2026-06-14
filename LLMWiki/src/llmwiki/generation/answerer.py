from __future__ import annotations

from llmwiki.generation.prompts import ANSWER_SYSTEM_PROMPT, build_answer_prompt
from llmwiki.llm import LLMClient
from llmwiki.retrieval import Retriever


class Answerer:
    def __init__(self, llm_client: LLMClient, retriever: Retriever) -> None:
        self.llm_client = llm_client
        self.retriever = retriever

    def answer(self, question: str, top_k: int | None = None) -> str:
        results = self.retriever.retrieve(question, top_k=top_k)
        if not results:
            return "索引中没有可用资料。请先运行 llmwiki index。"
        prompt = build_answer_prompt(question, results)
        return self.llm_client.chat(ANSWER_SYSTEM_PROMPT, prompt).content
