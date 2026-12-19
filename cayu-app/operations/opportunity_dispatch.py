"""SCC-controlled, idempotent submission of OPC work into native CAYU tasks."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from cayu import CayuApp
from cayu.tasks import Task, TaskCreate

from opc_agents.opportunity_digest import opportunity_request_digest

from operations.opportunity_tasks import OPPORTUNITY_EVALUATION_TASK


class SCCDispatchSubmissionError(RuntimeError):
    """Raised when an SCC dispatch cannot be safely submitted to CAYU."""


def _task_id(intent_id: str) -> str:
    # Stable across retries and process restarts; never generate a fresh ID here.
    return f"scc-opportunity-{intent_id}"


def _task_input(request: Mapping[str, Any], intent_id: str) -> dict[str, Any]:
    return {
        "project_id": request["project_id"],
        "plan_id": request["plan_id"],
        "scc_task_id": request["scc_task_id"],
        "request_id": request["request_id"],
        "authorization_ref": request["authorization_ref"],
        "dispatch_intent_ref": intent_id,
        "request_digest": request["request_digest"],
        "idea": request["idea"],
        "context": dict(request.get("context") or {}),
    }


def _assert_same_task(task: Task, *, expected_input: dict[str, Any]) -> None:
    if task.type != OPPORTUNITY_EVALUATION_TASK or dict(task.input) != expected_input:
        raise SCCDispatchSubmissionError(
            "A CAYU task already exists for this SCC intent but its type or immutable input differs"
        )


async def submit_opportunity_evaluation(
    app: CayuApp,
    *,
    request: Mapping[str, Any],
    scc_dispatch_client: Any,
    worker_id: str,
    lease_seconds: int = 90,
) -> Task:
    """Claim SCC intent, create/recover one deterministic CAYU task, record its identity.

    The SCC client must implement get_intent, claim_intent,
    claim_submission_recovery, mark_submission_started, and
    record_runtime_submission. A submission that may have succeeded is recovered
    by looking up the same deterministic task ID; it is never replaced.
    """
    if not isinstance(request, Mapping):
        raise TypeError("request must be a mapping")
    if not isinstance(worker_id, str) or not worker_id.strip():
        raise ValueError("worker_id is required")
    if app.task_store is None:
        raise RuntimeError("CAYU task store is not configured")

    intent_id = request.get("dispatch_intent_ref")
    authorization_id = request.get("authorization_ref")
    if not isinstance(intent_id, str) or not intent_id.strip():
        raise SCCDispatchSubmissionError("dispatch_intent_ref is required")
    if not isinstance(authorization_id, str) or not authorization_id.strip():
        raise SCCDispatchSubmissionError("authorization_ref is required")

    digest = opportunity_request_digest(request)
    if digest != request.get("request_digest"):
        raise SCCDispatchSubmissionError(
            "Opportunity request content does not match the SCC-authorized digest"
        )

    expected_input = _task_input(request, intent_id)
    deterministic_task_id = _task_id(intent_id)
    intent = await scc_dispatch_client.get_intent(intent_id)

    expected_scope = {
        "authorization_id": authorization_id,
        "project_id": request["project_id"],
        "plan_id": request["plan_id"],
        "task_id": request["scc_task_id"],
        "request_digest": digest,
    }
    for field, expected in expected_scope.items():
        if intent.get(field) != expected:
            raise SCCDispatchSubmissionError(f"SCC dispatch intent scope mismatch: {field}")

    if intent.get("state") in {"SUBMITTED", "SUCCEEDED"}:
        if intent.get("runtime_name") != "cayu" or intent.get("runtime_execution_id") != deterministic_task_id:
            raise SCCDispatchSubmissionError("SCC intent has a different recorded runtime identity")
        existing = await app.task_store.load_task(deterministic_task_id)
        if existing is None:
            raise SCCDispatchSubmissionError(
                "SCC records a CAYU task identity that cannot be loaded; reconcile before retry"
            )
        _assert_same_task(existing, expected_input=expected_input)
        return existing

    state = intent.get("state")
    if state == "PREPARED":
        claimed = await scc_dispatch_client.claim_intent(
            intent_id, worker_id=worker_id, lease_seconds=lease_seconds
        )
    elif state in {"UNKNOWN", "SUBMISSION_STARTED"}:
        # The server-side lease and fencing token decide whether recovery is safe.
        claimed = await scc_dispatch_client.claim_submission_recovery(
            intent_id, worker_id=worker_id, lease_seconds=lease_seconds
        )
    else:
        raise SCCDispatchSubmissionError(
            f"SCC dispatch intent is not submit-ready: {state!r}"
        )

    fencing_token = claimed.get("fencing_token")
    if isinstance(fencing_token, bool) or not isinstance(fencing_token, int) or fencing_token < 1:
        raise SCCDispatchSubmissionError("SCC returned an invalid dispatch fencing token")

    started = await scc_dispatch_client.mark_submission_started(
        intent_id, worker_id=worker_id, fencing_token=fencing_token
    )
    if started.get("state") != "SUBMISSION_STARTED":
        raise SCCDispatchSubmissionError("SCC did not confirm submission-started state")

    task = await app.task_store.load_task(deterministic_task_id)
    if task is None:
        try:
            task = await app.create_task(
                TaskCreate(
                    task_id=deterministic_task_id,
                    type=OPPORTUNITY_EVALUATION_TASK,
                    title="SCC-governed OPC opportunity evaluation",
                    description="Execute only the opportunity evaluation authorized by SCC.",
                    event_id=f"scc-dispatch-intent:{intent_id}",
                    input=expected_input,
                    metadata={
                        "scc_dispatch_intent_id": intent_id,
                        "scc_authorization_id": authorization_id,
                        "scc_request_digest": digest,
                    },
                )
            )
        except Exception:
            # The create call may have committed before its response was lost.
            recovered = await app.task_store.load_task(deterministic_task_id)
            if recovered is None:
                raise
            task = recovered

    _assert_same_task(task, expected_input=expected_input)
    recorded = await scc_dispatch_client.record_runtime_submission(
        intent_id,
        runtime_name="cayu",
        runtime_execution_id=deterministic_task_id,
        status="QUEUED",
    )
    if recorded.get("runtime_name") != "cayu" or recorded.get(
        "runtime_execution_id"
    ) != deterministic_task_id:
        raise SCCDispatchSubmissionError("SCC did not persist the exact CAYU task identity")
    if recorded.get("state") != "SUBMITTED":
        raise SCCDispatchSubmissionError("SCC did not confirm SUBMITTED state")
    return task
