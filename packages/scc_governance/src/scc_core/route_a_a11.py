"""Route A A8 Snapshot and execution authorization gate.

A8 is the canonical phase "SNAPSHOT_Y_AUTORIZACION". It consumes the
persistent Route A ledger and emits an execution authorization for the exact
Snapshot. The Snapshot ID must be supplied explicitly by the caller; this
module never guesses it from a fragile LIKE lookup.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from datetime import datetime, timedelta, timezone

from .execution_governance import ExecutionGovernanceStore, opportunity_request_digest
from .project_context_snapshot import verify_snapshot_digest
from .project_context_snapshot_store import ProjectContextSnapshotStore
from .errors import NotFoundError
from .route_a_ledger import SQLiteRouteALedger


@dataclass(frozen=True)
class RouteAExecutionAuthorization:
    authorization_id: str
    project_id: str
    plan_id: str
    task_id: str
    principal_id: str
    snapshot_id: str
    snapshot_digest_sha256: str
    request_digest: str
    decision: str


class RouteAA8Error(RuntimeError):
    """Raised when the A8 execution authorization gate cannot be satisfied."""


def authorize_route_a_execution(
    *,
    database: str,
    project_id: str,
    request_id: str,
    snapshot_id: str,
    plan_id: str,
    task_id: str,
    principal_id: str,
    idea: str,
    policy_version: str,
    max_tokens: int,
    max_cost_microunits: int,
    allowed_actions: tuple[str, ...],
    allowed_motor_ids: tuple[str, ...],
    authorization_idempotency_key: str,
    expires_in_seconds: int = 600,
) -> RouteAExecutionAuthorization:
    if not isinstance(snapshot_id, str) or not snapshot_id.strip():
        raise RouteAA8Error("snapshot_id must be a non-empty string")
    ledger = SQLiteRouteALedger(database)
    ledger.assert_ready_for_execution(project_id=project_id, request_id=request_id)

    snapshots = ProjectContextSnapshotStore(database)
    try:
        snapshot = snapshots.get(
            snapshot_id=snapshot_id,
            project_id=project_id,
            principal_id=principal_id,
        )
    except NotFoundError:
        raise RouteAA8Error(
            f"No persisted Snapshot for this project/request: {snapshot_id}"
        ) from None
    if not verify_snapshot_digest(snapshot):
        raise RouteAA8Error("Persisted Snapshot digest is invalid")
    project_section = snapshot.get("project") or {}
    if not isinstance(project_section, dict) or project_section.get("project_id") != project_id:
        raise RouteAA8Error("Snapshot project_id does not match")
    request_section = snapshot.get("request") or {}
    if isinstance(request_section, dict):
        snapshot_request_id = request_section.get("request_id")
    else:
        snapshot_request_id = snapshot.get("request_id")
    if snapshot_request_id != request_id:
        raise RouteAA8Error("Snapshot request_id does not match")
    snapshot_digest_hex = snapshot["snapshot_digest"].removeprefix("sha256:")
    request_digest = opportunity_request_digest(
        project_id=project_id,
        plan_id=plan_id,
        scc_task_id=task_id,
        request_id=request_id,
        idea=idea,
        context={
            "snapshot_id": snapshot["snapshot_id"],
            "snapshot_digest": snapshot["snapshot_digest"],
        },
    )
    governance = ExecutionGovernanceStore(database)
    try:
        snapshot_created_at = datetime.fromisoformat(
            snapshot["created_at"].replace("Z", "+00:00")
        )
        snapshot_expires_at = datetime.fromisoformat(
            snapshot["expires_at"].replace("Z", "+00:00")
        )
    except (KeyError, TypeError, ValueError):
        raise RouteAA8Error("Snapshot creation/expiry timestamps are invalid") from None
    if snapshot_created_at.tzinfo is None or snapshot_expires_at.tzinfo is None:
        raise RouteAA8Error("Snapshot creation/expiry timestamps must include a timezone")
    authorization_expires_at = min(
        snapshot_created_at + timedelta(seconds=expires_in_seconds),
        snapshot_expires_at,
    )
    if authorization_expires_at <= datetime.now(timezone.utc):
        raise RouteAA8Error("Snapshot is expired; A8 cannot create or replay an expired authorization")

    authorization = governance.authorize(
        project_id=project_id,
        plan_id=plan_id,
        task_id=task_id,
        principal_id=principal_id,
        decision="ALLOW",
        policy_version=policy_version,
        limits={
            "max_tokens": max_tokens,
            "max_cost_microunits": max_cost_microunits,
            "allowed_actions": list(allowed_actions),
            "allowed_motor_ids": list(allowed_motor_ids),
        },
        expires_at=authorization_expires_at.isoformat(),
        request_digest=request_digest,
        snapshot_id=snapshot["snapshot_id"],
        snapshot_digest_sha256=snapshot_digest_hex,
        authorized_workstream_ids=[],
        idempotency_key=authorization_idempotency_key,
    )
    # Keep ProjectContextSnapshotStore authoritative while registering only
    # a compact projection for the existing DesignStandard verification FKs.
    from .design_standard import DesignStandardStore
    design = DesignStandardStore(database)
    design.register_project_context_snapshot(snapshot=snapshot, created_by=principal_id)
    design.authorize_execution(
        snapshot_id=snapshot["snapshot_id"],
        snapshot_digest=snapshot_digest_hex,
        authorization_id=authorization.authorization_id,
    )
    a11_evidence = {
        "snapshot_id": snapshot["snapshot_id"],
        "snapshot_digest": snapshot_digest_hex,
        "authorization_id": authorization.authorization_id,
        "request_id": request_id,
    }
    a11_canonical = json.dumps(a11_evidence, ensure_ascii=False, sort_keys=True,
                               separators=(",", ":"), allow_nan=False)
    a11_digest = hashlib.sha256(a11_canonical.encode("utf-8")).hexdigest()
    ledger.accept_authorization_phase(
        project_id=project_id,
        request_id=request_id,
        digest_sha256=a11_digest,
        decided_by=principal_id,
        snapshot_id=snapshot["snapshot_id"],
        snapshot_digest=snapshot_digest_hex,
        authorization_id=authorization.authorization_id,
    )
    return RouteAExecutionAuthorization(
        authorization_id=authorization.authorization_id,
        project_id=authorization.project_id,
        plan_id=authorization.plan_id,
        task_id=authorization.task_id,
        principal_id=authorization.principal_id,
        snapshot_id=authorization.snapshot_id,
        snapshot_digest_sha256=snapshot_digest_hex,
        request_digest=authorization.request_digest,
        decision=authorization.decision,
    )


# Backward-compatible import for existing integrations; the canonical gate is A8.
RouteAA11Error = RouteAA8Error
