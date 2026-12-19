"""Dedicated durable worker for SCC opportunity-evaluation tasks."""
from __future__ import annotations

import os
import socket
from collections.abc import Mapping
from typing import Any

from cayu import CayuApp, EventType
from cayu.tasks import Task, TaskQuery, complete_managed_task, run_task_worker
from opc_agents.cayu_opportunity_workflow import OpportunityEvaluationWorkflow

from operations.opportunity_tasks import (
    OPPORTUNITY_TASK_MAX_RESTARTS,
    OPPORTUNITY_TASK_TYPE,
)

_REQUIRED_AGENTS = frozenset(
    {
        "opc.strategy",
        "sdlc.technical_feasibility",
        "sdlc.financial_feasibility",
        "sdlc.red_team",
        "sdlc.committee_moderator",
    }
)


def _require_opportunity_agents(app: CayuApp) -> None:
    missing = _REQUIRED_AGENTS - set(app.list_agents())
    if missing:
        raise RuntimeError(
            "opportunity worker cannot execute; missing registered agents: "
            + ", ".join(sorted(missing))
        )


async def handle_opportunity_evaluation_task(
    app: CayuApp, task: Task, claimed_by: str
) -> None:
    """Run the durable five-phase workflow and settle its task exactly once."""
    if app.task_store is None:
        raise RuntimeError("CAYU task_store is required by the opportunity worker")
    if task.type != OPPORTUNITY_TASK_TYPE:
        raise ValueError(f"unsupported task type: {task.type}")

    _require_opportunity_agents(app)
    registered_environment = app.get_environment("local")
    artifact_store = registered_environment.environment.artifact_store
    if artifact_store is None:
        raise RuntimeError("registered CAYU environment 'local' has no ArtifactStore")

    request = dict(task.input)
    request["task_id"] = task.id
    workflow_session_id = f"opportunity-workflow-{task.id}"
    workflow = OpportunityEvaluationWorkflow(
        app,
        request=request,
        artifact_store=artifact_store,
        environment_name=registered_environment.spec.name,
    )

    completion: dict[str, Any] | None = None
    async for event in workflow.execute(workflow_session_id):
        if event.type == EventType.WORKFLOW_COMPLETED:
            if not isinstance(event.payload, Mapping):
                raise RuntimeError("completed opportunity workflow returned no result object")
            completion = dict(event.payload)

    if completion is None:
        raise RuntimeError("opportunity workflow ended without workflow.completed")

    # The worker owns the task lease. Child workflow sessions deliberately do
    # not receive this task_id/lease because CAYU binds a task to one session.
    await complete_managed_task(app.task_store, task, claimed_by, completion)


async def _run_opportunity_worker(
    app: CayuApp,
    stop,
    *,
    max_tasks: int | None = None,
    recover_abandoned: bool = True,
) -> int:
    if app.task_store is None:
        raise RuntimeError("opportunity worker requires app.task_store")
    options: dict[str, Any] = {
        "worker_id": f"{socket.gethostname()}-{os.getpid()}-scc-opportunity",
        "query": TaskQuery(type=OPPORTUNITY_TASK_TYPE),
        "lease_seconds": 300,
        "poll_interval_s": 1.0,
        "concurrency": 1,
        "execution_timeout_s": 3600,
        "stop": stop,
        "max_tasks": max_tasks,
    }
    if recover_abandoned:
        options.update(
            reconcile_abandoned_after_s=120,
            restart_abandoned=True,
            max_abandoned_restarts=OPPORTUNITY_TASK_MAX_RESTARTS,
        )
    return await run_task_worker(
        app,
        app.task_store,
        handle_opportunity_evaluation_task,
        **options,
    )


async def run_opportunity_worker(app: CayuApp, stop) -> None:
    """CAYU CLI entrypoint for the named opportunity worker."""
    await _run_opportunity_worker(app, stop)
