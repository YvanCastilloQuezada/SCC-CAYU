"""Task declaration, dispatch, and durable task-state boundaries.

create_cited_reply_task queues a task bound to the cited-reply work contract
(operations/completion.py). Any task worker (`run_task_worker`) runs it with the
handler, verifier and resolver that register_verified_work registered, beside
this project's ordinary tasks.
"""

from cayu import CayuApp
from cayu.tasks import Task, TaskCreate

from operations.completion import CITED_REPLY, cited_reply_contract


async def create_cited_reply_task(
    app: CayuApp, *, task_id: str, request: str, reference: str
) -> Task:
    """Queue one reply that counts as done only once its verifier accepts it."""

    contract = await app.create_work_contract(cited_reply_contract())
    return await app.create_task(
        TaskCreate(
            task_id=task_id,
            type=CITED_REPLY,
            input={"request": request, "reference": reference},
            work_contract=contract.reference(),
        )
    )
