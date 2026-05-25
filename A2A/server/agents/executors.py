from __future__ import annotations

import asyncio
from typing import Any, Protocol, cast

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events.event_queue_v2 import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types.a2a_pb2 import Message, Part, Task, TaskState, TaskStatus

from common.protocol import pretty_json, text_part


class RunnableAgent(Protocol):
    name: str
    title: str
    description: str

    async def run(self, input_text: str) -> dict[str, Any]:
        ...


class RunnableAgentExecutor(AgentExecutor):
    def __init__(self, runnable: RunnableAgent) -> None:
        self.runnable = runnable

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task_id = cast(str, context.task_id)
        context_id = cast(str, context.context_id)
        await self._start_task(context, event_queue, task_id, context_id)

        updater = TaskUpdater(event_queue, task_id=task_id, context_id=context_id)
        await updater.start_work(
            self._agent_message(updater, f"{self.runnable.title} is working.")
        )
        try:
            result = await self.runnable.run(context.get_user_input())
            await updater.add_artifact(
                parts=[Part(text=pretty_json(result), media_type="application/json")],
                name=f"{self.runnable.name}-result.json",
                last_chunk=True,
            )
            summary = str(result.get("summary") or f"{self.runnable.title} completed.")
            await updater.complete(self._agent_message(updater, summary))
        except asyncio.CancelledError:
            await updater.cancel(self._agent_message(updater, f"{self.runnable.title} was cancelled."))
            raise
        except Exception as exc:
            await updater.failed(
                self._agent_message(updater, f"{self.runnable.title} failed: {exc}")
            )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        task_id = cast(str, context.task_id)
        context_id = cast(str, context.context_id)
        updater = TaskUpdater(event_queue, task_id=task_id, context_id=context_id)
        await updater.cancel(self._agent_message(updater, f"{self.runnable.title} cancelled."))

    async def _start_task(
        self,
        context: RequestContext,
        event_queue: EventQueue,
        task_id: str,
        context_id: str,
    ) -> None:
        history: list[Message] = []
        if context.message:
            history.append(context.message)
        await event_queue.enqueue_event(
            Task(
                id=task_id,
                context_id=context_id,
                status=TaskStatus(state=TaskState.TASK_STATE_SUBMITTED),
                history=history,
                metadata={"agent": self.runnable.name},
            )
        )

    def _agent_message(self, updater: TaskUpdater, text: str) -> Message:
        return updater.new_agent_message([text_part(text)])
