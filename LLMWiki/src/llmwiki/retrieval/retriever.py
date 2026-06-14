from __future__ import annotations

from llmwiki.domain import SearchResult
from llmwiki.indexing import VectorStore
from llmwiki.llm import LLMClient


class Retriever:
    def __init__(self, llm_client: LLMClient, store: VectorStore, default_top_k: int) -> None:
        self.llm_client = llm_client
        self.store = store
        self.default_top_k = default_top_k

    def retrieve(self, query: str, top_k: int | None = None) -> list[SearchResult]:
        query_vector = self.llm_client.embed_texts([query])[0]
        return self.store.search(query_vector, top_k or self.default_top_k)
