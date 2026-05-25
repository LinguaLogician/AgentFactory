from __future__ import annotations

from typing import Any

import httpx

from a2a.client import Client, ClientConfig, create_client
from a2a.types.a2a_pb2 import SendMessageConfiguration, SendMessageRequest

from common.protocol import (
    AgentCallResult,
    event_text,
    stream_response_to_dict,
    try_parse_json,
    user_message,
)


class A2AClientPool:
    def __init__(
        self,
        agent_urls: dict[str, str],
        *,
        timeout_seconds: float = 120,
    ) -> None:
        self.agent_urls = agent_urls
        self.timeout_seconds = timeout_seconds
        self._http = httpx.AsyncClient(timeout=timeout_seconds, trust_env=False)
        self._clients: dict[str, Client] = {}

    async def send_text(
        self,
        agent: str,
        text: str,
        *,
        context_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AgentCallResult:
        client = await self._get_client(agent)
        request = SendMessageRequest(
            message=user_message(text, context_id=context_id),
            configuration=SendMessageConfiguration(
                accepted_output_modes=["text/plain", "application/json"],
                history_length=20,
                return_immediately=False,
            ),
            metadata=metadata or {},
        )

        raw_events: list[dict[str, Any]] = []
        text_chunks: list[str] = []
        parsed_data: dict[str, Any] | list[Any] | None = None
        task_id: str | None = None

        async for event in client.send_message(request):
            raw_events.append(stream_response_to_dict(event))
            chunk = event_text(event)
            if chunk:
                text_chunks.append(chunk)
                parsed_data = try_parse_json(chunk) or parsed_data

            if event.HasField("task"):
                task_id = event.task.id
            elif event.HasField("status_update"):
                task_id = event.status_update.task_id
            elif event.HasField("artifact_update"):
                task_id = event.artifact_update.task_id

        final_text = "\n".join(text_chunks).strip()
        parsed_data = try_parse_json(final_text) or parsed_data
        return AgentCallResult(
            agent=agent,
            text=final_text,
            data=parsed_data,
            task_id=task_id,
            raw_events=raw_events,
        )

    async def _get_client(self, agent: str) -> Client:
        if agent not in self.agent_urls:
            raise KeyError(f"Unknown A2A agent: {agent}")
        if agent not in self._clients:
            config = ClientConfig(
                streaming=True,
                httpx_client=self._http,
                accepted_output_modes=["text/plain", "application/json"],
            )
            self._clients[agent] = await create_client(self.agent_urls[agent], client_config=config)
        return self._clients[agent]

    async def aclose(self) -> None:
        await self._http.aclose()
