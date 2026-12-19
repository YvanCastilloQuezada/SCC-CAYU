from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from operations.opportunity_tasks import OPPORTUNITY_EVALUATION_TASK
from operations.opportunity_worker import opportunity_task_handler


class _FakeWorkflow:
    instances = []

    def __init__(self, app, **kwargs):
        self.app = app
        self.kwargs = kwargs
        self.__class__.instances.append(self)

    async def execute(self, session_id):
        yield SimpleNamespace(
            type="workflow.completed",
            payload={"status": "READY_FOR_SCC_REVIEW", "dossier_digest": "d" * 64},
        )


def test_opportunity_handler_uses_task_lease_and_completes_after_workflow():
    _FakeWorkflow.instances.clear()
    task = SimpleNamespace(
        id="cayu-task-1",
        type=OPPORTUNITY_EVALUATION_TASK,
        input={
            "project_id": "project-1",
            "plan_id": "plan-1",
            "scc_task_id": "scc-task-1",
            "request_id": "request-1",
            "authorization_ref": "auth-1",
            "request_digest": "a" * 64,
            "idea": "Evaluate an opportunity",
        },
        lease_expires_at=datetime(2099, 1, 1, tzinfo=timezone.utc),
    )
    artifact_store = object()
    app = SimpleNamespace(
        task_store=object(),
        get_environment=lambda name: SimpleNamespace(
            environment=SimpleNamespace(artifact_store=artifact_store)
        ),
    )
    adapter = object()
    handler = opportunity_task_handler(app, authorization_adapter=adapter)

    async def exercise():
        with patch(
            "operations.opportunity_worker.OpportunityEvaluationWorkflow",
            _FakeWorkflow,
        ), patch(
            "operations.opportunity_worker.complete_managed_task",
            new_callable=AsyncMock,
        ) as complete:
            await handler(app, task, "worker-1")
            workflow = _FakeWorkflow.instances[-1]
            assert workflow.kwargs["request"]["task_id"] == "cayu-task-1"
            assert workflow.kwargs["request"]["scc_task_id"] == "scc-task-1"
            assert workflow.kwargs["artifact_store"] is artifact_store
            # The worker owns the task lease; it is not propagated to the workflow
            # (see cb71021). The workflow child sessions must not share the parent lease.
            assert "task_worker_id" not in workflow.kwargs
            assert "task_lease_expires_at" not in workflow.kwargs
            assert workflow.kwargs["authorization_adapter"] is adapter
            complete.assert_awaited_once()
            args = complete.await_args.args
            assert args[1] is task
            assert args[2] == "worker-1"
            assert args[3]["workflow_status"] == "COMPLETED"

    asyncio.run(exercise())


def test_opportunity_handler_refuses_missing_task_lease():
    task = SimpleNamespace(
        id="cayu-task-2",
        type=OPPORTUNITY_EVALUATION_TASK,
        input={},
        lease_expires_at=None,
    )
    app = SimpleNamespace(task_store=object())
    handler = opportunity_task_handler(app, authorization_adapter=object())

    async def exercise():
        try:
            await handler(app, task, "worker-1")
        except RuntimeError as exc:
            assert "lease expiry" in str(exc)
        else:
            raise AssertionError("Missing task lease must fail closed")

    asyncio.run(exercise())
