from __future__ import annotations

from typing import Any

import requests

from deepagents_workshop.config import load_settings


def request_json(
    method: str,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> Any:
    settings = load_settings()
    final_headers = {"User-Agent": settings.user_agent}
    if headers:
        final_headers.update(headers)

    response = requests.request(
        method,
        url,
        params=params,
        json=json_body,
        headers=final_headers,
        timeout=settings.timeout_seconds,
    )

    if response.status_code >= 400:
        raise RuntimeError(
            f"{method} {url} failed with HTTP {response.status_code}: "
            f"{response.text[:800]}"
        )

    if not response.content:
        return {}

    try:
        return response.json()
    except ValueError:
        return {"text": response.text}
