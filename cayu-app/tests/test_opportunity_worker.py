from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from operations.opportunity_tasks import OPPORTUNITY_EVALUATION_TASK
from operations.opportunity_worker import (
    opportunity_task_handler,
    require_opportunity_runtime,
)


class FakeAuthorizationAdapter:
    def __init__(self):
        self.calls = []

    def verify(self, request):
        self.calls.append(dict(request))
        return SimpleNamespace(
            authorization_id="auth-1",
            dispatch_intent_id="intent-1",
            runtime_execution_id="cayu-task-1",
            project_id="project-1",
            plan_id="plan-1",
            task_id="scc-task-1",
            request_digest="a" * 64,
            policy_version="opc-v1",
        )


class FakeWorkflow:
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


def test_handler_verifies_scc_and_completes_with_correlated_receipt():
    FakeWorkflow.instances.clear()
    task = SimpleNamespace(
        id="cayu-task-1",
        type=OPPORTUNITY_EVALUATION_TASK,
        input={
            "project_id": "project-1",
            "plan_id": "plan-1",
            "scc_task_id": "scc-task-1",
            "request_id": "request-1",
            "authorization_ref": "auth-1",
            "dispatch_intent_ref": "intent-1",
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
    adapter = FakeAuthorizationAdapter()
    handler = opportunity_task_handler(app, authorization_adapter=adapter)

    async def exercise():
        with patch(
            "operations.opportunity_worker.OpportunityEvaluationWorkflow",
            FakeWorkflow,
        ), patch(
            "operations.opportunity_worker.complete_managed_task",
            new_callable=AsyncMock,
        ) as complete:
            await handler(app, task, "worker-1")
            workflow = FakeWorkflow.instances[-1]
            assert adapter.calls[0]["task_id"] == "cayu-task-1"
            assert workflow.kwargs["request"]["scc_task_id"] == "scc-task-1"
            assert workflow.kwargs["artifact_store"] is artifact_store
            assert workflow.kwargs["task_worker_id"] == "worker-1"
            assert workflow.kwargs["task_lease_expires_at"] == task.lease_expires_at
            assert workflow.kwargs["authorization_adapter"] is adapter
            complete.assert_awaited_once()
            result = complete.await_args.args[3]
            assert result["workflow_status"] == "COMPLETED"
            assert result["authorization_id"] == "auth-1"
            assert result["dispatch_intent_id"] == "intent-1"
            assert result["request_digest"] == "a" * 64

    asyncio.run(exercise())


def test_handler_refuses_missing_task_lease_before_authorization():
    task = SimpleNamespace(
        id="cayu-task-2",
        type=OPPORTUNITY_EVALUATION_TASK,
        input={},
        lease_expires_at=None,
    )
    adapter = FakeAuthorizationAdapter()
    app = SimpleNamespace(task_store=object())
    handler = opportunity_task_handler(app, authorization_adapter=adapter)

    async def exercise():
        try:
            await handler(app, task, "worker-1")
        except RuntimeError as exc:
            assert "lease expiry" in str(exc)
        else:
            raise AssertionError("Missing task lease must fail closed")
        assert adapter.calls == []

    asyncio.run(exercise())


def test_runtime_preflight_rejects_missing_agents():
    app = SimpleNamespace(list_agents=lambda: [])
    with patch(
        "operations.opportunity_worker.preflight_opportunity_gpu_targets"
    ) as preflight:
        try:
            require_opportunity_runtime(app)
        except RuntimeError as exc:
            assert "missing registered agents" in str(exc)
        else:
            raise AssertionError("Missing agents must block worker startup")
        preflight.assert_not_called()
