"""Separate native CAYU worker for specification verification tasks."""
from __future__ import annotations
import hashlib, json, os, sys, time
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any
from cayu import CayuApp
from cayu.tasks import Task, TaskQuery, complete_managed_task, run_task_worker
from opentelemetry import context as otel_context
from opc_agents.telemetry.metrics import cayu_worker_task_duration_seconds, cayu_worker_tasks_total
from operations.worker_observability import attach_remote_traceparent, start_loopback_worker_metrics_server, worker_tracer_for
from opc_agents.specification_test_cases import (
    SpecificationTestCase, SpecificationVerificationRunnerRegistry,
    build_specification_verification_task_result, execute_specification_test_case,
)
from opc_agents.specification_verification import (
    build_specification_verification_link, persist_specification_verification_evidence,
)
from operations.specification_tasks import _json_value
from operations.specification_verification_tasks import SPECIFICATION_VERIFICATION_TASK

def _log(event: str, **fields: Any) -> None:
    print(json.dumps({"timestamp":datetime.now(timezone.utc).isoformat(),
        "component":"cayu.specification_verification_worker","event":event,**fields},
        ensure_ascii=False,sort_keys=True,default=str),file=sys.stderr,flush=True)

def _case_from_input(raw: Mapping[str, Any]) -> SpecificationTestCase:
    return SpecificationTestCase(
        test_case_id=raw["test_case_id"],project_id=raw["project_id"],request_id=raw["request_id"],
        route=raw["route"],requirement_id=raw["requirement_id"],
        contribution_digest_sha256=raw["contribution_digest_sha256"],
        acceptance_criterion=raw["acceptance_criterion"],verification_method=raw["verification_method"],
        section_id=raw.get("section_id", ""),
    )

def specification_verification_task_handler(app: CayuApp, registry: SpecificationVerificationRunnerRegistry):
    if not isinstance(registry,SpecificationVerificationRunnerRegistry):
        raise TypeError("trusted verification runner registry is required")
    async def _handle(current_app: CayuApp, task: Task, worker_id: str) -> None:
        if task.type != SPECIFICATION_VERIFICATION_TASK:
            raise ValueError(f"unsupported verification task type: {task.type}")
        if task.lease_expires_at is None or getattr(task,"worker_id",None) != worker_id:
            raise RuntimeError("active CAYU task lease and worker ownership are required")
        generation=getattr(task,"claim_generation",None)
        if type(generation) is not int or generation < 1:
            raise RuntimeError("valid CAYU claim generation is required")
        if current_app.task_store is None or not isinstance(task.input,Mapping):
            raise RuntimeError("CAYU TaskStore and object task input are required")
        request=dict(task.input); case=_case_from_input(request); runner_id=request["runner_id"]
        registry.resolve(runner_id)
        outcome=execute_specification_test_case(case,runner_id=runner_id,registry=registry)
        task_result=build_specification_verification_task_result(
            case,outcome,task_id=task.id,executor_id=worker_id,claim_generation=generation)
        traceparent = task.input.get("traceparent")
        if isinstance(traceparent, str):
            task_result = {**task_result, "traceparent": traceparent}
        try:
            environment=current_app.get_environment("local").environment
            artifact_store=environment.artifact_store
        except Exception as exc:
            raise RuntimeError("CAYU local environment ArtifactStore is unavailable") from exc
        if artifact_store is None:
            raise RuntimeError("CAYU local environment ArtifactStore is unavailable")
        readback=await persist_specification_verification_evidence(
            artifact_store,task_result=task_result,evidence_content=outcome.evidence_content,
            evidence_content_type=outcome.evidence_content_type,environment_name="local")
        verification_id="specvl_"+hashlib.sha256(f"{task.id}:{case.test_case_id}".encode()).hexdigest()[:32]
        link=build_specification_verification_link(
            verification_id=verification_id,planned_case=case,task_result=task_result,artifact_readback=readback)
        durable=_json_value({**task_result,"verification_link":{"contract":link.CONTRACT,**link.canonical_payload()},
            "verification_link_digest_sha256":link.digest_sha256,"artifact_id":readback["artifact_id"],
            "artifact_store_id":readback["artifact_store_id"],
            "evidence_digest_sha256":link.evidence_digest_sha256,"artifact_readback_verified":True})
        await complete_managed_task(current_app.task_store,task,worker_id,durable)
        _log("verification_task_completed",task_id=task.id,test_case_id=case.test_case_id,
            runner_id=runner_id,result=outcome.result,evidence_digest_sha256=link.evidence_digest_sha256)
    async def handle(current_app: CayuApp, task: Task, worker_id: str) -> None:
        started_at = time.monotonic()
        outcome = "failed"
        remote = attach_remote_traceparent(
            task.input.get("traceparent") if isinstance(task.input, Mapping) else None
        )
        context_token = otel_context.attach(remote)
        try:
            with worker_tracer_for(current_app, "scc-cayu.specification-verification-worker").start_as_current_span(
                "cayu.specification.verification",
                attributes={"cayu.task.type": task.type, "cayu.worker.id": worker_id},
            ) as span:
                await _handle(current_app, task, worker_id)
                outcome = "completed"
                span.add_event("cayu.specification.verification.completed")
        finally:
            cayu_worker_tasks_total.labels(outcome=outcome).inc()
            cayu_worker_task_duration_seconds.observe(max(0.0, time.monotonic() - started_at))
            otel_context.detach(context_token)

    return handle

async def _run_specification_verification_worker(
    app: CayuApp, stop, *, registry: SpecificationVerificationRunnerRegistry,
    max_tasks: int | None = None,
    lease_seconds: int = 1800,
    reconcile_abandoned_after_s: float = 120,
    restart_abandoned: bool = True,
    max_abandoned_restarts: int = 2,
) -> int:
    if app.task_store is None:
        raise RuntimeError("CAYU TaskStore is unavailable")
    if not isinstance(registry, SpecificationVerificationRunnerRegistry):
        raise TypeError("trusted verification runner registry is required")
    worker_id = f"scc-specification-verification-{os.getpid()}"
    _log("worker_starting", worker_id=worker_id, task_type=SPECIFICATION_VERIFICATION_TASK,
         runner_ids=registry.runner_ids(), max_tasks=max_tasks)
    metrics_server, metrics_thread = start_loopback_worker_metrics_server(
        os.environ.get("CAYU_SPECIFICATION_VERIFICATION_WORKER_METRICS_PORT"),
        setting_name="CAYU_SPECIFICATION_VERIFICATION_WORKER_METRICS_PORT",
    )
    try:
        completed = await run_task_worker(
            app, app.task_store, specification_verification_task_handler(app, registry),
            worker_id=worker_id, query=TaskQuery(type=SPECIFICATION_VERIFICATION_TASK),
            stop=stop, concurrency=1, lease_seconds=lease_seconds, poll_interval_s=1.0,
            max_tasks=max_tasks, execution_timeout_s=3600,
            reconcile_abandoned_after_s=reconcile_abandoned_after_s, restart_abandoned=restart_abandoned,
            max_abandoned_restarts=max_abandoned_restarts,
        )
    finally:
        if metrics_server is not None:
            metrics_server.shutdown()
            metrics_server.server_close()
        if metrics_thread is not None:
            metrics_thread.join(timeout=5)
    _log("worker_stopped", worker_id=worker_id, completed_tasks=completed)
    return completed


async def run_specification_verification_worker(app: CayuApp, stop) -> int:
    """CAYU process entrypoint; trusted probes come only from process config."""
    from opc_agents.specification_test_cases import (
        build_service_contract_runner_registry_from_environment,
    )
    registry = build_service_contract_runner_registry_from_environment()
    return await _run_specification_verification_worker(app, stop, registry=registry)
