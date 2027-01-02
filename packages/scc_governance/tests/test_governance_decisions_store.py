from __future__ import annotations

import sqlite3

import pytest

from scc_core.errors import ConflictError, ValidationError
from scc_core.store import SQLiteStore


def decision(**overrides):
    payload = {
        "decision_id": "decision-001",
        "request_id": "request-001",
        "principal_id": "human:reviewer-001",
        "issuer": "test-trusted-issuer",
        "project_id": "project-001",
        "resource_type": "project_profile_revision",
        "resource_id": "profile-001",
        "revision": 1,
        "content_digest": "a" * 64,
        "decision": "APPROVE",
        "policy_ref": "policy:approval-contract-v1",
        "reason": "Reviewed exact profile revision.",
        "created_at": "2026-12-23T12:00:00+00:00",
        "expires_at": None,
        "revokes_decision_id": None,
    }
    payload.update(overrides)
    return payload


def test_decision_persists_with_audit_event_and_exact_readback(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")

    first = store.record_governance_decision(decision())
    replay = store.record_governance_decision(decision())
    readback = store.get_governance_decision("decision-001")

    assert first == readback
    assert replay == readback
    assert first["decision_digest"]
    with sqlite3.connect(store.database) as db:
        rows = db.execute(
            "SELECT event_type, payload_json FROM audit_events "
            "WHERE aggregate_type='governance_decision' AND aggregate_id='decision-001'"
        ).fetchall()
    assert len(rows) == 1
    assert rows[0][0] == "governance.decision.recorded"


def test_request_id_cannot_be_rebound_to_different_decision(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    store.record_governance_decision(decision())

    changed = decision(reason="Different decision content.")
    with pytest.raises(ConflictError, match="request_id reused"):
        store.record_governance_decision(changed)


def test_approval_resolution_requires_exact_resource_revision_and_digest(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    store.record_governance_decision(decision())

    resolved = store.resolve_governance_approval(
        project_id="project-001",
        resource_type="project_profile_revision",
        resource_id="profile-001",
        revision=1,
        content_digest="a" * 64,
    )
    assert resolved is not None
    assert resolved["decision"] == "APPROVE"

    assert store.resolve_governance_approval(
        project_id="project-002",
        resource_type="project_profile_revision",
        resource_id="profile-001",
        revision=1,
        content_digest="a" * 64,
    ) is None
    assert store.resolve_governance_approval(
        project_id="project-001",
        resource_type="project_profile_revision",
        resource_id="profile-001",
        revision=2,
        content_digest="a" * 64,
    ) is None
    assert store.resolve_governance_approval(
        project_id="project-001",
        resource_type="project_profile_revision",
        resource_id="profile-001",
        revision=1,
        content_digest="b" * 64,
    ) is None


def test_reject_is_not_resolved_as_approval(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    store.record_governance_decision(
        decision(decision="REJECT", decision_id="decision-reject")
    )
    assert store.resolve_governance_approval(
        project_id="project-001",
        resource_type="project_profile_revision",
        resource_id="profile-001",
        revision=1,
        content_digest="a" * 64,
    ) is None


def test_revocation_appends_event_and_invalidates_exact_approval(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    store.record_governance_decision(decision())
    store.record_governance_decision(
        decision(
            decision_id="decision-revoke",
            request_id="request-revoke",
            decision="REVOKE",
            reason="Approval withdrawn after review.",
            revokes_decision_id="decision-001",
        )
    )

    assert store.resolve_governance_approval(
        project_id="project-001",
        resource_type="project_profile_revision",
        resource_id="profile-001",
        revision=1,
        content_digest="a" * 64,
    ) is None


def test_revocation_cannot_target_another_resource_scope(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    store.record_governance_decision(decision())
    with pytest.raises(ValidationError, match="scope does not match"):
        store.record_governance_decision(
            decision(
                decision_id="decision-revoke",
                request_id="request-revoke",
                decision="REVOKE",
                revokes_decision_id="decision-001",
                resource_id="different-profile",
            )
        )


def test_decisions_are_append_only_at_database_boundary(tmp_path):
    database = tmp_path / "scc.sqlite3"
    store = SQLiteStore(database)
    store.record_governance_decision(decision())

    with sqlite3.connect(database) as db:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute(
                "UPDATE governance_resource_decisions SET reason='rewritten' "
                "WHERE decision_id='decision-001'"
            )
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute(
                "DELETE FROM governance_resource_decisions WHERE decision_id='decision-001'"
            )


@pytest.mark.parametrize(
    "override",
    [
        {"resource_type": "execution_authorization"},
        {"revision": 0},
        {"content_digest": "not-a-digest"},
        {"decision": "EXECUTE"},
        {"revokes_decision_id": "decision-else"},
    ],
)
def test_invalid_decision_contract_is_rejected(tmp_path, override):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    with pytest.raises(ValidationError):
        store.record_governance_decision(decision(**override))



def test_approval_resolution_rejects_tampered_persisted_decision(tmp_path):
    database = tmp_path / "scc.sqlite3"
    store = SQLiteStore(database)
    store.record_governance_decision(decision())

    with sqlite3.connect(database) as db:
        db.execute("DROP TRIGGER governance_resource_decisions_no_update")
        db.execute(
            "UPDATE governance_resource_decisions SET reason='tampered' "
            "WHERE decision_id='decision-001'"
        )

    with pytest.raises(ValidationError, match="digest is invalid"):
        store.resolve_governance_approval(
            project_id="project-001",
            resource_type="project_profile_revision",
            resource_id="profile-001",
            revision=1,
            content_digest="a" * 64,
        )


@pytest.mark.parametrize(
    "override",
    [
        {"created_at": "not-a-date"},
        {"created_at": "2026-12-23T12:00:00"},
        {"expires_at": "not-a-date"},
        {"expires_at": "2026-12-24T12:00:00"},
        {"resource_type": []},
        {"decision": []},
    ],
)
def test_invalid_timestamp_and_unhashable_enum_values_are_rejected(tmp_path, override):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    with pytest.raises(ValidationError):
        store.record_governance_decision(decision(**override))


def test_approval_resolution_rejects_malformed_lookup_digest(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    with pytest.raises(ValidationError, match="content_digest"):
        store.resolve_governance_approval(
            project_id="project-001",
            resource_type="project_profile_revision",
            resource_id="profile-001",
            revision=1,
            content_digest="invalid",
        )


def test_idempotent_request_ignores_regenerated_decision_id_and_created_at(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    first = store.record_governance_decision(decision())
    replay = store.record_governance_decision(
        decision(decision_id="decision-regenerated",
                 created_at="2026-12-23T13:00:00+00:00")
    )

    assert replay == first
    assert replay["decision_id"] == "decision-001"
    assert len(store.get_events("governance_decision", "decision-001")) == 1

def test_approval_cannot_be_revoked_twice_with_distinct_requests(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    store.record_governance_decision(decision())
    store.record_governance_decision(
        decision(
            decision_id="decision-revoke-001",
            request_id="request-revoke-001",
            decision="REVOKE",
            reason="Approval withdrawn.",
            revokes_decision_id="decision-001",
        )
    )

    with pytest.raises(ConflictError, match="already been revoked"):
        store.record_governance_decision(
            decision(
                decision_id="decision-revoke-002",
                request_id="request-revoke-002",
                decision="REVOKE",
                reason="Second revocation attempt.",
                revokes_decision_id="decision-001",
            )
        )

    events = store.get_events("governance_decision", "decision-revoke-001")
    assert len(events) == 1
    with sqlite3.connect(store.database) as db:
        assert db.execute(
            "SELECT COUNT(*) FROM governance_resource_decisions "
            "WHERE decision_id='decision-revoke-002'"
        ).fetchone()[0] == 0


def test_prompt_validation_policy_decision_persists_and_resolves_exactly(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    value = decision(
        decision_id="decision-prompt-policy",
        request_id="request-prompt-policy",
        resource_type="prompt_validation_policy_revision",
        resource_id="prompt-policy-001",
        content_digest="c" * 64,
    )
    stored = store.record_governance_decision(value)
    assert stored["resource_type"] == "prompt_validation_policy_revision"
    resolved = store.resolve_governance_approval(
        project_id="project-001",
        resource_type="prompt_validation_policy_revision",
        resource_id="prompt-policy-001",
        revision=1,
        content_digest="c" * 64,
    )
    assert resolved is not None
    assert resolved["decision_id"] == "decision-prompt-policy"
