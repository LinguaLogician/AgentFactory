from __future__ import annotations

import json

from typing import Any

import httpx

from openai import AsyncOpenAI

from common.config import Settings
from common.protocol import try_parse_json


class LLMConfigurationError(RuntimeError):
    pass


class LLMClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client: AsyncOpenAI | None = None

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            if not self.settings.openai_api_key and not self.settings.openai_base_url:
                raise LLMConfigurationError(
                    "LLM is required. Set OPENAI_API_KEY, or set OPENAI_BASE_URL "
                    "for an OpenAI-compatible local gateway."
                )
            self._client = AsyncOpenAI(
                api_key=self.settings.openai_api_key or "not-needed",
                base_url=self.settings.openai_base_url,
                timeout=self.settings.llm_timeout_seconds,
                http_client=httpx.AsyncClient(
                    timeout=self.settings.llm_timeout_seconds,
                    trust_env=False,
                ),
            )
        return self._client

    async def complete_text(
        self,
        *,
        system: str,
        user: str,
        temperature: float = 0.2,
    ) -> str:
        try:
            response = await self.client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=temperature,
            )
        except Exception as exc:
            raise RuntimeError(self._format_llm_error(exc)) from exc
        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("LLM returned an empty message.")
        return content.strip()

    async def complete_json(
        self,
        *,
        system: str,
        user: str,
        temperature: float = 0.1,
    ) -> dict[str, Any]:
        try:
            response = await self.client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=temperature,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or ""
        except Exception:
            content = await self.complete_text(
                system=system,
                user=f"{user}\n\nReturn only valid JSON.",
                temperature=temperature,
            )

        parsed = try_parse_json(content)
        if not isinstance(parsed, dict):
            raise ValueError(f"LLM did not return a JSON object: {content[:500]}")
        return parsed

    @staticmethod
    def dumps(data: Any) -> str:
        return json.dumps(data, ensure_ascii=False, indent=2)

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None

    def _format_llm_error(self, exc: Exception) -> str:
        base_url = self.settings.openai_base_url or "OpenAI default endpoint"
        return (
            "LLM request failed. Check OPENAI_BASE_URL, OPENAI_API_KEY, model name, "
            f"and network access. base_url={base_url}, model={self.settings.openai_model}. "
            f"Original error: {exc}"
        )
