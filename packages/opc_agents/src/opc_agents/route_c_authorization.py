"""SCC-owned C11 authorization producer for an accepted Route C baseline.

This application service bridges the governed C6/C10 lifecycle ledger to the
canonical SCC execution-governance store. It never runs in CAYU and never
creates a parallel authorization ledger.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping

from scc_core.errors import AuthorizationError, ConflictError, ValidationError
from scc_core.execution_governance import (
    DispatchIntent,
    ExecutionAuthorization,
    ExecutionGovernanceStore,
    opportunity_request_digest,
)
from scc_core.governed_dispatch import ExecutionPolicy

from .governance_gate import GovernanceError, SQLiteGovernanceStore
from .route_c import RouteCStageDossier, verify_route_c_dossier


@dataclass(frozen=True)
class RouteCAuthorizationResult:
    authorization: ExecutionAuthorization
    dispatch_intent: DispatchIntent
    created_or_reused: str


class RouteCExecutionAuthorizationService:
    """Create/recover exactly one SCC authorization and intent for C10 scope."""

    def __init__(
        self,
        *,
        lifecycle_governance: SQLiteGovernanceStore,
        execution_governance: ExecutionGovernanceStore,
        policy: ExecutionPolicy,
    ) -> None:
        if not isinstance(lifecycle_governance, SQLiteGovernanceStore):
            raise TypeError("lifecycle_governance must be SQLiteGovernanceStore")
        if not isinstance(execution_governance, ExecutionGovernanceStore):
            raise TypeError("execution_governance must be ExecutionGovernanceStore")
        if not callable(getattr(policy, "evaluate", None)):
            raise TypeError("policy must implement evaluate()")
        self.lifecycle_governance = lifecycle_governance
        self.execution_governance = execution_governance
        self.policy = policy

    def authorize_c11(
        self,
        *,
        credential: str,
        c6_dossier: RouteCStageDossier,
        c10_dossier: RouteCStageDossier,
        c6_decision_id: str,
        c10_decision_id: str,
        plan_id: str,
        task_id: str,
        execution_principal_id: str,
        action: str,
        motor_id: str,
        idea: str,
        context: Mapping[str, Any] | None,
        authorization_idempotency_key: str,
        dispatch_idempotency_key: str,
    ) -> RouteCAuthorizationResult:
        """Verify exact C6/C10 governance decisions, evaluate policy, then persist SCC auth+intent.

        C11's final dossier is built after this method returns, using the
        returned authorization and intent references. This avoids the previous
        circular requirement for C11 to reference an authorization that C11
        itself must cause SCC to create.
        """
        if not verify_route_c_dossier(c6_dossier) or c6_dossier.stage != 6:
            raise ValidationError("A valid C6 dossier is required")
        if not verify_route_c_dossier(c10_dossier) or c10_dossier.stage != 10:
            raise ValidationError("A valid C10 dossier is required")
        if (
            c6_dossier.project_id != c10_dossier.project_id
            or c6_dossier.request_id != c10_dossier.request_id
            or c6_dossier.workstreams != c10_dossier.workstreams
            or c6_dossier.workstream_decisions != c10_dossier.workstream_decisions
        ):
            raise AuthorizationError("C6 and C10 project/request/workstream scope differs")
        if (
            not c10_dossier.snapshot_id
            or len(c10_dossier.snapshot_digest_sha256) != 64
            or any(char not in "0123456789abcdef" for char in c10_dossier.snapshot_digest_sha256)
        ):
            raise ValidationError("C10 must contain an exact Snapshot ID and lowercase SHA-256 digest")
        approved_ids = tuple(sorted(
            workstream_id for workstream_id, decision in c6_dossier.workstream_decisions.items()
            if decision == "APPROVED"
        ))
        if not approved_ids:
            raise AuthorizationError("C6 has no approved workstream; C11 authorization is forbidden")

        try:
            c6_approval = self.lifecycle_governance.authorize_transition(
                credential=credential,
                decision_id=c6_decision_id,
                project_id=c6_dossier.project_id,
                request_id=c6_dossier.request_id,
                route="C",
                stage=6,
                dossier_digest_sha256=c6_dossier.digest_sha256,
            )
            c10_approval = self.lifecycle_governance.authorize_transition(
                credential=credential,
                decision_id=c10_decision_id,
                project_id=c10_dossier.project_id,
                request_id=c10_dossier.request_id,
                route="C",
                stage=10,
                dossier_digest_sha256=c10_dossier.digest_sha256,
            )
            transitions = self.lifecycle_governance.list_transitions(
                credential=credential, project_id=c10_dossier.project_id
            )
        except GovernanceError as exc:
            raise AuthorizationError(f"Route C governance verification failed: {exc}") from exc

        for stage, approval in ((6, c6_approval), (10, c10_approval)):
            if approval.actor_type not in {"HUMAN", "POLICY"} or approval.decision != "APPROVED":
                raise AuthorizationError(f"C{stage} lacks an approved governance decision")
            if not any(
                item.get("decision_id") == approval.decision_id
                and item.get("route") == "C"
                and item.get("stage") == stage
                and item.get("project_id") == c10_dossier.project_id
                and item.get("request_id") == c10_dossier.request_id
                and item.get("dossier_digest_sha256") == (
                    c6_dossier.digest_sha256 if stage == 6 else c10_dossier.digest_sha256
                )
                and item.get("approval_record_digest_sha256") == approval.record_digest_sha256
                for item in transitions
            ):
                raise AuthorizationError(f"C{stage} has no matching persisted lifecycle transition")

        if not isinstance(plan_id, str) or not plan_id.strip():
            raise ValidationError("plan_id is required")
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValidationError("task_id is required")
        if not isinstance(execution_principal_id, str) or not execution_principal_id.strip():
            raise ValidationError("trusted execution_principal_id is required")
        if not isinstance(action, str) or not action.strip():
            raise ValidationError("action is required")
        if not isinstance(motor_id, str) or not motor_id.strip():
            raise ValidationError("motor_id is required")
        if not isinstance(idea, str) or not idea.strip():
            raise ValidationError("idea is required")
        if context is not None and not isinstance(context, Mapping):
            raise ValidationError("context must be an object")
        normalized_context = dict(context or {})
        request_digest = opportunity_request_digest(
            project_id=c10_dossier.project_id,
            plan_id=plan_id,
            scc_task_id=task_id,
            request_id=c10_dossier.request_id,
            idea=idea,
            context=normalized_context,
        )
        existing_authorization = self.execution_governance.get_authorization_by_idempotency_key(
            authorization_idempotency_key
        )
        if existing_authorization is not None:
            if (
                existing_authorization.project_id != c10_dossier.project_id
                or existing_authorization.plan_id != plan_id
                or existing_authorization.task_id != task_id
                or existing_authorization.principal_id != execution_principal_id
                or existing_authorization.request_digest != request_digest
                or existing_authorization.snapshot_id != c10_dossier.snapshot_id
                or existing_authorization.snapshot_digest_sha256 != c10_dossier.snapshot_digest_sha256
                or existing_authorization.authorized_workstream_ids != approved_ids
            ):
                raise ConflictError(
                    "C11 authorization idempotency key is bound to a different Snapshot or scope"
                )
            if existing_authorization.decision != "ALLOW" or existing_authorization.revoked_at is not None:
                raise AuthorizationError("Existing C11 authorization is not active")
            try:
                existing_expiry = datetime.fromisoformat(
                    existing_authorization.expires_at.replace("Z", "+00:00")
                )
            except (AttributeError, TypeError, ValueError):
                raise AuthorizationError("Existing C11 authorization expiry is invalid") from None
            if existing_expiry.tzinfo is None or existing_expiry.astimezone(timezone.utc) <= datetime.now(timezone.utc):
                raise AuthorizationError("Existing C11 authorization has expired")
            intent, created = self.execution_governance.create_intent(
                existing_authorization.authorization_id,
                idempotency_key=dispatch_idempotency_key,
                request_digest=request_digest,
                approved_snapshot_digest=c10_dossier.snapshot_digest_sha256,
                snapshot_id=c10_dossier.snapshot_id,
                authorized_workstream_ids=approved_ids,
            )
            if intent.authorization_id != existing_authorization.authorization_id:
                raise ConflictError("C11 Dispatch Intent references another authorization")
            return RouteCAuthorizationResult(
                authorization=existing_authorization,
                dispatch_intent=intent,
                created_or_reused="CREATED" if created else "REUSED",
            )

        policy_payload = {
            "project_id": c10_dossier.project_id,
            "request_id": c10_dossier.request_id,
            "snapshot_id": c10_dossier.snapshot_id,
            "snapshot_digest_sha256": c10_dossier.snapshot_digest_sha256,
            "authorized_workstream_ids": list(approved_ids),
            "c6_dossier_digest_sha256": c6_dossier.digest_sha256,
            "c10_dossier_digest_sha256": c10_dossier.digest_sha256,
            "idea": idea,
            "context": normalized_context,
        }
        policy_decision = self.policy.evaluate(
            principal_id=execution_principal_id,
            project_id=c10_dossier.project_id,
            plan_id=plan_id,
            task_id=task_id,
            action=action,
            payload=policy_payload,
            request_digest=request_digest,
        )
        decision = getattr(policy_decision, "decision", None)
        policy_version = getattr(policy_decision, "policy_version", None)
        limits = getattr(policy_decision, "limits", None)
        expires_at = getattr(policy_decision, "expires_at", None)
        if decision not in {"ALLOW", "DENY", "REQUIRES_APPROVAL"}:
            raise AuthorizationError("SCC policy returned an invalid decision")
        if not isinstance(policy_version, str) or not policy_version.strip():
            raise AuthorizationError("SCC policy did not identify its version")
        if not isinstance(limits, dict) or not isinstance(expires_at, str) or not expires_at.strip():
            raise AuthorizationError("SCC policy did not provide valid limits and expiry")
        if decision == "ALLOW":
            allowed_actions = limits.get("allowed_actions")
            allowed_motors = limits.get("allowed_motor_ids")
            if (
                not isinstance(allowed_actions, list) or action not in allowed_actions
                or not isinstance(allowed_motors, list) or motor_id not in allowed_motors
            ):
                raise AuthorizationError(
                    "ALLOW policy must explicitly authorize the requested action and motor"
                )

        authorization = self.execution_governance.authorize(
            project_id=c10_dossier.project_id,
            plan_id=plan_id,
            task_id=task_id,
            principal_id=execution_principal_id,
            decision=decision,
            policy_version=policy_version,
            limits=limits,
            expires_at=expires_at,
            request_digest=request_digest,
            snapshot_id=c10_dossier.snapshot_id,
            snapshot_digest_sha256=c10_dossier.snapshot_digest_sha256,
            authorized_workstream_ids=approved_ids,
            idempotency_key=authorization_idempotency_key,
        )
        if authorization.decision != "ALLOW":
            raise AuthorizationError(
                f"SCC policy did not allow C11 execution: {authorization.decision}"
            )
        intent, created = self.execution_governance.create_intent(
            authorization.authorization_id,
            idempotency_key=dispatch_idempotency_key,
            request_digest=request_digest,
            approved_snapshot_digest=c10_dossier.snapshot_digest_sha256,
            snapshot_id=c10_dossier.snapshot_id,
            authorized_workstream_ids=approved_ids,
        )
        if intent.authorization_id != authorization.authorization_id:
            raise ConflictError("C11 Dispatch Intent references another authorization")
        return RouteCAuthorizationResult(
            authorization=authorization,
            dispatch_intent=intent,
            created_or_reused="CREATED" if created else "REUSED",
        )
