"""Authenticated application facade for Route C C11 authorization.

HTTP callers provide persisted record IDs and business inputs only. Dossiers,
reviews, reviewer identity, governance credentials and execution principal
identity are resolved by trusted server-side components.
"""
from __future__ import annotations

from typing import Any
from collections.abc import Callable, Mapping

from scc_core.identity import AuthenticatedPrincipal

from .lifecycle_service import LifecycleGovernanceService


class RouteCLifecycleApplication:
    """Narrow server-side facade; never accepts client-supplied dossier objects."""

    REQUIRED_PERMISSION = "route-c:authorize-execution"
    _FIELDS = frozenset({
        "c6_dossier_id", "c10_dossier_id", "c6_review_id", "c10_review_id",
        "c6_decision_id", "c10_decision_id", "plan_id", "task_id",
        "action", "motor_id", "idea", "context",
        "authorization_idempotency_key", "dispatch_idempotency_key",
    })

    def __init__(
        self,
        lifecycle: LifecycleGovernanceService,
        credential_resolver: Callable[[AuthenticatedPrincipal], str],
    ) -> None:
        if not isinstance(lifecycle, LifecycleGovernanceService):
            raise TypeError("lifecycle must be LifecycleGovernanceService")
        if not callable(credential_resolver):
            raise TypeError("credential_resolver must be callable")
        self.lifecycle = lifecycle
        self.credential_resolver = credential_resolver

    def authorize_stage_11(
        self, *, principal: AuthenticatedPrincipal, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if not isinstance(principal, AuthenticatedPrincipal):
            raise PermissionError("verified principal is required")
        if self.REQUIRED_PERMISSION not in principal.permissions:
            raise PermissionError("principal lacks Route C authorization permission")
        if not isinstance(payload, Mapping) or set(payload) != self._FIELDS:
            raise ValueError("Route C C11 request has missing or unsupported fields")
        credential = self.credential_resolver(principal)
        if not isinstance(credential, str) or not credential.strip():
            raise PermissionError("trusted lifecycle credential is unavailable")

        result = self.lifecycle.authorize_route_c_stage_11_from_store(
            c6_dossier_id=payload["c6_dossier_id"],
            c10_dossier_id=payload["c10_dossier_id"],
            c6_review_id=payload["c6_review_id"],
            c10_review_id=payload["c10_review_id"],
            credential=credential,
            c6_decision_id=payload["c6_decision_id"],
            c10_decision_id=payload["c10_decision_id"],
            plan_id=payload["plan_id"],
            task_id=payload["task_id"],
            execution_principal_id=principal.principal_id,
            action=payload["action"],
            motor_id=payload["motor_id"],
            idea=payload["idea"],
            context=payload["context"],
            authorization_idempotency_key=payload["authorization_idempotency_key"],
            dispatch_idempotency_key=payload["dispatch_idempotency_key"],
        )
        return {
            "authorization_id": result.authorization.authorization_id,
            "dispatch_intent_id": result.dispatch_intent.intent_id,
            "snapshot_id": result.authorization.snapshot_id,
            "snapshot_digest_sha256": result.authorization.snapshot_digest_sha256,
            "authorized_workstream_ids": list(result.authorization.authorized_workstream_ids),
            "created_or_reused": result.created_or_reused,
        }
