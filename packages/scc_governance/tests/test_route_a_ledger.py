from __future__ import annotations

from pathlib import Path

import pytest

from scc_core.route_a_ledger import (
    ROUTE_A_PHASE_IDS,
    RouteALedgerError,
    SQLiteRouteALedger,
)

# Each test receives an isolated SQLite database under pytest's managed tmp_path.
# Tests must never delete or mutate a repository-owned data file.
REAL_DB = Path("route_a_ledger_test.sqlite3")


def _digest() -> str:
    return "a" * 64


@pytest.fixture(autouse=True)
def _isolated_db_per_test(tmp_path, monkeypatch):
    database = tmp_path / "route_a_ledger_test.sqlite3"
    monkeypatch.setitem(globals(), "REAL_DB", database)


def test_route_a_phase_sequence_is_enforced():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    digest = _seed_design_phase(1)
    with pytest.raises(RouteALedgerError, match="requires A1 to be ACCEPTED"):
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id="A2",
            digest_sha256=digest, decided_by="scc",
        )


def test_route_a_a1_to_a10_require_persisted_design_evidence_and_a11_has_dedicated_gate():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    for phase in ROUTE_A_PHASE_IDS[:7]:
        digest = _seed_design_phase(int(phase[1:]) - 1)
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id=phase,
            digest_sha256=digest, decided_by="scc",
        )
    for phase in ROUTE_A_PHASE_IDS[7:10]:
        ledger._accept_verified(
            project_id="p1", request_id="r1", phase_id=phase,
            digest_sha256=_digest(), decided_by="scc",
        )
    with pytest.raises(RouteALedgerError, match="evidence-bound governance gate"):
        ledger.accept(
            project_id="p1", request_id="r1", phase_id="A11",
            digest_sha256=_digest(), decided_by="scc",
        )
    records = ledger.list_for_request(project_id="p1", request_id="r1")
    assert [record.phase_id for record in records] == list(ROUTE_A_PHASE_IDS[:10])
    assert all(record.state == "ACCEPTED" for record in records)


def test_route_a_a8_authorization_requires_a1_to_a7_accepted():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    for phase in ROUTE_A_PHASE_IDS[:6]:
        digest = _seed_design_phase(int(phase[1:]) - 1)
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id=phase,
            digest_sha256=digest, decided_by="scc",
        )
    with pytest.raises(RouteALedgerError, match="missing: A7"):
        ledger.assert_ready_for_execution(project_id="p1", request_id="r1")
    digest = _seed_design_phase(6)
    ledger.accept_design_phase(
        project_id="p1", request_id="r1", phase_id="A7",
        digest_sha256=digest, decided_by="scc",
    )
    ledger.assert_ready_for_execution(project_id="p1", request_id="r1")


def test_route_a_rejects_unknown_phase():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    with pytest.raises(RouteALedgerError, match="Unknown Route A phase"):
        ledger.accept(
            project_id="p1",
            request_id="r1",
            phase_id="A13",
            digest_sha256=_digest(),
            decided_by="scc",
        )


def test_route_a_phase_replay_is_idempotent_but_changed_decision_is_rejected():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    digest = _seed_design_phase(0)
    first = ledger.accept_design_phase(
        project_id="p1", request_id="r1", phase_id="A1",
        digest_sha256=digest, decided_by="scc",
    )
    replay = ledger.accept_design_phase(
        project_id="p1", request_id="r1", phase_id="A1",
        digest_sha256=digest, decided_by="scc",
    )
    assert replay == first
    with pytest.raises(RouteALedgerError, match="does not match persisted"):
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id="A1",
            digest_sha256="b" * 64, decided_by="scc",
        )



def test_route_a_design_phase_requires_independent_evidence_and_decision_actors():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    digest = _seed_design_phase(0, recorded_by="evidence-author")
    with pytest.raises(RouteALedgerError, match="must be independent"):
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id="A1",
            digest_sha256=digest, decided_by="evidence-author",
        )


@pytest.mark.parametrize("bad_digest", ["A" * 64, "g" * 64, "a" * 63, "a" * 65, ""])
def test_route_a_rejects_noncanonical_phase_digest(bad_digest):
    ledger = SQLiteRouteALedger(str(REAL_DB))
    _seed_design_phase(0)
    with pytest.raises(RouteALedgerError, match="lowercase SHA-256"):
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id="A1",
            digest_sha256=bad_digest, decided_by="scc",
        )


@pytest.mark.parametrize(
    "field,value",
    [("project_id", ""), ("request_id", " "), ("decided_by", "")],
)
def test_route_a_rejects_missing_phase_identity(field, value):
    ledger = SQLiteRouteALedger(str(REAL_DB))
    args = {
        "project_id": "p1", "request_id": "r1", "phase_id": "A12",
        "digest_sha256": _digest(), "decided_by": "scc",
    }
    args[field] = value
    with pytest.raises(RouteALedgerError, match=f"{field} must be a non-empty string"):
        ledger._accept_verified(**args)



def test_route_a_concurrent_exact_replays_serialize_to_one_immutable_record():
    from concurrent.futures import ThreadPoolExecutor

    ledger = SQLiteRouteALedger(str(REAL_DB))
    for phase_index in range(6):
        digest = _seed_design_phase(
            phase_index, project_id="p-concurrent", request_id="r-concurrent"
        )
        ledger.accept_design_phase(
            project_id="p-concurrent", request_id="r-concurrent",
            phase_id=f"A{phase_index + 1}", digest_sha256=digest, decided_by="scc",
        )

    a7_digest = _seed_design_phase(
        6, project_id="p-concurrent", request_id="r-concurrent"
    )

    def accept_a7():
        return ledger.accept_design_phase(
            project_id="p-concurrent", request_id="r-concurrent", phase_id="A7",
            digest_sha256=a7_digest, decided_by="scc",
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: accept_a7(), range(16)))

    assert len({record.decided_at for record in results}) == 1
    assert all(record.phase_id == "A7" for record in results)
    assert len(ledger.list_for_request(
        project_id="p-concurrent", request_id="r-concurrent"
    )) == 7


def _seed_design_phase(phase: int, *, project_id: str = "p1", request_id: str = "r1",
                      status: str = "READY",
                      recorded_by: str = "evidence-author",
                      include_scc_decision: bool = True) -> str:
    import hashlib
    import json
    import sqlite3

    evidence = {"request_id": request_id}
    if phase == 5:
        evidence.update({
            "decision_ref": f"decision:{project_id}:{request_id}",
            "decision": "GO",
            "rationale": "investment case supported",
            "decision_criteria": ["value", "risk"],
            "rejected_options": ["alternative-b"],
            "conditions": [],
            "decision_owner": "investment-committee",
            "evidence_refs": ["feasibility:dossier"],
        })
    evidence_json = json.dumps(
        evidence, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    )
    value = hashlib.sha256(evidence_json.encode("utf-8")).hexdigest()
    with sqlite3.connect(REAL_DB) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS design_phase_evidence (
                evidence_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, route TEXT NOT NULL,
                phase INTEGER NOT NULL, status TEXT NOT NULL, evidence_json TEXT NOT NULL,
                evidence_digest TEXT NOT NULL, recorded_by TEXT NOT NULL, created_at TEXT NOT NULL,
                UNIQUE(project_id, route, phase)
            )"""
        )
        conn.execute(
            "INSERT INTO design_phase_evidence VALUES(?,?,?,?,?,?,?,?,?)",
            (f"ev-{project_id}-{phase}", project_id, "A", phase, status, evidence_json, value, recorded_by,
             "2026-12-27T00:00:00+00:00"),
        )
        if phase == 5 and include_scc_decision:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS governance_decisions (
                    decision_id TEXT PRIMARY KEY, idempotency_key TEXT, project_id TEXT,
                    request_id TEXT, route TEXT, stage INTEGER, dossier_digest_sha256 TEXT,
                    decision TEXT, rationale TEXT, actor_id TEXT, actor_type TEXT,
                    created_at TEXT, phase_id TEXT, sequence_id TEXT, digest_version INTEGER,
                    record_digest_sha256 TEXT
                );
                CREATE TABLE IF NOT EXISTS lifecycle_transitions (
                    transition_id TEXT PRIMARY KEY, idempotency_key TEXT, decision_id TEXT,
                    project_id TEXT, request_id TEXT, route TEXT, stage INTEGER,
                    dossier_digest_sha256 TEXT, approval_record_digest_sha256 TEXT,
                    actor_id TEXT, created_at TEXT, phase_id TEXT, sequence_id TEXT,
                    digest_version INTEGER, transition_digest_sha256 TEXT
                );
            """)
            decision_body = {
                "decision_id": evidence["decision_ref"],
                "idempotency_key": f"decision-key:{project_id}:{request_id}",
                "project_id": project_id, "request_id": request_id,
                "route": "A", "stage": 6, "dossier_digest_sha256": value,
                "decision": "APPROVED", "rationale": "human SCC investment approval",
                "actor_id": "scc", "actor_type": "HUMAN",
                "created_at": "2026-12-27T00:01:00+00:00",
                "phase_id": "route_a.canonical.a6.v1",
                "sequence_id": "route_a.canonical.v1", "digest_version": 2,
            }
            decision_digest = hashlib.sha256(json.dumps(
                decision_body, ensure_ascii=False, sort_keys=True,
                separators=(",", ":"), allow_nan=False,
            ).encode("utf-8")).hexdigest()
            conn.execute(
                "INSERT INTO governance_decisions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (*decision_body.values(), decision_digest),
            )
            transition_body = {
                "transition_id": f"transition:{project_id}:{request_id}",
                "idempotency_key": f"transition-key:{project_id}:{request_id}",
                "decision_id": evidence["decision_ref"], "project_id": project_id,
                "request_id": request_id, "route": "A", "stage": 6,
                "dossier_digest_sha256": value,
                "approval_record_digest_sha256": decision_digest,
                "actor_id": "scc", "created_at": "2026-12-27T00:02:00+00:00",
                "phase_id": "route_a.canonical.a6.v1",
                "sequence_id": "route_a.canonical.v1", "digest_version": 2,
            }
            transition_digest = hashlib.sha256(json.dumps(
                transition_body, ensure_ascii=False, sort_keys=True,
                separators=(",", ":"), allow_nan=False,
            ).encode("utf-8")).hexdigest()
            conn.execute(
                "INSERT INTO lifecycle_transitions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (*transition_body.values(), transition_digest),
            )
    return value


@pytest.mark.parametrize("phase_id,index", [("A1", 0), ("A2", 1), ("A3", 2),
                                            ("A4", 3), ("A5", 4), ("A6", 5), ("A7", 6)])
def test_route_a_a1_to_a7_acceptance_requires_exact_persisted_design_evidence(phase_id, index):
    ledger = SQLiteRouteALedger(str(REAL_DB))
    for prior_index in range(index):
        prior_id = f"A{prior_index + 1}"
        prior_digest = _seed_design_phase(prior_index)
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id=prior_id,
            digest_sha256=prior_digest, decided_by="scc",
        )
    digest = _seed_design_phase(index)
    accepted = ledger.accept_design_phase(
        project_id="p1", request_id="r1", phase_id=phase_id,
        digest_sha256=digest, decided_by="scc",
    )
    assert accepted.phase_id == phase_id
    assert accepted.digest_sha256 == digest


def test_route_a_phase_evidence_digest_is_recomputed_from_persisted_content():
    import sqlite3

    ledger = SQLiteRouteALedger(str(REAL_DB))
    digest = _seed_design_phase(0)
    with sqlite3.connect(REAL_DB) as conn:
        conn.execute(
            "UPDATE design_phase_evidence SET evidence_json=? WHERE project_id=? AND route='A' AND phase=0",
            ('{"request_id":"r1","tampered":true}', "p1"),
        )
    with pytest.raises(RouteALedgerError, match="digest does not match persisted DesignStandard evidence content"):
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id="A1",
            digest_sha256=digest, decided_by="scc",
        )


def test_route_a_phase_evidence_cannot_be_replayed_across_requests():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    digest = _seed_design_phase(0, project_id="p1", request_id="request-original")
    with pytest.raises(RouteALedgerError, match="request_id does not match"):
        ledger.accept_design_phase(
            project_id="p1", request_id="request-replay", phase_id="A1",
            digest_sha256=digest, decided_by="scc",
        )
    assert ledger.get(
        project_id="p1", request_id="request-replay", phase_id="A1"
    ) is None


def test_route_a_a6_requires_exact_persisted_human_scc_investment_decision():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    for index in range(5):
        digest = _seed_design_phase(index)
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id=f"A{index + 1}",
            digest_sha256=digest, decided_by="scc",
        )
    digest = _seed_design_phase(5, include_scc_decision=False)
    with pytest.raises(RouteALedgerError, match="canonical SCC governance decision"):
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id="A6",
            digest_sha256=digest, decided_by="scc",
        )


def test_route_a_a6_rejects_tampered_scc_decision_digest():
    import sqlite3

    ledger = SQLiteRouteALedger(str(REAL_DB))
    for index in range(5):
        digest = _seed_design_phase(index)
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id=f"A{index + 1}",
            digest_sha256=digest, decided_by="scc",
        )
    digest = _seed_design_phase(5)
    with sqlite3.connect(REAL_DB) as conn:
        conn.execute(
            "UPDATE governance_decisions SET record_digest_sha256=? WHERE decision_id=?",
            ("0" * 64, "decision:p1:r1"),
        )
    with pytest.raises(RouteALedgerError, match="decision integrity"):
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id="A6",
            digest_sha256=digest, decided_by="scc",
        )


def test_route_a_a1_to_a7_rejects_orphan_or_mismatched_evidence():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    with pytest.raises(RouteALedgerError, match="persisted DesignStandard phase evidence"):
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id="A1",
            digest_sha256=_digest(), decided_by="scc",
        )
    actual = _seed_design_phase(0)
    with pytest.raises(RouteALedgerError, match="does not match persisted"):
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id="A1",
            digest_sha256="b" * 64, decided_by="scc",
        )
    independent_approval = ledger.accept_design_phase(
        project_id="p1", request_id="r1", phase_id="A1",
        digest_sha256=actual, decided_by="independent-scc-approver",
    )
    assert independent_approval.decided_by == "independent-scc-approver"


def test_route_a_a1_to_a7_rejects_blocked_design_phase():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    digest = _seed_design_phase(0, status="BLOCKED")
    with pytest.raises(RouteALedgerError, match="must be READY"):
        ledger.accept_design_phase(
            project_id="p1", request_id="r1", phase_id="A1",
            digest_sha256=digest, decided_by="scc",
        )


def test_route_a_direct_ledger_accept_cannot_bypass_a1_to_a7_evidence_gate():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    with pytest.raises(RouteALedgerError, match="must be accepted through its evidence-bound governance gate"):
        ledger.accept(
            project_id="p1", request_id="r1", phase_id="A1",
            digest_sha256=_digest(), decided_by="scc",
        )


def test_a9_and_a10_require_exact_persisted_execution_and_results_evidence(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace
    import scc_core.execution_governance as execution_governance
    import scc_core.design_standard as design_standard

    database = str(tmp_path / "route-a-a9-a10.sqlite3")
    ledger = SQLiteRouteALedger(database)
    project_id, request_id = "project-a9-a10", "request-a9-a10"
    for phase_id in ROUTE_A_PHASE_IDS[:7]:
        ledger._accept_verified(
            project_id=project_id, request_id=request_id, phase_id=phase_id,
            digest_sha256="a" * 64, decided_by="scc",
        )
    auth_evidence = {
        "snapshot_id": "snapshot-a8",
        "snapshot_digest": "b" * 64,
        "authorization_id": "authorization-a8",
        "request_id": request_id,
    }
    auth_json = json.dumps(auth_evidence, sort_keys=True, separators=(",", ":"))
    import hashlib
    auth_digest = hashlib.sha256(auth_json.encode("utf-8")).hexdigest()
    ledger._accept_verified(
        project_id=project_id, request_id=request_id, phase_id="A8",
        digest_sha256=auth_digest, decided_by="scc", evidence_json=auth_json,
    )
    authorization = SimpleNamespace(
        authorization_id="authorization-a8", project_id=project_id,
        plan_id="plan-a8", task_id="task-a8", snapshot_id="snapshot-a8",
        snapshot_digest_sha256="b" * 64, request_digest="d" * 64,
        decision="ALLOW", revoked_at=None,
    )
    intent = SimpleNamespace(
        state="SUCCEEDED", project_id=project_id,
        authorization_id="authorization-a8", plan_id="plan-a8",
        task_id="task-a8", runtime_name="cayu",
        runtime_execution_id="task-a8", request_digest="d" * 64,
        fencing_token=4, submission_worker_id="cayu-worker-authenticated",
    )

    class FakeExecutionGovernance:
        def __init__(self, database):
            assert database == database_path

        def get_authorization(self, authorization_id):
            assert authorization_id == authorization.authorization_id
            return authorization

        def get_intent(self, intent_id):
            assert intent_id == "intent-a9"
            return intent

    database_path = database
    monkeypatch.setattr(execution_governance, "ExecutionGovernanceStore", FakeExecutionGovernance)
    a9_evidence = {
        "authorization_id": "authorization-a8", "intent_id": "intent-a9",
        "task_id": "task-a8", "runtime_name": "cayu",
        "runtime_execution_id": "task-a8", "request_digest": "d" * 64,
        "executor_id": "cayu-worker-authenticated", "fencing_token": 4,
        "evidence_refs": ["cayu:task-a8", "scc:intent-a9"],
    }
    a9 = ledger.accept_dispatch_phase(
        project_id=project_id, request_id=request_id,
        evidence=a9_evidence, decided_by="scc-independent-reviewer",
    )
    assert a9.phase_id == "A9"
    assert json.loads(a9.evidence_json) == a9_evidence

    evidence_digest = "sha256:" + "e" * 64
    class FakeDesignStandard:
        def __init__(self, database):
            assert database == database_path

        def get_execution_verification(self, *, verification_id):
            assert verification_id == "verification-a10"
            return {
                "verification_id": verification_id,
                "snapshot_id": "snapshot-a8",
                "snapshot_digest": "b" * 64,
                "authorization_id": "authorization-a8",
                "intent_id": "intent-a9",
                "verified_by": "execution-verifier",
                "evidence": {
                    "receipt_ref": "cayu-evidence:intent-a9",
                    "evidence_digest": evidence_digest,
                },
            }

    monkeypatch.setattr(design_standard, "DesignStandardStore", FakeDesignStandard)
    a10_evidence = {
        "verification_id": "verification-a10",
        "authorization_id": "authorization-a8",
        "intent_id": "intent-a9",
        "snapshot_id": "snapshot-a8",
        "snapshot_digest": "b" * 64,
        "receipt_ref": "cayu-evidence:intent-a9",
        "evidence_digest": evidence_digest,
        "evidence_refs": ["cayu-evidence:intent-a9"],
        "task_id": "task-a8",
        "runtime_execution_id": "task-a8",
        "request_digest": "d" * 64,
    }
    a10 = ledger.accept_results_phase(
        project_id=project_id, request_id=request_id,
        evidence=a10_evidence, decided_by="scc-results-reviewer",
    )
    replay = ledger.accept_results_phase(
        project_id=project_id, request_id=request_id,
        evidence=a10_evidence, decided_by="scc-results-reviewer",
    )
    assert a10.phase_id == "A10"
    assert replay == a10
    assert json.loads(a10.evidence_json) == a10_evidence

