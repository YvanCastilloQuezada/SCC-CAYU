"""SCC-controlled, idempotent submission of OPC work into native CAYU tasks."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from cayu import CayuApp
from cayu.tasks import (
    Task,
    TaskCreate,
    TaskCreationConflict,
    TaskCreationOperation,
    TaskCreationResultDeleted,
)

from opc_agents.opportunity_digest import opportunity_request_digest

from operations.opportunity_tasks import (
    OPPORTUNITY_EVALUATION_TASK,
    OPPORTUNITY_TASK_MAX_RESTARTS,
)


class SCCDispatchSubmissionError(RuntimeError):
    """Raised when an SCC dispatch cannot be safely submitted to CAYU."""


def _task_id(intent_id: str) -> str:
    # Stable across retries and process restarts; never generate a fresh ID here.
    return f"scc-opportunity-{intent_id}"


def _task_input(request: Mapping[str, Any], intent_id: str) -> dict[str, Any]:
    result = {
        "project_id": request["project_id"],
        "plan_id": request["plan_id"],
        "scc_task_id": request["scc_task_id"],
        "request_id": request["request_id"],
        "authorization_ref": request["authorization_ref"],
        "dispatch_intent_ref": intent_id,
        "authorization_id": request.get("authorization_id", request["authorization_ref"]),
        "authorization_request_digest": request.get("authorization_request_digest"),
        "request_digest": request["request_digest"],
        "idea": request["idea"],
        "context": dict(request.get("context") or {}),
    }
    if result["authorization_request_digest"] is None:
        result.pop("authorization_request_digest")
    route_c_fields = (
        "snapshot_id", "snapshot_digest_sha256", "authorized_workstream_ids",
    )
    supplied = [field for field in route_c_fields if field in request]
    if supplied and len(supplied) != len(route_c_fields):
        raise SCCDispatchSubmissionError(
            "Route C dispatch requires Snapshot ID, digest and workstream scope together"
        )
    if supplied:
        snapshot_id = request["snapshot_id"]
        snapshot_digest = request["snapshot_digest_sha256"]
        workstreams = request["authorized_workstream_ids"]
        if not isinstance(snapshot_id, str) or not snapshot_id.strip():
            raise SCCDispatchSubmissionError("Route C Snapshot ID is invalid")
        if not isinstance(snapshot_digest, str) or len(snapshot_digest) != 64 or any(
            char not in "0123456789abcdef" for char in snapshot_digest
        ):
            raise SCCDispatchSubmissionError("Route C Snapshot digest must be lowercase SHA-256")
        if not isinstance(workstreams, (list, tuple)) or any(
            not isinstance(item, str) or not item.strip() for item in workstreams
        ) or len(workstreams) != len(set(workstreams)):
            raise SCCDispatchSubmissionError("Route C workstream scope is invalid")
        context = dict(result["context"])
        for context_field, expected_value in (
            ("snapshot_id", snapshot_id),
            ("snapshot_digest", snapshot_digest),
        ):
            existing = context.get(context_field)
            # Preserve the authorized context value verbatim: opportunity_request_digest
            # hashes the request's context, so rewriting it here would invalidate the
            # authorized request_digest. Only fill missing fields; validate equality
            # without mutating what SCC authorized.
            if existing is None:
                context[context_field] = expected_value
                continue
            equivalent = existing == expected_value or (
                context_field == "snapshot_digest"
                and existing == f"sha256:{expected_value}"
            )
            if not equivalent:
                raise SCCDispatchSubmissionError(
                    f"Route C context conflicts with authorized {context_field}"
                )
            # keep existing verbatim
        result["context"] = context
        result.update({
            "snapshot_id": snapshot_id,
            "snapshot_digest_sha256": snapshot_digest,
            "authorized_workstream_ids": list(workstreams),
        })
        project_snapshot = request.get("project_context_snapshot")
        if project_snapshot is not None:
            if not isinstance(project_snapshot, Mapping):
                raise SCCDispatchSubmissionError(
                    "Route C project context Snapshot must be an object"
                )
            if (
                project_snapshot.get("snapshot_id") != snapshot_id
                or project_snapshot.get("snapshot_digest") not in {
                    snapshot_digest, f"sha256:{snapshot_digest}"
                }
            ):
                raise SCCDispatchSubmissionError(
                    "Route C project context Snapshot does not match its authorized ID and digest"
                )
            result["project_context_snapshot"] = dict(project_snapshot)
    return result


def _assert_same_task(task: Task, *, expected_input: dict[str, Any]) -> None:
    if task.type != OPPORTUNITY_EVALUATION_TASK or dict(task.input) != expected_input:
        raise SCCDispatchSubmissionError(
            "A CAYU task already exists for this SCC intent but its type or immutable input differs"
        )


async def _create_or_recover_task(
    app: CayuApp,
    *,
    task_id: str,
    request_input: dict[str, Any],
    intent_id: str,
    authorization_id: str,
    digest: str,
) -> Task:
    """Create or replay one task through CAYU's native exact-operation API.

    The native creation receipt, not a preflight task lookup, is the authority
    for ambiguous retries. A legacy task without the retained operation receipt
    must conflict; it must never be silently adopted as an exact replay.
    """
    store = app.task_store
    if store is None or not store.supports_task_creation_operations:
        raise SCCDispatchSubmissionError(
            "CAYU task store does not support native exact task-creation operations"
        )

    try:
        declaration = app.get_task_type(OPPORTUNITY_EVALUATION_TASK)
    except KeyError:
        raise SCCDispatchSubmissionError(
            "CAYU opportunity task type is not registered"
        ) from None

    request = TaskCreate(
        task_id=task_id,
        type=OPPORTUNITY_EVALUATION_TASK,
        title="SCC-governed OPC opportunity evaluation",
        description="Execute only the opportunity evaluation authorized by SCC.",
        input=request_input,
        restartable=True,
        max_restarts=OPPORTUNITY_TASK_MAX_RESTARTS,
        metadata={
            "scc_dispatch_intent_id": intent_id,
            "scc_authorization_id": authorization_id,
            "scc_request_digest": digest,
        },
    )
    operation = TaskCreationOperation(
        operation_id=intent_id,
        declaration=declaration,
    )
    try:
        task = await app.create_task_operation(request, operation)
    except TaskCreationResultDeleted as exc:
        raise SCCDispatchSubmissionError(
            "CAYU's exact task-creation receipt exists but its task was deleted"
        ) from exc
    except TaskCreationConflict as exc:
        raise SCCDispatchSubmissionError(
            "CAYU rejected exact task replay because operation identity or content conflicts"
        ) from exc
    except NotImplementedError as exc:
        raise SCCDispatchSubmissionError(
            "CAYU task store does not implement native exact task creation"
        ) from exc
    _assert_same_task(task, expected_input=request_input)
    if task.id != task_id:
        raise SCCDispatchSubmissionError(
            "CAYU native creation returned a task identity different from the stable operation identity"
        )
    return task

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
    by replaying the same native CAYU creation operation; task presence alone
    is not accepted as proof of an exact replay.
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

    route_c_fields = ("snapshot_id", "snapshot_digest_sha256", "authorized_workstream_ids")
    if any(field in request for field in route_c_fields):
        if any(field not in request for field in route_c_fields):
            raise SCCDispatchSubmissionError("Route C dispatch scope is incomplete")
        expected_route_c = {
            "snapshot_id": request["snapshot_id"],
            "approved_snapshot_digest": request["snapshot_digest_sha256"],
            "authorized_workstream_ids": list(request["authorized_workstream_ids"]),
        }
        for field, expected in expected_route_c.items():
            actual = intent.get(field)
            if field == "authorized_workstream_ids" and isinstance(actual, (list, tuple)):
                actual = list(actual)
            if actual != expected:
                raise SCCDispatchSubmissionError(
                    f"SCC Route C dispatch intent scope mismatch: {field}"
                )

    if intent.get("state") in {"SUBMITTED", "SUCCEEDED"}:
        if intent.get("runtime_name") != "cayu" or intent.get("runtime_execution_id") != deterministic_task_id:
            raise SCCDispatchSubmissionError("SCC intent has a different recorded runtime identity")
        if intent.get("state") == "SUCCEEDED":
            # A terminal SCC success must still be backed by CAYU's native
            # creation receipt. Do not infer exact replay from task presence.
            return await _create_or_recover_task(
                app, task_id=deterministic_task_id, request_input=expected_input,
                intent_id=intent_id, authorization_id=authorization_id, digest=digest,
            )
        # SUBMITTED reserves the exact runtime identity before task visibility.
        # Always replay the native operation: task lookup alone cannot prove
        # that this operation_id created this exact immutable task payload.
        return await _create_or_recover_task(
            app, task_id=deterministic_task_id, request_input=expected_input,
            intent_id=intent_id, authorization_id=authorization_id, digest=digest,
        )

    state = intent.get("state")
    if state in {"PREPARED", "CLAIMED"}:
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

    # Reserve the deterministic identity in SCC BEFORE making the task visible
    # to CAYU workers. This closes the startup race: workers only see tasks after
    # SCC already reports SUBMITTED. If creation later fails, retry the same ID.
    recorded = await scc_dispatch_client.record_runtime_submission(
        intent_id,
        worker_id=worker_id,
        fencing_token=fencing_token,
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
    return await _create_or_recover_task(
        app, task_id=deterministic_task_id, request_input=expected_input,
        intent_id=intent_id, authorization_id=authorization_id, digest=digest,
    )
