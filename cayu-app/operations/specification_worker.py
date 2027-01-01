"""Native CAYU worker for specialist specification-contribution tasks."""
from __future__ import annotations

import json
import os
import sys
import time
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from cayu import CayuApp
from cayu.tasks import Task, TaskQuery, complete_managed_task, run_task_worker
from opentelemetry import context as otel_context
from opc_agents.telemetry.metrics import (
    cayu_worker_task_duration_seconds,
    cayu_worker_task_failures_total,
    cayu_worker_tasks_total,
)
from operations.worker_observability import attach_remote_traceparent, start_loopback_worker_metrics_server, worker_tracer_for

from opc_agents.cayu_specification_workflow import SpecificationContributionWorkflow
from opc_agents.specification_contribution import (
    SpecificationContribution, SpecificationRequirement,
)
from operations.specification_tasks import (
    SPECIFICATION_CONTRIBUTION_TASK, SPECIFICATION_TASK_MAX_RESTARTS,
    _json_value as _normalize_json_value,
)


def _worker_log(event: str, **fields: Any) -> None:
    """Emit secret-safe diagnostics for task failures and lifecycle transitions."""
    print(json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "component": "cayu.specification_worker",
        "event": event,
        **fields,
    }, ensure_ascii=False, sort_keys=True, default=str), file=sys.stderr, flush=True)


def _validate_contribution(raw: Mapping[str, Any], task_input: Mapping[str, Any]) -> dict[str, Any]:
    """Rebuild the typed contract so JSON-schema conformance is not the only gate."""
    if not isinstance(raw, Mapping):
        raise ValueError("specialist contribution must be an object")
    requirements_raw = raw.get("requirements")
    if not isinstance(requirements_raw, list):
        raise ValueError("contribution requirements must be a list")
    requirements = tuple(SpecificationRequirement(**item) for item in requirements_raw)
    contribution = SpecificationContribution(
        contract=raw.get("contract"),
        project_id=raw.get("project_id"),
        request_id=raw.get("request_id"),
        route=raw.get("route"),
        contributor_agent_id=raw.get("contributor_agent_id"),
        contribution_id=raw.get("contribution_id"),
        scope=raw.get("scope"),
        requirements=requirements,
        evidence_refs=tuple(raw.get("evidence_refs", ())),
        dependencies=tuple(raw.get("dependencies", ())),
        workstream_id=raw.get("workstream_id", ""),
        workstream_kind=raw.get("workstream_kind", ""),
        existing_asset_id=raw.get("existing_asset_id", ""),
        assumptions=tuple(raw.get("assumptions", ())),
        unknowns=tuple(raw.get("unknowns", ())),
        artifact_type=raw.get("artifact_type", ""),
        artifact_payload=raw.get("artifact_payload"),
        version=raw.get("version", "1.0.0"),
    )
    if (contribution.project_id, contribution.request_id, contribution.route,
        contribution.contributor_agent_id) != (
        task_input["project_id"], task_input["request_id"],
        task_input["route"], task_input["agent_id"]
    ):
        raise ValueError("validated contribution identity differs from native task scope")
    return contribution.canonical_payload()


def specification_task_handler(app: CayuApp):
    """Execute a single Director assignment and persist its validated task result."""
    async def _handle(current_app: CayuApp, task: Task, worker_id: str) -> None:
        _worker_log("task_claimed", task_id=task.id, worker_id=worker_id)
        if task.type != SPECIFICATION_CONTRIBUTION_TASK:
            raise ValueError(f"unsupported specification task type: {task.type}")
        if task.lease_expires_at is None or getattr(task, "worker_id", None) != worker_id:
            raise RuntimeError("active CAYU task lease and worker ownership are required")
        generation = getattr(task, "claim_generation", None)
        if type(generation) is not int or generation < 1:
            raise RuntimeError("valid CAYU claim generation is required")
        if current_app.task_store is None or not isinstance(task.input, Mapping):
            raise RuntimeError("CAYU task store and object input are required")
        request = dict(task.input)
        # Correlation metadata is consumed by the worker wrapper, not exposed
        # as specialist prompt/request content.
        request.pop("traceparent", None)
        request["task_id"] = task.id
        workflow = SpecificationContributionWorkflow(current_app, request=request)
        try:
            completed = None
            async for event in workflow.execute(f"specification-contribution-{task.id}"):
                if getattr(event, "type", None) == "workflow.completed":
                    payload = getattr(event, "payload", None)
                    if not isinstance(payload, Mapping):
                        raise RuntimeError("CAYU workflow completed without an object payload")
                    completed = dict(payload)
            if completed is None:
                raise RuntimeError("specification workflow ended without completion")
            contribution = _validate_contribution(completed.get("contribution"), request)
        except Exception as exc:
            _worker_log("task_execution_failed", task_id=task.id,
                        error_type=type(exc).__name__, error=str(exc))
            raise
        result = {
            "contract": "scc.specification.execution-result.v1",
            "project_id": request["project_id"],
            "request_id": request["request_id"],
            "route": request["route"],
            "section_id": request["section_id"],
            "agent_id": request["agent_id"],
            "assignment_task_id": task.id,
            "executor_id": worker_id,
            "claim_generation": generation,
            **({"traceparent": task.input["traceparent"]} if isinstance(task.input.get("traceparent"), str) else {}),
            "manifest_id": completed["manifest_id"],
            "manifest_digest_sha256": completed["manifest_digest_sha256"],
            "contribution": contribution,
        }
        # dataclasses.asdict preserves tuple fields; CAYU durable task results
        # require portable JSON arrays, so normalize the entire result before write.
        result = _normalize_json_value(result)
        await complete_managed_task(current_app.task_store, task, worker_id, result)
        _worker_log("task_completed", task_id=task.id, worker_id=worker_id,
                    manifest_digest_sha256=result["manifest_digest_sha256"])
    async def handle(current_app: CayuApp, task: Task, worker_id: str) -> None:
        started_at = time.monotonic()
        outcome = "failed"
        failure_class = "execution_or_persistence_error"
        remote = attach_remote_traceparent(
            task.input.get("traceparent") if isinstance(task.input, Mapping) else None
        )
        context_token = otel_context.attach(remote)
        try:
            with worker_tracer_for(current_app, "scc-cayu.specification-worker").start_as_current_span(
                "cayu.specification.contribution",
                attributes={"cayu.task.type": task.type, "cayu.worker.id": worker_id},
            ) as span:
                await _handle(current_app, task, worker_id)
                outcome = "completed"
                span.add_event("cayu.specification.contribution.completed")
        except ValueError:
            failure_class = "validation_error"
            raise
        except Exception:
            raise
        finally:
            cayu_worker_tasks_total.labels(outcome=outcome).inc()
            if outcome == "failed":
                cayu_worker_task_failures_total.labels(
                    failure_class=failure_class
                ).inc()
            cayu_worker_task_duration_seconds.observe(max(0.0, time.monotonic() - started_at))
            otel_context.detach(context_token)

    return handle


async def _run_specification_worker(
    app: CayuApp, stop, *, max_tasks: int | None = None,
    recover_abandoned: bool = True,
    runtime_preflight=None,
) -> int:
    """Internal bounded runner used by tests; production entrypoint stays CLI-compatible."""
    if app.task_store is None:
        raise RuntimeError("CAYU task store is not configured")
    if runtime_preflight is not None:
        runtime_preflight(app)
    worker_id = f"scc-specification-{os.getpid()}"
    metrics_server, metrics_thread = start_loopback_worker_metrics_server(
        os.environ.get("CAYU_SPECIFICATION_WORKER_METRICS_PORT"),
        setting_name="CAYU_SPECIFICATION_WORKER_METRICS_PORT",
    )
    try:
        return await run_task_worker(
            app, app.task_store, specification_task_handler(app),
            worker_id=worker_id,
            query=TaskQuery(type=SPECIFICATION_CONTRIBUTION_TASK),
            stop=stop, concurrency=1, lease_seconds=1800, poll_interval_s=1.0,
            max_tasks=max_tasks, execution_timeout_s=3600,
            reconcile_abandoned_after_s=120 if recover_abandoned else None,
            restart_abandoned=True if recover_abandoned else None,
            max_abandoned_restarts=SPECIFICATION_TASK_MAX_RESTARTS if recover_abandoned else None,
        )
    finally:
        if metrics_server is not None:
            metrics_server.shutdown()
            metrics_server.server_close()
        if metrics_thread is not None:
            metrics_thread.join(timeout=5)


async def run_specification_worker(app: CayuApp, stop) -> None:
    """CAYU CLI entrypoint with the exact native (app, stop) signature."""
    await _run_specification_worker(app, stop)
