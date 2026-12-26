from __future__ import annotations

import pytest

from scc_core.errors import AuthorizationError, ConflictError, ValidationError
from scc_core.governance_decision_service import GovernanceDecisionService
from scc_core.identity import AuthenticatedPrincipal
from scc_core.store import SQLiteStore


def payload(**overrides):
    value = {
        "request_id": "request-service-001",
        "project_id": "project-001",
        "resource_type": "project_profile_revision",
        "resource_id": "profile-001",
        "revision": 3,
        "content_digest": "a" * 64,
        "decision": "APPROVE",
        "reason": "Reviewed exact canonical revision.",
        "expires_at": None,
        "revokes_decision_id": None,
    }
    value.update(overrides)
    return value


def principal():
    return AuthenticatedPrincipal(
        principal_id="human:reviewer-01",
        issuer="trusted-test-issuer",
        permissions=frozenset(),
    )


def canonical_resource():
    return {
        "project_id": "project-001",
        "resource_type": "project_profile_revision",
        "resource_id": "profile-001",
        "revision": 3,
        "content_digest": "a" * 64,
    }


def test_service_derives_identity_and_policy_from_trusted_callbacks(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    calls = []

    def authorize(subject, action, project_id, resource_type, resource_id):
        calls.append((subject, action, project_id, resource_type, resource_id))
        return "policy:deployment-controlled-v1"

    service = GovernanceDecisionService(
        store,
        resource_resolver=lambda project, kind, resource: canonical_resource(),
        authorization_resolver=authorize,
    )

    result = service.record(principal(), payload())

    assert result["principal_id"] == "human:reviewer-01"
    assert result["issuer"] == "trusted-test-issuer"
    assert result["policy_ref"] == "policy:deployment-controlled-v1"
    assert calls == [(principal(), "APPROVE", "project-001",
                      "project_profile_revision", "profile-001")]
    assert store.get_governance_decision(result["decision_id"]) == result


def test_service_denies_when_authorization_callback_does_not_grant(tmp_path):
    service = GovernanceDecisionService(
        SQLiteStore(tmp_path / "scc.sqlite3"),
        resource_resolver=lambda *args: canonical_resource(),
        authorization_resolver=lambda *args: None,
    )
    with pytest.raises(AuthorizationError):
        service.record(principal(), payload())


def test_service_rejects_resource_revision_or_digest_mismatch(tmp_path):
    service = GovernanceDecisionService(
        SQLiteStore(tmp_path / "scc.sqlite3"),
        resource_resolver=lambda *args: {
            **canonical_resource(), "revision": 2
        },
        authorization_resolver=lambda *args: "policy:must-not-be-called",
    )
    with pytest.raises(ValidationError, match="canonical resource revision"):
        service.record(principal(), payload())


def test_service_rejects_untrusted_principal_object(tmp_path):
    service = GovernanceDecisionService(
        SQLiteStore(tmp_path / "scc.sqlite3"),
        resource_resolver=lambda *args: canonical_resource(),
        authorization_resolver=lambda *args: "policy:test",
    )
    with pytest.raises(AuthorizationError):
        service.record({"principal_id": "caller-controlled"}, payload())


def test_service_does_not_accept_identity_or_policy_from_request(tmp_path):
    service = GovernanceDecisionService(
        SQLiteStore(tmp_path / "scc.sqlite3"),
        resource_resolver=lambda *args: canonical_resource(),
        authorization_resolver=lambda *args: "policy:server-side",
    )
    with pytest.raises(ValidationError, match="missing or unsupported fields"):
        service.record(principal(), payload(
            principal_id="spoofed:approver",
            issuer="spoofed-issuer",
            policy_ref="policy:caller-controlled",
        ))


def test_service_does_not_call_authorizer_for_unknown_resource(tmp_path):
    called = []
    service = GovernanceDecisionService(
        SQLiteStore(tmp_path / "scc.sqlite3"),
        resource_resolver=lambda *args: None,
        authorization_resolver=lambda *args: called.append(args) or "policy:test",
    )
    with pytest.raises(ValidationError, match="was not found"):
        service.record(principal(), payload())
    assert called == []


def test_service_replay_returns_original_decision_without_duplicate_audit_event(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    service = GovernanceDecisionService(
        store,
        resource_resolver=lambda *args: canonical_resource(),
        authorization_resolver=lambda *args: "policy:deployment-controlled-v1",
    )

    first = service.record(principal(), payload())
    replay = service.record(principal(), payload())

    assert replay == first
    assert replay["decision_id"] == first["decision_id"]
    assert len(store.get_events("governance_decision", first["decision_id"])) == 1


def test_service_replay_with_changed_intent_conflicts(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    service = GovernanceDecisionService(
        store,
        resource_resolver=lambda *args: canonical_resource(),
        authorization_resolver=lambda *args: "policy:deployment-controlled-v1",
    )

    service.record(principal(), payload())
    with pytest.raises(ConflictError, match="request_id reused with different content"):
        service.record(principal(), payload(reason="Changed after the first submission."))


def test_composition_factory_uses_one_canonical_store_for_resources_and_decisions(tmp_path):
    from scc_core.governance_decision_service import build_governance_decision_service
    from scc_core.identity import AuthenticatedPrincipal
    from scc_core.store import SQLiteStore

    store = SQLiteStore(tmp_path / "canonical-scc.sqlite3")
    project = store.create_project("Governed resource")
    resources, decisions = build_governance_decision_service(
        store,
        authorization_resolver=lambda principal, action, project_id, resource_type, resource_id:
            "policy:test:resource-approval",
    )
    revision = resources.create_revision(
        project_id=project.project_id,
        resource_type="project_profile_revision",
        resource_id="profile-1",
        content={"name": "Canonical project profile", "version": 1},
    )
    principal = AuthenticatedPrincipal(
        "human:reviewer", frozenset({"governance:resource:approve"}), "test-issuer"
    )
    decision = decisions.record(principal, {
        "request_id": "approve-profile-1",
        "project_id": project.project_id,
        "resource_type": "project_profile_revision",
        "resource_id": "profile-1",
        "revision": revision["revision"],
        "content_digest": revision["content_digest"],
        "decision": "APPROVE",
        "reason": "Profile reviewed",
        "expires_at": None,
        "revokes_decision_id": None,
    })
    assert resources.database == store.database
    assert store.resolve_governance_approval(
        project_id=project.project_id,
        resource_type="project_profile_revision",
        resource_id="profile-1",
        revision=revision["revision"],
        content_digest=revision["content_digest"],
    )["decision_id"] == decision["decision_id"]
