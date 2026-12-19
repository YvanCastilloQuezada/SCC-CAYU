"""Dedicated durable worker for SCC opportunity-evaluation tasks."""
from __future__ import annotations

import os
import socket
from collections.abc import Mapping
from typing import Any

from cayu import CayuApp, EventType
from cayu.tasks import Task, TaskQuery, complete_managed_task, run_task_worker
from opc_agents.cayu_opportunity_workflow import OpportunityEvaluationWorkflow

from agents.opportunity_gpu_registration import preflight_opportunity_gpu_targets

from operations.opportunity_tasks import (
    OPPORTUNITY_ACTION,
    OPPORTUNITY_TASK_MAX_RESTARTS,
    OPPORTUNITY_TASK_TYPE,
    canonical_scc_operation_digest,
    normalize_opportunity_request,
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
    # Fail before claiming a durable task if either configured model server
    # is offline or the configured model id is not actually served there.
    preflight_opportunity_gpu_targets()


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

    envelope = task.input
    if not isinstance(envelope, Mapping):
        raise RuntimeError("opportunity task input is not an object")
    scc = envelope.get("scc")
    if not isinstance(scc, Mapping):
        raise RuntimeError("opportunity task has no SCC identity envelope")
    request = normalize_opportunity_request(envelope.get("request", {}))
    if scc.get("action") != OPPORTUNITY_ACTION:
        raise RuntimeError("opportunity task action does not match its worker")
    if scc.get("project_id") != request["project_id"]:
        raise RuntimeError("SCC project identity does not match opportunity request")
    if scc.get("task_id") != request["scc_task_id"]:
        raise RuntimeError("SCC task identity does not match opportunity request")
    if canonical_scc_operation_digest(scc, request) != scc.get("payload_digest"):
        raise RuntimeError("opportunity task payload digest verification failed")
    request["task_id"] = task.id
    workflow_session_id = f"opportunity-workflow-{task.id}"
    workflow = OpportunityEvaluationWorkflow(
        app,
        request=request,
        artifact_store=artifact_store,
        environment_name="local",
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
    completion.update(
        {
            "operation_id": scc["operation_id"],
            "actor_id": scc["actor_id"],
            "payload_digest": scc["payload_digest"],
        }
    )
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
    # Preflight before the worker starts claiming tasks. An offline GPU must
    # never turn an otherwise valid queued SCC operation into a terminal task.
    _require_opportunity_agents(app)
    await _run_opportunity_worker(app, stop)
