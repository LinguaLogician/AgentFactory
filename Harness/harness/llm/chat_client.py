from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, List

from harness.config import Settings


class LLMError(RuntimeError):
    """Raised when the configured LLM endpoint cannot return a chat completion."""


@dataclass(frozen=True)
class ChatCompletion:
    content: str
    raw: Dict[str, Any]


class ChatClient:
    """Minimal OpenAI-compatible chat completions client.

    The implementation deliberately uses the real HTTP endpoint configured in
    .env. It does not provide a fake fallback, so invalid keys or network
    failures are visible to the Harness trace.
    """

    def __init__(self, settings: Settings, timeout_seconds: int = 90) -> None:
        self.settings = settings
        self.timeout_seconds = timeout_seconds

    def complete(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 1600,
    ) -> ChatCompletion:
        if not self.settings.llm_api_url:
            raise LLMError("LLM_API_URL is empty.")
        if not self.settings.llm_api_key:
            raise LLMError("LLM_API_KEY is empty.")

        payload = {
            "model": self.settings.llm_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            self.settings.llm_api_url,
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.settings.llm_api_key}",
                "Content-Type": "application/json",
            },
        )

        try:
            with urllib.request.urlopen(
                request, timeout=self.timeout_seconds
            ) as response:
                response_text = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            error_text = exc.read().decode("utf-8", errors="replace")
            raise LLMError(f"LLM HTTP {exc.code}: {error_text}") from exc
        except urllib.error.URLError as exc:
            raise LLMError(f"LLM request failed: {exc.reason}") from exc

        try:
            data = json.loads(response_text)
            message = data["choices"][0]["message"]
            content = message.get("content", "")
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise LLMError(f"Unexpected LLM response: {response_text[:500]}") from exc

        if isinstance(content, list):
            content = "\n".join(
                part.get("text", "") if isinstance(part, dict) else str(part)
                for part in content
            )
        return ChatCompletion(content=str(content), raw=data)
