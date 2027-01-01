"""Single native CAYU worker for SCC-governed opportunity evaluations.

SCC owns authorization and dispatch intent state. CAYU owns durable task
execution, leases, recovery, GPU preflight and workflow orchestration.
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from cayu import CayuApp
from cayu.tasks import Task, TaskQuery, complete_managed_task, run_task_worker
from opentelemetry import context as otel_context, propagate, trace

from opc_agents.cayu_opportunity_workflow import OpportunityEvaluationWorkflow
from opc_agents.scc_authorization import SCCAuthorizationAdapter, SCCAuthorizationError
from opc_agents.telemetry.metrics import (
    cayu_worker_task_duration_seconds,
    cayu_worker_task_failures_total,
    cayu_worker_tasks_total,
)

from agents.opportunity_gpu_registration import preflight_opportunity_gpu_targets
from operations.opportunity_tasks import (
    OPPORTUNITY_EVALUATION_TASK,
    OPPORTUNITY_TASK_MAX_RESTARTS,
)
from operations.worker_observability import (
    attach_remote_traceparent,
    capture_current_traceparent,
    start_loopback_worker_metrics_server,
    worker_tracer_for,
)

# --- Phase 0-5 hardening imports ---
from scc_core.security_gate import scan_request, SecurityGateError
from scc_core.observation_store import ObservationStore


WORKFLOW_SESSION_PREFIX = "scc-opportunity-workflow-"
WORKER_ID_SUFFIX = "scc-opportunity"
LEASE_SECONDS = 1800
POLL_INTERVAL_SECONDS = 1.0
EXECUTION_TIMEOUT_SECONDS = 3600
ABANDONED_RECOVERY_SECONDS = 120
ENVIRONMENT_NAME = "local"

_REQUIRED_AGENTS = frozenset({
    "opc.strategy",
    "sdlc.technical_feasibility",
    "sdlc.financial_feasibility",
    "sdlc.red_team",
    "sdlc.committee_moderator",
    "scc.reviewer",
})

TDD_STRICT_MODE = True

TDD_INSTRUCTION = """
Para cada archivo de codigo que generes, PRIMERO escribe el test, LUEGO el codigo.
"""


def _worker_log(event: str, **fields: Any) -> None:
    """Emit one flushed, secret-safe JSONL diagnostic event to stderr."""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "component": "cayu.opportunity_worker",
        "event": event,
        **fields,
    }
    print(json.dumps(record, ensure_ascii=False, sort_keys=True, default=str),
          file=sys.stderr, flush=True)


def build_opportunity_authorization_adapter() -> SCCAuthorizationAdapter:
    """Build the trusted read-only SCC client from process configuration."""
    return SCCAuthorizationAdapter(
        base_url=os.environ.get("SCC_API_BASE_URL", "").strip(),
        bearer_token=os.environ.get("SCC_API_BEARER_TOKEN", "").strip(),
        timeout_seconds=float(os.environ.get("SCC_API_TIMEOUT_SECONDS", "5")),
        allow_insecure_internal_http=(
            os.environ.get("SCC_API_ALLOW_INTERNAL_HTTP", "").strip().lower() == "true"
        ),
        workload_key_id=os.environ.get("SCC_WORKLOAD_KEY_ID", ""),
        workload_secret=os.environ.get("SCC_WORKLOAD_HMAC_SECRET", ""),
        workload_issuer=os.environ.get("SCC_WORKLOAD_ISSUER", ""),
        workload_principal_id=os.environ.get("SCC_WORKLOAD_PRINCIPAL_ID", ""),
        workload_motor_id=os.environ.get("SCC_WORKLOAD_MOTOR_ID", ""),
        workload_audience=os.environ.get("SCC_WORKLOAD_TOKEN_AUDIENCE", "scc-workload-api"),
    )


def require_opportunity_runtime(app: CayuApp) -> None:
    """Fail before claiming tasks if agents or either configured GPU target is absent."""
    missing = _REQUIRED_AGENTS - set(app.list_agents())
    if missing:
        raise RuntimeError(
            "opportunity worker cannot execute; missing registered agents: "
            + ", ".join(sorted(missing))
        )
    preflight_opportunity_gpu_targets()


def _security_gate_scan(request: dict) -> None:
    """Scan request before LLM. Fail closed on HIGH risk."""
    verdict = scan_request(request)
    if not verdict.safe:
        raise SecurityGateError(
            f"Security Gate rejected request: score={verdict.risk_score} "
            f"severity={verdict.severity} scanner={verdict.scanner} "
            f"findings={verdict.findings[:3]}"
        )


def _record_observation(*, project_id: str, agent_name: str, step_id: str,
                        kind: str, summary: str, detail: str = "") -> None:
    """Record an observation in SCC's ObservationStore."""
    try:
        db = (os.environ.get("SCC_DATABASE_PATH", "").strip()
              or os.environ.get("SCC_DB_PATH", "").strip())
        if not db:
            _worker_log("observation_skipped", reason="SCC_DATABASE_PATH/SCC_DB_PATH not configured")
            return
        store = ObservationStore(db)
        store.record(
            project_id=project_id, agent_name=agent_name, step_id=step_id,
            kind=kind, summary=summary[:500], detail=detail[:4000],
        )
    except Exception as exc:
        _worker_log("observation_write_failed", error_type=type(exc).__name__, error=str(exc))


def opportunity_task_handler(
    app: CayuApp,
    *,
    authorization_adapter: SCCAuthorizationAdapter,
    environment_name: str = ENVIRONMENT_NAME,
) -> Callable[[CayuApp, Task, str], Awaitable[None]]:
    """Create a handler bound to a trusted SCC client, never task-supplied URLs."""

    async def _handle(current_app: CayuApp, task: Task, worker_id: str) -> None:
        _worker_log("task_claimed", task_id=task.id, task_type=task.type, worker_id=worker_id)
        if task.type != OPPORTUNITY_EVALUATION_TASK:
            raise ValueError(f"unsupported opportunity task type: {task.type}")
        if task.lease_expires_at is None:
            raise RuntimeError("CAYU task worker supplied no active lease expiry")
        if getattr(task, "worker_id", None) != worker_id:
            raise RuntimeError("CAYU task claim owner does not match the active worker")
        claim_generation = getattr(task, "claim_generation", None)
        if type(claim_generation) is not int or claim_generation < 1:
            raise RuntimeError("CAYU task worker supplied no valid claim generation")
        if current_app.task_store is None:
            raise RuntimeError("CAYU task store is unavailable")
        if not isinstance(task.input, Mapping):
            raise RuntimeError("CAYU opportunity task input must be an object")

        request = dict(task.input)
        request["task_id"] = task.id
        try:
            verified = authorization_adapter.verify(request)
        except SCCAuthorizationError:
            raise
        except Exception as exc:
            raise RuntimeError(
                "SCC authorization verification failed; execution blocked"
            ) from exc

        _worker_log("authorization_verified", task_id=task.id,
                    authorization_id=verified.authorization_id,
                    dispatch_intent_id=verified.dispatch_intent_id)

        # Security Gate: scan request after authorization, before LLM
        _security_gate_scan(task.input)

        registered_environment = current_app.get_environment(environment_name)
        artifact_store = registered_environment.environment.artifact_store
        if artifact_store is None:
            raise RuntimeError(
                f"CAYU environment {environment_name!r} has no ArtifactStore"
            )

        workflow_session_id = f"{WORKFLOW_SESSION_PREFIX}{task.id}"
        traceparent_value = authorization_adapter.get_trace_context(
            verified.dispatch_intent_id
        )
        workflow = OpportunityEvaluationWorkflow(
            current_app,
            request=request,
            artifact_store=artifact_store,
            environment_name=environment_name,
            task_worker_id=worker_id,
            task_lease_expires_at=task.lease_expires_at,
            task_claim_generation=claim_generation,
            authorization_adapter=authorization_adapter,
            traceparent=traceparent_value,
        )
        attached_context = None
        if traceparent_value is not None:
            attached_context = otel_context.attach(
                attach_remote_traceparent(traceparent_value)
            )
        completion: dict[str, Any] | None = None
        worker_traceparent: str | None = None
        try:
            # The SCC trace context is the remote parent. Create a real worker span
            # beneath it so CAYU execution is visible as a distinct process segment.
            with worker_tracer_for(
                current_app, "scc-cayu.opportunity-worker"
            ).start_as_current_span(
                "cayu.opportunity.workflow",
                attributes={
                    "cayu.task.type": task.type,
                    "cayu.task.claim_generation": claim_generation,
                    "scc.dispatch_intent_id": verified.dispatch_intent_id,
                    "scc.authorization_id": verified.authorization_id,
                },
            ) as worker_span:
                async for event in workflow.execute(workflow_session_id):
                    if getattr(event, "type", None) == "workflow.completed":
                        payload = getattr(event, "payload", None)
                        if not isinstance(payload, Mapping):
                            raise RuntimeError(
                                "completed opportunity workflow returned no result object"
                            )
                        completion = dict(payload)
                if completion is not None:
                    worker_span.add_event("cayu.opportunity.workflow.completed")
                # Persist the active worker context with the task result so the
                # downstream SCC receipt/reconciliation path can retain trace linkage.
                worker_traceparent = capture_current_traceparent()
        finally:
            if attached_context is not None:
                otel_context.detach(attached_context)

        if completion is None:
            raise RuntimeError(
                "opportunity workflow ended without workflow.completed"
            )

        durable_result = {
            **completion,
            "task_id": task.id,
            "workflow_session_id": workflow_session_id,
            "workflow": "scc-opportunity-evaluation-five-phase",
            "workflow_status": "COMPLETED",
            "executor_id": worker_id,
            "claim_generation": claim_generation,
            "authorization_id": verified.authorization_id,
            "dispatch_intent_id": verified.dispatch_intent_id,
            "runtime_execution_id": verified.runtime_execution_id,
            "project_id": verified.project_id,
            "plan_id": verified.plan_id,
            "scc_task_id": verified.task_id,
            "request_digest": verified.request_digest,
            "policy_version": verified.policy_version,
        }
        if worker_traceparent is not None:
            durable_result["traceparent"] = worker_traceparent

        try:
            _record_observation(
                project_id=task.input.get("project_id", "unknown"),
                agent_name="opportunity_worker",
                step_id="workflow-completed",
                kind="result",
                summary=f"Task {task.id} completed",
                detail=str(completion)[:2000],
            )
        except Exception:
            pass

        await complete_managed_task(
            current_app.task_store, task, worker_id, durable_result
        )
        _worker_log("task_completed", task_id=task.id, worker_id=worker_id,
                    workflow_session_id=workflow_session_id)

    async def handle(current_app: CayuApp, task: Task, worker_id: str) -> None:
        started_at = time.monotonic()
        outcome = "failed"
        failure_class = "execution_or_persistence_error"
        try:
            await _handle(current_app, task, worker_id)
            outcome = "completed"
        except SCCAuthorizationError:
            failure_class = "authorization_denied"
            raise
        except SecurityGateError:
            failure_class = "security_rejected"
            raise
        except ValueError:
            failure_class = "task_contract_error"
            raise
        except Exception:
            raise
        finally:
            cayu_worker_tasks_total.labels(outcome=outcome).inc()
            if outcome == "failed":
                cayu_worker_task_failures_total.labels(
                    failure_class=failure_class
                ).inc()
            cayu_worker_task_duration_seconds.observe(
                max(0.0, time.monotonic() - started_at)
            )

    return handle


async def run_opportunity_worker(
    app: CayuApp,
    stop,
    *,
    max_tasks: int | None = None,
    recover_abandoned: bool = True,
    runtime_preflight: Callable[[CayuApp], None] = require_opportunity_runtime,
) -> int:
    """Run the sole native CAYU worker for SCC-governed opportunity tasks."""
    worker_id = f"{WORKER_ID_SUFFIX}-{os.getpid()}"
    _worker_log("worker_starting", worker_id=worker_id,
                task_type=OPPORTUNITY_EVALUATION_TASK,
                cwd=os.getcwd(), recover_abandoned=recover_abandoned,
                max_tasks=max_tasks)
    if app.task_store is None:
        _worker_log("worker_start_failed", reason="task_store_unavailable")
        raise RuntimeError("CAYU task store is not configured")

    try:
        agents = sorted(app.list_agents())
        _worker_log("runtime_preflight_started", registered_agents=agents)
        runtime_preflight(app)
        _worker_log("runtime_preflight_passed", required_agents=sorted(_REQUIRED_AGENTS),
                    gpu_targets="verified")
        adapter = build_opportunity_authorization_adapter()
    except Exception as exc:
        _worker_log("worker_start_failed", error_type=type(exc).__name__, error=str(exc))
        raise
    handler = opportunity_task_handler(
        app, authorization_adapter=adapter, environment_name=ENVIRONMENT_NAME
    )
    _worker_log("worker_polling_started", worker_id=worker_id,
                concurrency=1, lease_seconds=LEASE_SECONDS,
                poll_interval_seconds=POLL_INTERVAL_SECONDS)
    metrics_server, metrics_thread = start_loopback_worker_metrics_server(
        os.environ.get("CAYU_WORKER_METRICS_PORT"),
        setting_name="CAYU_WORKER_METRICS_PORT",
    )
    if metrics_server is not None:
        _worker_log(
            "worker_metrics_started",
            host="127.0.0.1",
            port=os.environ.get("CAYU_WORKER_METRICS_PORT", "").strip(),
        )

    try:
        completed = await run_task_worker(
            app,
            app.task_store,
            handler,
            worker_id=worker_id,
            query=TaskQuery(type=OPPORTUNITY_EVALUATION_TASK),
            stop=stop,
            concurrency=1,
            lease_seconds=LEASE_SECONDS,
            poll_interval_s=POLL_INTERVAL_SECONDS,
            max_tasks=max_tasks,
            execution_timeout_s=EXECUTION_TIMEOUT_SECONDS,
            reconcile_abandoned_after_s=(
                ABANDONED_RECOVERY_SECONDS if recover_abandoned else None
            ),
            restart_abandoned=True if recover_abandoned else None,
            max_abandoned_restarts=(
                OPPORTUNITY_TASK_MAX_RESTARTS if recover_abandoned else None
            ),
        )
        _worker_log("worker_stopped", worker_id=worker_id, completed_tasks=completed)
        return completed
    except Exception as exc:
        _worker_log("worker_failed", worker_id=worker_id,
                    error_type=type(exc).__name__, error=str(exc))
        raise
    finally:
        if metrics_server is not None:
            metrics_server.shutdown()
            metrics_server.server_close()
        if metrics_thread is not None:
            metrics_thread.join(timeout=5)
