"""A task bound to a work contract completes only once its verifier accepts it."""

import asyncio

from cayu.evals import ScriptedModelProvider
from cayu.providers import ModelStreamEvent
from cayu.sessions import InMemorySessionStore
from cayu.storage import InMemoryKnowledgeStore
from cayu.tasks import InMemoryTaskStore, Task, TaskStatus, run_task_worker

from app import build_app
from operations.tasks import create_cited_reply_task


def _reply(text: str) -> list[ModelStreamEvent]:
    return [
        ModelStreamEvent.text_delta(text),
        ModelStreamEvent.completed({"finish_reason": "stop"}),
    ]


async def _no_ordinary_task(app, task: Task, worker_id: str) -> None:
    raise AssertionError(f"Only the cited-reply task was queued, not {task.id}.")


def test_a_reply_without_its_reference_is_sent_back_until_it_quotes_it() -> None:
    provider = ScriptedModelProvider(
        [
            _reply("Your order ships on Monday."),
            _reply("Your order REF-7 ships on Monday."),
        ]
    )
    app = build_app(
        provider=provider,
        session_store=InMemorySessionStore(),
        task_store=InMemoryTaskStore(),
        knowledge_store=InMemoryKnowledgeStore(),
    )

    async def exercise():
        async with app:
            task = await create_cited_reply_task(
                app,
                task_id="order-question",
                request="When does my order ship?",
                reference="REF-7",
            )
            # The ordinary task worker runs it with the parts app.py registered.
            await run_task_worker(
                app,
                app.task_store,
                _no_ordinary_task,
                worker_id="test-worker",
                max_tasks=1,
                poll_interval_s=0.05,
            )
            return await app.task_store.load_task(task.id)

    task = asyncio.run(exercise())

    assert task.status is TaskStatus.COMPLETED
    assert task.result == {"reply": "Your order REF-7 ships on Monday."}
    # The second attempt was sent the verifier's gap, not the agent's own claim.
    assert len(provider.requests) == 2
    assert (
        "reply.missing_reference" in provider.requests[1].messages[-1].content[0].text
    )
