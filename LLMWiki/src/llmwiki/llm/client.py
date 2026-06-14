from __future__ import annotations

from collections.abc import Iterable

from openai import OpenAI

from llmwiki.config import Settings
from llmwiki.domain import LLMResult


class LLMClient:
    def __init__(self, settings: Settings) -> None:
        settings.require_credentials()
        self.settings = settings
        self.client = OpenAI(
            api_key=settings.api_key,
            base_url=settings.base_url,
            timeout=settings.request_timeout,
        )

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        embeddings: list[list[float]] = []
        for batch in _batched(texts, self.settings.embedding_batch_size):
            response = self.client.embeddings.create(
                model=self.settings.embedding_model,
                input=batch,
            )
            ordered = sorted(response.data, key=lambda item: item.index)
            embeddings.extend([list(item.embedding) for item in ordered])
        return embeddings

    def chat(self, system_prompt: str, user_prompt: str) -> LLMResult:
        response = self.client.chat.completions.create(
            model=self.settings.chat_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=self.settings.temperature,
            max_tokens=self.settings.max_tokens,
        )
        message = response.choices[0].message.content or ""
        usage = response.usage.model_dump() if response.usage else {}
        return LLMResult(content=message.strip(), model=response.model, usage=usage)


def _batched(items: list[str], size: int) -> Iterable[list[str]]:
    for index in range(0, len(items), size):
        yield items[index : index + size]
