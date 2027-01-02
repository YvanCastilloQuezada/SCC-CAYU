"""Authorized application service for SCC resource-scoped decisions.

The host must inject trusted resource and authorization resolvers. This module
contains no role mapping, default grants, HTTP endpoint, or execution path.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable

from .errors import AuthorizationError, ValidationError
from .governance_resources import GovernanceResourceStore
from .identity import AuthenticatedPrincipal
from .models import new_id
from .store import SQLiteStore


def build_governance_decision_service(
    store: SQLiteStore,
    *,
    authorization_resolver: Callable[
        [AuthenticatedPrincipal, str, str, str, str], str | None
    ],
) -> tuple[GovernanceResourceStore, "GovernanceDecisionService"]:
    """Compose resource revisions and decisions over the same canonical SQLiteStore.

    The authorization resolver remains mandatory and server-owned. This factory
    creates no role defaults, human identity provider, HTTP endpoint or runtime
    permission. Callers must inject a trusted policy decision.
    """
    if not isinstance(store, SQLiteStore):
        raise TypeError("store must be the canonical SQLiteStore")
    resources = GovernanceResourceStore(store)
    service = GovernanceDecisionService(
        store,
        resource_resolver=resources.resolve_current,
        authorization_resolver=authorization_resolver,
    )
    return resources, service


_RESOURCE_TYPES = frozenset({
    "project_profile_revision",
    "preparation_bundle_revision",
    "prompt_validation_policy_revision",
})
_DECISIONS = frozenset({"APPROVE", "REJECT", "REVOKE"})
_INPUT_FIELDS = frozenset({
    "request_id", "project_id", "resource_type", "resource_id", "revision",
    "content_digest", "decision", "reason", "expires_at", "revokes_decision_id",
})


class GovernanceDecisionService:
    """Enforce trusted principal, canonical resource binding and injected policy."""

    def __init__(
        self,
        store: SQLiteStore,
        *,
        resource_resolver: Callable[[str, str, str], dict[str, Any] | None],
        authorization_resolver: Callable[
            [AuthenticatedPrincipal, str, str, str, str], str | None
        ],
    ) -> None:
        if not isinstance(store, SQLiteStore):
            raise TypeError("store must be the canonical SQLiteStore")
        if not callable(resource_resolver):
            raise TypeError("resource_resolver must be callable")
        if not callable(authorization_resolver):
            raise TypeError("authorization_resolver must be callable")
        self._store = store
        self._resource_resolver = resource_resolver
        self._authorization_resolver = authorization_resolver

    def record(
        self, principal: AuthenticatedPrincipal, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Authorize and persist one decision against an existing canonical revision.

        The principal must originate from the host's trusted principal_resolver.
        The authorization callback returns a server-controlled policy reference
        only when the principal is authorized for this exact action and scope.
        """
        if not isinstance(principal, AuthenticatedPrincipal):
            raise AuthorizationError("a trusted AuthenticatedPrincipal is required")
        if not isinstance(payload, dict) or set(payload) != _INPUT_FIELDS:
            raise ValidationError("decision request has missing or unsupported fields")

        request_id = payload["request_id"]
        project_id = payload["project_id"]
        resource_type = payload["resource_type"]
        resource_id = payload["resource_id"]
        revision = payload["revision"]
        content_digest = payload["content_digest"]
        decision = payload["decision"]

        for field, value in (
            ("request_id", request_id), ("project_id", project_id),
            ("resource_id", resource_id), ("reason", payload["reason"]),
        ):
            if not isinstance(value, str) or not value.strip() or len(value) > 2048:
                raise ValidationError(f"{field} must be a non-empty bounded string")
        if not isinstance(resource_type, str) or resource_type not in _RESOURCE_TYPES:
            raise ValidationError("unsupported governance resource type")
        if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
            raise ValidationError("revision must be a positive integer")
        if not isinstance(content_digest, str) or len(content_digest) != 64 or any(
            char not in "0123456789abcdef" for char in content_digest
        ):
            raise ValidationError("content_digest must be a lowercase SHA-256 digest")
        if not isinstance(decision, str) or decision not in _DECISIONS:
            raise ValidationError("unsupported governance decision")
        if decision == "REVOKE":
            target = payload["revokes_decision_id"]
            if not isinstance(target, str) or not target.strip():
                raise ValidationError("REVOKE requires revokes_decision_id")
        elif payload["revokes_decision_id"] is not None:
            raise ValidationError("only REVOKE may reference revokes_decision_id")

        canonical = self._resource_resolver(project_id, resource_type, resource_id)
        if not isinstance(canonical, dict):
            raise ValidationError("canonical governance resource revision was not found")
        expected = {
            "project_id": project_id,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "revision": revision,
            "content_digest": content_digest,
        }
        if any(canonical.get(key) != value for key, value in expected.items()):
            raise ValidationError("decision does not match the canonical resource revision")

        policy_ref = self._authorization_resolver(
            principal, decision, project_id, resource_type, resource_id
        )
        if not isinstance(policy_ref, str) or not policy_ref.strip() or len(policy_ref) > 512:
            raise AuthorizationError("principal is not authorized for this decision and resource scope")

        record = {
            "decision_id": new_id("gdec"),
            "request_id": request_id,
            "principal_id": principal.principal_id,
            "issuer": principal.issuer,
            **expected,
            "decision": decision,
            "policy_ref": policy_ref,
            "reason": payload["reason"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": payload["expires_at"],
            "revokes_decision_id": payload["revokes_decision_id"],
        }
        return self._store.record_governance_decision(record)
