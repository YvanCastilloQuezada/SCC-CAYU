import sqlite3

import pytest

from opc_agents.governance_gate import (
    GovernanceError, Principal, SQLiteGovernanceStore,
)


@pytest.fixture
def principals():
    return {
        "human-approve": Principal(
            "human:owner", "HUMAN",
            frozenset({"scc.governance.approve", "scc.governance.transition", "scc.governance.audit"}),
            frozenset({"PRJ-001"}),
        ),
        "human-other-project": Principal(
            "human:reviewer", "HUMAN",
            frozenset({"scc.governance.approve", "scc.governance.transition"}),
            frozenset({"PRJ-OTHER"}),
        ),
        "agent": Principal(
            "agent:planner", "AGENT",
            frozenset({"scc.governance.approve", "scc.governance.transition"}),
            frozenset({"PRJ-001"}),
        ),
    }


@pytest.fixture
def store(tmp_path, principals):
    return SQLiteGovernanceStore(
        tmp_path / "scc-governance.sqlite3", lambda credential: principals.get(credential)
    )


def record(store, **overrides):
    values = dict(
        credential="human-approve", decision_id="DEC-001",
        idempotency_key="idem-001", project_id="PRJ-001",
        request_id="REQ-001", route="A", stage=1,
        dossier_digest_sha256="a" * 64, decision="APPROVED",
        rationale="Stage dossier reviewed against the submitted evidence register.",
    )
    values.update(overrides)
    return store.record_decision(**values)


def test_human_approval_is_persisted_and_authorizes_exact_scope(store):
    decision = record(store)
    authorized = store.authorize_transition(
        credential="human-approve", decision_id=decision.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
        dossier_digest_sha256="a" * 64,
    )
    assert authorized.record_digest_sha256 == decision.record_digest_sha256
    assert store.list_decisions(credential="human-approve", project_id="PRJ-001") == (decision,)


def test_agent_principal_cannot_record_human_approval(store):
    with pytest.raises(GovernanceError, match="human principal"):
        record(store, credential="agent")


def test_unknown_identity_fails_closed(store):
    with pytest.raises(GovernanceError, match="human principal"):
        record(store, credential="unknown")


def test_project_scope_is_enforced_for_decision_and_transition(store):
    with pytest.raises(GovernanceError, match="no grant"):
        record(store, credential="human-other-project", project_id="PRJ-001")
    decision = record(store)
    with pytest.raises(GovernanceError, match="no grant"):
        store.authorize_transition(
            credential="human-other-project", decision_id=decision.decision_id,
            project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
            dossier_digest_sha256="a" * 64,
        )


def test_transition_requires_exact_dossier_digest_and_scope(store):
    decision = record(store)
    with pytest.raises(GovernanceError, match="scope or dossier digest mismatch"):
        store.authorize_transition(
            credential="human-approve", decision_id=decision.decision_id,
            project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
            dossier_digest_sha256="b" * 64,
        )


def test_rejected_decision_never_authorizes_transition(store):
    decision = record(store, decision="REJECTED")
    with pytest.raises(GovernanceError, match="only an APPROVED"):
        store.authorize_transition(
            credential="human-approve", decision_id=decision.decision_id,
            project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
            dossier_digest_sha256="a" * 64,
        )


def test_idempotent_retry_returns_original_record(store):
    first = record(store)
    retry = record(store)
    assert retry == first
    with pytest.raises(GovernanceError, match="already used"):
        record(store, decision="REJECTED")


def test_ledger_rejects_update_and_delete(tmp_path, principals):
    database = tmp_path / "ledger.sqlite3"
    store = SQLiteGovernanceStore(database, lambda credential: principals.get(credential))
    record(store)
    with sqlite3.connect(database) as db:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("UPDATE governance_decisions SET decision='REJECTED'")
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("DELETE FROM governance_decisions")


@pytest.mark.parametrize("route,stage", [("A", 13), ("B", 8), ("C", 13), ("D", 1)])
def test_route_stage_bounds_are_enforced(store, route, stage):
    with pytest.raises(GovernanceError, match="stage|route"):
        record(store, route=route, stage=stage)



def test_decision_survives_store_reconstruction(tmp_path, principals):
    database = tmp_path / "persistent-ledger.sqlite3"
    first_store = SQLiteGovernanceStore(database, lambda credential: principals.get(credential))
    original = record(first_store)
    second_store = SQLiteGovernanceStore(database, lambda credential: principals.get(credential))
    loaded = second_store.authorize_transition(
        credential="human-approve", decision_id=original.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
        dossier_digest_sha256="a" * 64,
    )
    assert loaded == original


def test_transition_rejects_tampered_persisted_record_digest(tmp_path, principals):
    database = tmp_path / "tampered-ledger.sqlite3"
    store = SQLiteGovernanceStore(database, lambda credential: principals.get(credential))
    decision = record(store)
    with sqlite3.connect(database) as db:
        db.execute("DROP TRIGGER governance_decisions_no_update")
        db.execute(
            "UPDATE governance_decisions SET rationale=? WHERE decision_id=?",
            ("altered after approval", decision.decision_id),
        )
    with pytest.raises(GovernanceError, match="record digest is invalid"):
        store.authorize_transition(
            credential="human-approve", decision_id=decision.decision_id,
            project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
            dossier_digest_sha256="a" * 64,
        )



def test_transition_is_persisted_only_after_matching_approval(store):
    decision = record(store)
    transition = store.commit_transition(
        credential="human-approve", transition_id="TR-001",
        idempotency_key="transition-idem-001", decision_id=decision.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
        dossier_digest_sha256="a" * 64,
    )
    assert transition["decision_id"] == decision.decision_id
    assert store.list_transitions(credential="human-approve", project_id="PRJ-001") == (transition,)


def test_route_c_stage_12_cannot_skip_predecessor(store):
    decision = record(
        store, decision_id="DEC-C12", idempotency_key="idem-C12",
        route="C", stage=12,
    )
    with pytest.raises(GovernanceError, match="requires all earlier accepted transitions"):
        store.commit_transition(
            credential="human-approve", transition_id="TR-C12",
            idempotency_key="transition-C12", decision_id=decision.decision_id,
            project_id="PRJ-001", request_id="REQ-001", route="C", stage=12,
            dossier_digest_sha256="a" * 64,
        )
    assert store.list_transitions(
        credential="human-approve", project_id="PRJ-001"
    ) == ()


def test_lifecycle_route_cannot_change_without_governed_replanification(store):
    first_decision = record(store, decision_id="DEC-A1", idempotency_key="idem-A1", route="A", stage=1)
    store.commit_transition(
        credential="human-approve", transition_id="TR-A1",
        idempotency_key="transition-A1", decision_id=first_decision.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
        dossier_digest_sha256="a" * 64,
    )
    route_c_decision = record(
        store, decision_id="DEC-C1", idempotency_key="idem-C1",
        route="C", stage=1, dossier_digest_sha256="b" * 64,
    )
    with pytest.raises(GovernanceError, match="route changes require governed replanification"):
        store.commit_transition(
            credential="human-approve", transition_id="TR-C1",
            idempotency_key="transition-C1", decision_id=route_c_decision.decision_id,
            project_id="PRJ-001", request_id="REQ-001", route="C", stage=1,
            dossier_digest_sha256="b" * 64,
        )


def test_route_c_requires_contiguous_accepted_transitions(store):
    first_decision = record(
        store, decision_id="DEC-C1", idempotency_key="idem-C1",
        route="C", stage=1,
    )
    first = store.commit_transition(
        credential="human-approve", transition_id="TR-C1",
        idempotency_key="transition-C1", decision_id=first_decision.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="C", stage=1,
        dossier_digest_sha256="a" * 64,
    )
    second_decision = record(
        store, decision_id="DEC-C2", idempotency_key="idem-C2",
        route="C", stage=2, dossier_digest_sha256="b" * 64,
    )
    second = store.commit_transition(
        credential="human-approve", transition_id="TR-C2",
        idempotency_key="transition-C2", decision_id=second_decision.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="C", stage=2,
        dossier_digest_sha256="b" * 64,
    )
    assert [item["stage"] for item in store.list_transitions(
        credential="human-approve", project_id="PRJ-001"
    )] == [1, 2]
    assert first["stage"] == 1
    assert second["stage"] == 2


def test_route_c_cannot_commit_same_stage_twice_with_new_key(store):
    first_decision = record(
        store, decision_id="DEC-C1", idempotency_key="idem-C1",
        route="C", stage=1,
    )
    store.commit_transition(
        credential="human-approve", transition_id="TR-C1",
        idempotency_key="transition-C1", decision_id=first_decision.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="C", stage=1,
        dossier_digest_sha256="a" * 64,
    )
    second_decision = record(
        store, decision_id="DEC-C1-ALT", idempotency_key="idem-C1-ALT",
        route="C", stage=1, dossier_digest_sha256="b" * 64,
    )
    with pytest.raises(GovernanceError, match="stage 1 cannot be committed"):
        store.commit_transition(
            credential="human-approve", transition_id="TR-C1-ALT",
            idempotency_key="transition-C1-ALT", decision_id=second_decision.decision_id,
            project_id="PRJ-001", request_id="REQ-001", route="C", stage=1,
            dossier_digest_sha256="b" * 64,
        )


def test_transition_is_idempotent(store):
    decision = record(store)
    args = dict(
        credential="human-approve", transition_id="TR-IDEM",
        idempotency_key="transition-idem", decision_id=decision.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
        dossier_digest_sha256="a" * 64,
    )
    assert store.commit_transition(**args) == store.commit_transition(**args)


def test_transition_cannot_be_persisted_from_rejected_decision(store):
    decision = record(store, decision="REJECTED")
    with pytest.raises(GovernanceError, match="only an APPROVED"):
        store.commit_transition(
            credential="human-approve", transition_id="TR-REJECTED",
            idempotency_key="transition-rejected", decision_id=decision.decision_id,
            project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
            dossier_digest_sha256="a" * 64,
        )


def test_transition_ledger_is_append_only(store):
    decision = record(store)
    store.commit_transition(
        credential="human-approve", transition_id="TR-IMMUTABLE",
        idempotency_key="transition-immutable", decision_id=decision.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
        dossier_digest_sha256="a" * 64,
    )
    with store._connection() as db:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("UPDATE lifecycle_transitions SET stage=2")
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("DELETE FROM lifecycle_transitions")



def test_route_matching_is_case_normalized(store):
    decision = record(store, route="a")
    authorized = store.authorize_transition(
        credential="human-approve", decision_id=decision.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="a", stage=1,
        dossier_digest_sha256="a" * 64,
    )
    assert authorized.route == "A"


def test_decision_audit_detects_tampered_record(tmp_path, principals):
    database = tmp_path / "tampered-audit.sqlite3"
    store = SQLiteGovernanceStore(database, lambda credential: principals.get(credential))
    decision = record(store)
    with sqlite3.connect(database) as db:
        db.execute("DROP TRIGGER governance_decisions_no_update")
        db.execute(
            "UPDATE governance_decisions SET rationale=? WHERE decision_id=?",
            ("tampered", decision.decision_id),
        )
    with pytest.raises(GovernanceError, match="record digest is invalid"):
        store.list_decisions(credential="human-approve", project_id="PRJ-001")


def test_transition_idempotent_retry_detects_tampered_existing_record(tmp_path, principals):
    database = tmp_path / "tampered-transition-retry.sqlite3"
    store = SQLiteGovernanceStore(database, lambda credential: principals.get(credential))
    decision = record(store)
    args = dict(
        credential="human-approve", transition_id="TR-TAMPER",
        idempotency_key="transition-tamper", decision_id=decision.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
        dossier_digest_sha256="a" * 64,
    )
    store.commit_transition(**args)
    with sqlite3.connect(database) as db:
        db.execute("DROP TRIGGER lifecycle_transitions_no_update")
        db.execute(
            "UPDATE lifecycle_transitions SET actor_id=? WHERE transition_id=?",
            ("tampered-actor", "TR-TAMPER"),
        )
    with pytest.raises(GovernanceError, match="transition digest is invalid"):
        store.commit_transition(**args)

def test_legacy_ab_ledger_migrates_without_losing_records(tmp_path, principals):
    from opc_agents.governance_gate import _digest

    database = tmp_path / "legacy-ab.sqlite3"
    decision_body = {
        "decision_id": "DEC-LEGACY", "idempotency_key": "idem-legacy",
        "project_id": "PRJ-001", "request_id": "REQ-001", "route": "A",
        "stage": 1, "dossier_digest_sha256": "a" * 64,
        "decision": "APPROVED", "rationale": "Legacy approved record",
        "actor_id": "human:owner", "actor_type": "HUMAN",
        "created_at": "2026-12-24T10:00:00+00:00",
    }
    decision_digest = _digest(decision_body)
    transition_body = {
        "transition_id": "TR-LEGACY", "idempotency_key": "tr-idem-legacy",
        "decision_id": "DEC-LEGACY", "project_id": "PRJ-001",
        "request_id": "REQ-001", "route": "A", "stage": 1,
        "dossier_digest_sha256": "a" * 64,
        "approval_record_digest_sha256": decision_digest,
        "actor_id": "human:owner", "created_at": "2026-12-24T10:01:00+00:00",
    }
    transition_digest = _digest(transition_body)
    with sqlite3.connect(database) as db:
        db.executescript("""
            CREATE TABLE governance_decisions (
                decision_id TEXT PRIMARY KEY, idempotency_key TEXT NOT NULL UNIQUE,
                project_id TEXT NOT NULL, request_id TEXT NOT NULL,
                route TEXT NOT NULL CHECK(route IN ('A','B')),
                stage INTEGER NOT NULL CHECK(stage BETWEEN 1 AND 10),
                dossier_digest_sha256 TEXT NOT NULL CHECK(length(dossier_digest_sha256)=64),
                decision TEXT NOT NULL CHECK(decision IN ('APPROVED','REJECTED','RETURNED')),
                rationale TEXT NOT NULL, actor_id TEXT NOT NULL,
                actor_type TEXT NOT NULL CHECK(actor_type='HUMAN'),
                created_at TEXT NOT NULL,
                record_digest_sha256 TEXT NOT NULL CHECK(length(record_digest_sha256)=64)
            );
            CREATE TABLE lifecycle_transitions (
                transition_id TEXT PRIMARY KEY, idempotency_key TEXT NOT NULL UNIQUE,
                decision_id TEXT NOT NULL REFERENCES governance_decisions(decision_id),
                project_id TEXT NOT NULL, request_id TEXT NOT NULL,
                route TEXT NOT NULL CHECK(route IN ('A','B')),
                stage INTEGER NOT NULL,
                dossier_digest_sha256 TEXT NOT NULL CHECK(length(dossier_digest_sha256)=64),
                approval_record_digest_sha256 TEXT NOT NULL CHECK(length(approval_record_digest_sha256)=64),
                actor_id TEXT NOT NULL, created_at TEXT NOT NULL,
                transition_digest_sha256 TEXT NOT NULL CHECK(length(transition_digest_sha256)=64)
            );
        """)
        db.execute(
            "INSERT INTO governance_decisions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (*decision_body.values(), decision_digest),
        )
        db.execute(
            "INSERT INTO lifecycle_transitions VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (*transition_body.values(), transition_digest),
        )

    store = SQLiteGovernanceStore(database, lambda credential: principals.get(credential))
    assert store.list_decisions(credential="human-approve", project_id="PRJ-001")[0].decision_id == "DEC-LEGACY"
    assert store.list_transitions(credential="human-approve", project_id="PRJ-001")[0]["transition_id"] == "TR-LEGACY"
    with store._connection() as db:
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' AND name='governance_decisions_no_update'").fetchone()[0] == 1
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("DELETE FROM governance_decisions WHERE decision_id='DEC-LEGACY'")



def test_lifecycle_sequence_survives_store_reopen(tmp_path, principals):
    database = tmp_path / "lifecycle-reopen.sqlite3"
    first_store = SQLiteGovernanceStore(database, lambda credential: principals.get(credential))
    first_decision = record(
        first_store, decision_id="DEC-REOPEN-1", idempotency_key="idem-reopen-1",
        route="C", stage=1,
    )
    first_store.commit_transition(
        credential="human-approve", transition_id="TR-REOPEN-1",
        idempotency_key="transition-reopen-1", decision_id=first_decision.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="C", stage=1,
        dossier_digest_sha256="a" * 64,
    )

    reopened = SQLiteGovernanceStore(database, lambda credential: principals.get(credential))
    second_decision = record(
        reopened, decision_id="DEC-REOPEN-2", idempotency_key="idem-reopen-2",
        route="C", stage=2, dossier_digest_sha256="b" * 64,
    )
    second = reopened.commit_transition(
        credential="human-approve", transition_id="TR-REOPEN-2",
        idempotency_key="transition-reopen-2", decision_id=second_decision.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="C", stage=2,
        dossier_digest_sha256="b" * 64,
    )
    assert second["stage"] == 2
    assert [item["stage"] for item in reopened.list_transitions(
        credential="human-approve", project_id="PRJ-001"
    )] == [1, 2]


def test_concurrent_first_transition_allows_only_one_commit(tmp_path, principals):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    database = tmp_path / "lifecycle-concurrent.sqlite3"
    store = SQLiteGovernanceStore(database, lambda credential: principals.get(credential))
    decisions = [
        record(
            store, decision_id=f"DEC-CONCURRENT-{index}",
            idempotency_key=f"idem-concurrent-{index}", route="C", stage=1,
            dossier_digest_sha256=f"{index + 1:x}" * 64,
        )
        for index in range(2)
    ]
    barrier = Barrier(2)

    def commit(index):
        barrier.wait()
        try:
            store.commit_transition(
                credential="human-approve",
                transition_id=f"TR-CONCURRENT-{index}",
                idempotency_key=f"transition-concurrent-{index}",
                decision_id=decisions[index].decision_id,
                project_id="PRJ-001", request_id="REQ-001", route="C", stage=1,
                dossier_digest_sha256=f"{index + 1:x}" * 64,
            )
            return "COMMITTED"
        except GovernanceError as exc:
            return str(exc)

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(commit, range(2)))

    assert outcomes.count("COMMITTED") == 1
    assert sum("stage 1 cannot be committed" in outcome for outcome in outcomes) == 1
    assert len(store.list_transitions(
        credential="human-approve", project_id="PRJ-001"
    )) == 1

def test_route_a_governance_ledger_accepts_canonical_stages_11_and_12(store):
    # The governance ledger supports all twelve canonical Route A phase IDs.
    # Dossier/review validation remains the responsibility of the lifecycle layer.
    for stage in range(1, 13):
        digest = f"{stage:064x}"
        decision = record(
            store,
            decision_id=f"DEC-A-{stage}",
            idempotency_key=f"decision-a-{stage}",
            route="A",
            stage=stage,
            dossier_digest_sha256=digest,
        )
        transition = store.commit_transition(
            credential="human-approve",
            transition_id=f"TR-A-{stage}",
            idempotency_key=f"transition-a-{stage}",
            decision_id=decision.decision_id,
            project_id="PRJ-001",
            request_id="REQ-001",
            route="A",
            stage=stage,
            dossier_digest_sha256=digest,
        )
        assert transition["stage"] == stage

    assert [item["stage"] for item in store.list_transitions(
        credential="human-approve", project_id="PRJ-001"
    )] == list(range(1, 13))


def test_route_a_governance_rejects_stage_thirteen(store):
    with pytest.raises(GovernanceError, match="outside the selected lifecycle route"):
        record(store, route="A", stage=13)



def test_phase_identity_is_persisted_and_bound_to_decision_and_transition(store):
    from opc_agents.phase_identity import canonical_route_a

    identity = canonical_route_a(1)
    decision = record(
        store, decision_id="DEC-CANON-A1", idempotency_key="idem-CANON-A1",
        phase_id=identity.phase_id, sequence_id=identity.sequence_id,
    )
    assert decision.phase_id == identity.phase_id
    assert decision.sequence_id == identity.sequence_id
    assert decision.digest_version == 2
    transition = store.commit_transition(
        credential="human-approve", transition_id="TR-CANON-A1",
        idempotency_key="transition-CANON-A1", decision_id=decision.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
        dossier_digest_sha256="a" * 64,
        phase_id=identity.phase_id, sequence_id=identity.sequence_id,
    )
    assert transition["phase_id"] == identity.phase_id
    assert transition["sequence_id"] == identity.sequence_id
    assert transition["digest_version"] == 2
    assert store.list_transitions(
        credential="human-approve", project_id="PRJ-001"
    )[0]["phase_id"] == identity.phase_id


def test_historical_predecessor_does_not_satisfy_canonical_sequence(store):
    from opc_agents.phase_identity import canonical_route_a

    historical = record(store, decision_id="DEC-HIST-A1", idempotency_key="idem-HIST-A1")
    store.commit_transition(
        credential="human-approve", transition_id="TR-HIST-A1",
        idempotency_key="transition-HIST-A1", decision_id=historical.decision_id,
        project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
        dossier_digest_sha256="a" * 64,
    )
    canonical_a2 = canonical_route_a(2)
    decision = record(
        store, decision_id="DEC-CANON-A2", idempotency_key="idem-CANON-A2",
        stage=2, phase_id=canonical_a2.phase_id, sequence_id=canonical_a2.sequence_id,
    )
    with pytest.raises(GovernanceError, match="requires all earlier accepted transitions"):
        store.commit_transition(
            credential="human-approve", transition_id="TR-CANON-A2",
            idempotency_key="transition-CANON-A2", decision_id=decision.decision_id,
            project_id="PRJ-001", request_id="REQ-001", route="A", stage=2,
            dossier_digest_sha256="a" * 64,
            phase_id=canonical_a2.phase_id, sequence_id=canonical_a2.sequence_id,
        )


def test_phase_identity_mismatch_is_rejected_at_authorization(store):
    from opc_agents.phase_identity import canonical_route_a

    decision = record(store)
    identity = canonical_route_a(1)
    with pytest.raises(GovernanceError, match="phase identity or sequence mismatch"):
        store.authorize_transition(
            credential="human-approve", decision_id=decision.decision_id,
            project_id="PRJ-001", request_id="REQ-001", route="A", stage=1,
            dossier_digest_sha256="a" * 64,
            phase_id=identity.phase_id, sequence_id=identity.sequence_id,
        )


def test_phase_identity_survives_store_reopen_and_digest_readback(tmp_path, principals):
    from opc_agents.phase_identity import canonical_route_a

    database = tmp_path / "phase-identity-reopen.sqlite3"
    first = SQLiteGovernanceStore(database, lambda credential: principals.get(credential))
    identity = canonical_route_a(1)
    original = record(
        first, decision_id="DEC-REOPEN-CANON", idempotency_key="idem-REOPEN-CANON",
        phase_id=identity.phase_id, sequence_id=identity.sequence_id,
    )
    reopened = SQLiteGovernanceStore(database, lambda credential: principals.get(credential))
    loaded = reopened.list_decisions(
        credential="human-approve", project_id="PRJ-001"
    )
    assert loaded == (original,)



def test_legacy_ledger_migration_preserves_v1_digests_and_assigns_historical_identity(tmp_path, principals):
    import hashlib
    import json

    database = tmp_path / "legacy-ledger.sqlite3"
    decision_body = {
        "decision_id": "DEC-LEGACY", "idempotency_key": "idem-LEGACY",
        "project_id": "PRJ-001", "request_id": "REQ-001", "route": "A",
        "stage": 5, "dossier_digest_sha256": "a" * 64, "decision": "APPROVED",
        "rationale": "Historical A5 decision retained without digest mutation.",
        "actor_id": "human:owner", "actor_type": "HUMAN",
        "created_at": "2026-01-01T00:00:00+00:00",
    }
    decision_digest = hashlib.sha256(json.dumps(
        decision_body, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    ).encode("utf-8")).hexdigest()
    transition_body = {
        "transition_id": "TR-LEGACY", "idempotency_key": "transition-LEGACY",
        "decision_id": "DEC-LEGACY", "project_id": "PRJ-001",
        "request_id": "REQ-001", "route": "A", "stage": 5,
        "dossier_digest_sha256": "a" * 64,
        "approval_record_digest_sha256": decision_digest,
        "actor_id": "human:owner", "created_at": "2026-01-01T00:01:00+00:00",
    }
    transition_digest = hashlib.sha256(json.dumps(
        transition_body, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    ).encode("utf-8")).hexdigest()
    with sqlite3.connect(database) as db:
        db.execute("""CREATE TABLE governance_decisions (
            decision_id TEXT PRIMARY KEY, idempotency_key TEXT NOT NULL UNIQUE,
            project_id TEXT NOT NULL, request_id TEXT NOT NULL,
            route TEXT NOT NULL CHECK(route IN ('A','B','C')),
            stage INTEGER NOT NULL, dossier_digest_sha256 TEXT NOT NULL,
            decision TEXT NOT NULL, rationale TEXT NOT NULL, actor_id TEXT NOT NULL,
            actor_type TEXT NOT NULL, created_at TEXT NOT NULL,
            record_digest_sha256 TEXT NOT NULL)""")
        db.execute("""CREATE TABLE lifecycle_transitions (
            transition_id TEXT PRIMARY KEY, idempotency_key TEXT NOT NULL UNIQUE,
            decision_id TEXT NOT NULL REFERENCES governance_decisions(decision_id),
            project_id TEXT NOT NULL, request_id TEXT NOT NULL, route TEXT NOT NULL,
            stage INTEGER NOT NULL, dossier_digest_sha256 TEXT NOT NULL,
            approval_record_digest_sha256 TEXT NOT NULL, actor_id TEXT NOT NULL,
            created_at TEXT NOT NULL, transition_digest_sha256 TEXT NOT NULL)""")
        db.execute(
            "INSERT INTO governance_decisions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (*decision_body.values(), decision_digest),
        )
        db.execute(
            "INSERT INTO lifecycle_transitions VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (*transition_body.values(), transition_digest),
        )

    migrated = SQLiteGovernanceStore(
        database, lambda credential: principals.get(credential),
    )
    loaded = migrated.authorize_transition(
        credential="human-approve", decision_id="DEC-LEGACY",
        project_id="PRJ-001", request_id="REQ-001", route="A", stage=5,
        dossier_digest_sha256="a" * 64,
    )
    assert loaded.record_digest_sha256 == decision_digest
    assert loaded.digest_version == 1
    assert loaded.phase_id == "route_a.historical.stage_delivery_05.v1"
    transitions = migrated.list_transitions(
        credential="human-approve", project_id="PRJ-001",
    )
    assert transitions[0]["transition_digest_sha256"] == transition_digest
    assert transitions[0]["digest_version"] == 1
    assert transitions[0]["sequence_id"] == "route_a.historical.v1"
    reopened = SQLiteGovernanceStore(
        database, lambda credential: principals.get(credential),
    )
    assert reopened.list_transitions(
        credential="human-approve", project_id="PRJ-001",
    )[0]["transition_digest_sha256"] == transition_digest
