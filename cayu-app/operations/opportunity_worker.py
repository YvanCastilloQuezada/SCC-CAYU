"""Native CAYU worker for SCC-governed opportunity evaluations."""
from __future__ import annotations

import asyncio
import sys
import traceback
import os
from collections.abc import Awaitable, Callable
from typing import Any

from cayu import CayuApp
from cayu.tasks import (
    Task,
    TaskQuery,
    complete_managed_task,
    run_task_worker,
)

from opc_agents.cayu_opportunity_workflow import OpportunityEvaluationWorkflow
from opc_agents.scc_authorization import SCCAuthorizationAdapter

from operations.opportunity_tasks import OPPORTUNITY_EVALUATION_TASK

WORKFLOW_SESSION_PREFIX = "scc-opportunity-workflow-"
WORKER_ID = "opc-opportunity-worker"


def build_opportunity_authorization_adapter() -> SCCAuthorizationAdapter:
    """Build the trusted internal SCC client from process configuration."""
    base_url = os.environ.get("SCC_API_BASE_URL", "").strip()
    bearer_token = os.environ.get("SCC_API_BEARER_TOKEN", "").strip()
    timeout = float(os.environ.get("SCC_API_TIMEOUT_SECONDS", "5"))
    allow_internal_http = (
        os.environ.get("SCC_API_ALLOW_INTERNAL_HTTP", "").strip().lower()
        == "true"
    )
    return SCCAuthorizationAdapter(
        base_url=base_url,
        bearer_token=bearer_token,
        timeout_seconds=timeout,
        allow_insecure_internal_http=allow_internal_http,
    )


def opportunity_task_handler(
    app: CayuApp,
    *,
    authorization_adapter: SCCAuthorizationAdapter,
    environment_name: str = "local",
) -> Callable[[CayuApp, Task, str], Awaitable[None]]:
    """Create a handler bound to this process's SCC client, not task-supplied URLs."""

    async def handle(current_app: CayuApp, task: Task, worker_id: str) -> None:
        if task.type != OPPORTUNITY_EVALUATION_TASK:
            raise ValueError(f"Unsupported OPC task type: {task.type}")
        if task.lease_expires_at is None:
            raise RuntimeError("CAYU task worker supplied no active lease expiry")
        if current_app.task_store is None:
            raise RuntimeError("CAYU task store is unavailable")

        registered_environment = current_app.get_environment(environment_name)
        artifact_store = registered_environment.environment.artifact_store
        if artifact_store is None:
            raise RuntimeError(
                f"CAYU environment {environment_name!r} has no artifact store"
            )

        request = dict(task.input)
        request["task_id"] = task.id
        workflow_session_id = f"{WORKFLOW_SESSION_PREFIX}{task.id}"
        workflow = OpportunityEvaluationWorkflow(
            current_app,
            request=request,
            artifact_store=artifact_store,
            environment_name=environment_name,
            authorization_adapter=authorization_adapter,
        )

        completed_payload: dict[str, Any] | None = None
        try:
            async for event in workflow.execute(workflow_session_id):
                event_type = getattr(event, "type", None)
                if event_type:
                    print(f"[WORKER] event: {event_type}", file=sys.stderr, flush=True)
                if event_type == "workflow.completed":
                    completed_payload = dict(getattr(event, "payload", {}) or {})
        except Exception as exc:
            print(f"[WORKER] workflow.execute FAILED: {type(exc).__name__}: {exc}",
                  file=sys.stderr, flush=True)
            traceback.print_exc(file=sys.stderr)
            raise
        if completed_payload is None:
            raise RuntimeError("OPC opportunity workflow ended without workflow.completed")

        await complete_managed_task(
            current_app.task_store,
            task,
            worker_id,
            {
                "workflow_session_id": workflow_session_id,
                "workflow": "scc-opportunity-evaluation-five-phase",
                "workflow_status": "COMPLETED",
                "result": completed_payload,
            },
        )

    return handle


async def run_opportunity_worker(
    app: CayuApp,
    *,
    worker_id: str = WORKER_ID,
    stop=None,
    concurrency: int = 1,
    poll_interval_s: float = 1.0,
    max_tasks: int | None = None,
) -> int:
    """Run only the native CAYU queue entries declared for OPC evaluation."""
    if app.task_store is None:
        raise RuntimeError("CAYU task store is not configured")
    adapter = build_opportunity_authorization_adapter()
    handler = opportunity_task_handler(app, authorization_adapter=adapter)
    return await run_task_worker(
        app,
        app.task_store,
        handler,
        worker_id=worker_id,
        query=TaskQuery(type=OPPORTUNITY_EVALUATION_TASK),
        stop=stop,
        concurrency=concurrency,
        poll_interval_s=poll_interval_s,
        lease_seconds=300,
        max_tasks=max_tasks,
    )


async def _main() -> None:
    from app import build_app

    app = build_app()
    try:
        await run_opportunity_worker(app)
    finally:
        await app.aclose()


def main() -> None:
    """Console entrypoint for a separately supervised OPC worker process."""
    asyncio.run(_main())


if __name__ == "__main__":
    main()
