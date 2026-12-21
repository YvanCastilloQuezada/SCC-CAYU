"""THE AGENT'S OWN. The metrics on the web app's Overview.

Its people are its operators, who see all of its work, so the numbers count every session
and task in its stores. Replace them with what says most about this Agent's work. The generated
`GET /app/overview` (integrations/http/generated/overview.py) calls `overview_metrics`.
"""

from __future__ import annotations

from cayu import SessionStatus
from cayu.sessions import SessionQuery
from cayu.tasks import TaskQuery

from integrations.http.generated import Metric, OverviewContext

# Tasks counted at most; more shows as this many and a plus.
TASK_COUNT_LIMIT = 1000


async def overview_metrics(context: OverviewContext) -> list[Metric]:
    sessions = context.app.session_store
    every = await sessions.list_sessions(
        SessionQuery(limit=1, include_total_count=True)
    )
    running = await sessions.list_sessions(
        SessionQuery(status=SessionStatus.RUNNING, limit=1, include_total_count=True)
    )
    tasks = (
        []
        if context.app.task_store is None
        else await context.app.task_store.list_tasks(TaskQuery(limit=TASK_COUNT_LIMIT))
    )
    return [
        Metric(
            label="Sessions",
            value=str(every.total_count or 0),
            description="Every session in the Agent's store, background work's too.",
        ),
        Metric(
            label="Running",
            value=str(running.total_count or 0),
            description="Sessions running now.",
        ),
        Metric(
            label="Tasks",
            value=f"{len(tasks)}{'+' if len(tasks) == TASK_COUNT_LIMIT else ''}",
            description="Background work, listed by run under Task runs.",
        ),
    ]
