from __future__ import annotations

import pytest

from scc_core import route_a_a12
from scc_core.errors import AuthorizationError, ConflictError, ValidationError
from scc_core.identity import AuthenticatedPrincipal
from scc_core.route_a_ledger import ROUTE_A_PHASE_IDS, RouteALedgerError, SQLiteRouteALedger


class FakeDesignStandardStore:
    def __init__(self, database):
        self.database = database

    def verify_execution(self, **kwargs):
        assert kwargs["snapshot_id"] == "snapshot-1"
        assert kwargs["authorization_id"] == "authorization-1"
        assert kwargs["intent_id"] == "intent-1"
        self.verification_evidence = kwargs["evidence"]
        return "verification-1"

    def accept(self, **kwargs):
        assert kwargs["result"] == "ACCEPTED"
        assert kwargs["evidence"]["verification_id"] == "verification-1"
        assert kwargs["accepted_by"] == "scc-acceptor"
        self.acceptance_evidence = kwargs["evidence"]
        return "acceptance-1"

    def get_execution_verification(self, *, verification_id):
        assert verification_id == "verification-1"
        return {
            "snapshot_id": "snapshot-1", "snapshot_digest": "c" * 64,
            "authorization_id": "authorization-1", "intent_id": "intent-1",
            "verified_by": "execution-verifier",
            "evidence": self.verification_evidence,
        }

    def get_acceptance(self, *, acceptance_id):
        assert acceptance_id == "acceptance-1"
        return {
            "snapshot_id": "snapshot-1", "snapshot_digest": "c" * 64,
            "result": "ACCEPTED", "accepted_by": "scc-acceptor",
            "evidence": self.acceptance_evidence,
        }

    def record_phase(self, **kwargs):
        assert kwargs["phase"] == 10
        assert kwargs["status"] == "READY"
        assert kwargs["evidence"]["acceptance_id"] == "acceptance-1"
        return "phase-evidence-1"


def test_a12_coordinator_is_replayable_and_does_not_reauthorize_or_dispatch(tmp_path, monkeypatch):
    database = str(tmp_path / "scc.sqlite3")
    ledger = SQLiteRouteALedger(database)
    for phase_id in ROUTE_A_PHASE_IDS[:7]:
        ledger._accept_verified(
            project_id="project-1", request_id="request-1", phase_id=phase_id,
            digest_sha256="a" * 64, decided_by="scc",
        )
    auth_evidence = {
        "snapshot_id": "snapshot-1", "snapshot_digest": "c" * 64,
        "authorization_id": "authorization-1", "request_id": "request-1",
    }
    ledger._accept_verified(
        project_id="project-1", request_id="request-1", phase_id="A8",
        digest_sha256=route_a_a12._canonical_digest(auth_evidence), decided_by="scc",
    )
    for phase_id in ("A9", "A10"):
        ledger._accept_verified(
            project_id="project-1", request_id="request-1", phase_id=phase_id,
            digest_sha256="a" * 64, decided_by="scc",
        )
    monkeypatch.setattr(route_a_a12, "DesignStandardStore", FakeDesignStandardStore)
    evidence = {
        "qcid": {
            "assessment_id": "qcid-1",
            "artifact_ref": "cayu-evidence:intent-1",
            "artifact_digest": "b" * 64,
            "verifier_id": "qcid-verifier",
        }
    }
    args = dict(
        database=database, project_id="project-1", request_id="request-1",
        snapshot_id="snapshot-1", snapshot_digest="c" * 64,
        authorization_id="authorization-1", intent_id="intent-1",
        verification_evidence=evidence,
        verifier_principal=AuthenticatedPrincipal(
            "execution-verifier", frozenset({"design:verify"}), "test-issuer"
        ),
        acceptor_principal=AuthenticatedPrincipal(
            "scc-acceptor", frozenset({"design:accept"}), "test-issuer"
        ),
    )
    first = route_a_a12.accept_route_a_execution(**args)
    replay = route_a_a12.accept_route_a_execution(**args)
    assert replay == first
    a12 = ledger.get(project_id="project-1", request_id="request-1", phase_id="A11")
    assert a12 is not None
    assert a12.state == "ACCEPTED"
    assert a12.digest_sha256 == first.phase_digest_sha256
    assert len(ledger.list_for_request(project_id="project-1", request_id="request-1")) == 12


def test_a12_requires_distinct_verifier_and_acceptor(tmp_path):
    with pytest.raises(ConflictError, match="must differ"):
        route_a_a12.accept_route_a_execution(
            database=str(tmp_path / "scc.sqlite3"),
            project_id="p", request_id="r", snapshot_id="s",
            snapshot_digest="a" * 64, authorization_id="auth", intent_id="intent",
            verification_evidence={"qcid": {"assessment_id": "q", "artifact_digest": "b" * 64}},
            verifier_principal=AuthenticatedPrincipal(
                "same", frozenset({"design:verify", "design:accept"}), "test-issuer"
            ),
            acceptor_principal=AuthenticatedPrincipal(
                "same", frozenset({"design:verify", "design:accept"}), "test-issuer"
            ),
        )


@pytest.mark.parametrize("failure_stage", ["verify", "accept", "phase"])
def test_a12_recovers_after_restart_at_each_durable_boundary(
    tmp_path, monkeypatch, failure_stage
):
    database = str(tmp_path / "scc-recovery.sqlite3")
    ledger = SQLiteRouteALedger(database)
    for phase_id in ROUTE_A_PHASE_IDS[:7]:
        ledger._accept_verified(
            project_id="project-recovery", request_id="request-recovery",
            phase_id=phase_id, digest_sha256="a" * 64, decided_by="scc",
        )
    auth_evidence = {
        "snapshot_id": "snapshot-recovery", "snapshot_digest": "c" * 64,
        "authorization_id": "authorization-recovery", "request_id": "request-recovery",
    }
    ledger._accept_verified(
        project_id="project-recovery", request_id="request-recovery", phase_id="A8",
        digest_sha256=route_a_a12._canonical_digest(auth_evidence), decided_by="scc",
    )
    for phase_id in ("A9", "A10"):
        ledger._accept_verified(
            project_id="project-recovery", request_id="request-recovery",
            phase_id=phase_id, digest_sha256="a" * 64, decided_by="scc",
        )

    class CrashAfterWriteStore:
        completed = set()
        fail_at = failure_stage

        def __init__(self, database):
            self.database = database

        def _persist_then_maybe_crash(self, stage, value):
            if stage not in self.completed:
                self.completed.add(stage)
                if stage == self.fail_at:
                    raise RuntimeError("simulated process restart after durable write")
            return value

        verification_record = None
        acceptance_record = None

        def verify_execution(self, **kwargs):
            type(self).verification_record = {
                "snapshot_id": kwargs["snapshot_id"],
                "snapshot_digest": kwargs["snapshot_digest"],
                "authorization_id": kwargs["authorization_id"],
                "intent_id": kwargs["intent_id"],
                "verified_by": kwargs["verified_by"],
                "evidence": kwargs["evidence"],
            }
            return self._persist_then_maybe_crash("verify", "verification-recovery")

        def accept(self, **kwargs):
            assert kwargs["evidence"]["verification_id"] == "verification-recovery"
            type(self).acceptance_record = {
                "snapshot_id": kwargs["snapshot_id"],
                "snapshot_digest": kwargs["snapshot_digest"],
                "result": kwargs["result"],
                "accepted_by": kwargs["accepted_by"],
                "evidence": kwargs["evidence"],
            }
            return self._persist_then_maybe_crash("accept", "acceptance-recovery")

        def get_execution_verification(self, *, verification_id):
            assert verification_id == "verification-recovery"
            return type(self).verification_record

        def get_acceptance(self, *, acceptance_id):
            assert acceptance_id == "acceptance-recovery"
            return type(self).acceptance_record

        def record_phase(self, **kwargs):
            assert kwargs["evidence"]["acceptance_id"] == "acceptance-recovery"
            return self._persist_then_maybe_crash("phase", "phase-evidence-recovery")

    monkeypatch.setattr(route_a_a12, "DesignStandardStore", CrashAfterWriteStore)
    args = dict(
        database=database, project_id="project-recovery", request_id="request-recovery",
        snapshot_id="snapshot-recovery", snapshot_digest="c" * 64,
        authorization_id="authorization-recovery", intent_id="intent-recovery",
        verification_evidence={
            "qcid": {
                "assessment_id": "qcid-recovery",
                "artifact_ref": "cayu-evidence:intent-recovery",
                "artifact_digest": "b" * 64,
                "verifier_id": "qcid-verifier",
            }
        },
        verifier_principal=AuthenticatedPrincipal(
            "execution-verifier", frozenset({"design:verify"}), "test-issuer"
        ),
        acceptor_principal=AuthenticatedPrincipal(
            "scc-acceptor", frozenset({"design:accept"}), "test-issuer"
        ),
    )

    with pytest.raises(RuntimeError, match="simulated process restart"):
        route_a_a12.accept_route_a_execution(**args)

    recovered = route_a_a12.accept_route_a_execution(**args)
    assert recovered.verification_id == "verification-recovery"
    assert recovered.acceptance_id == "acceptance-recovery"
    assert ledger.get(
        project_id="project-recovery", request_id="request-recovery", phase_id="A12"
    ).state == "ACCEPTED"


def test_a12_cannot_be_accepted_through_the_generic_ledger_entrypoint(tmp_path):
    ledger = SQLiteRouteALedger(str(tmp_path / "scc.sqlite3"))
    for phase_id in ROUTE_A_PHASE_IDS[:11]:
        ledger._accept_verified(
            project_id="project-1", request_id="request-1", phase_id=phase_id,
            digest_sha256="a" * 64, decided_by="scc",
        )
    with pytest.raises(RouteALedgerError, match="A11 must be accepted through its evidence-bound governance gate"):
        ledger.accept(
            project_id="project-1", request_id="request-1", phase_id="A12",
            digest_sha256="b" * 64, decided_by="scc-acceptor",
        )
    assert ledger.get(project_id="project-1", request_id="request-1", phase_id="A12") is None

def test_a12_rejects_untrusted_or_underprivileged_actor_values(tmp_path):
    base = dict(
        database=str(tmp_path / "scc.sqlite3"),
        project_id="p", request_id="r", snapshot_id="s",
        snapshot_digest="a" * 64, authorization_id="auth", intent_id="intent",
        verification_evidence={
            "qcid": {
                "assessment_id": "q",
                "artifact_ref": "cayu-evidence:intent",
                "artifact_digest": "b" * 64,
                "verifier_id": "qcid-reviewer",
            }
        },
    )
    with pytest.raises(AuthorizationError, match="trusted authenticated execution-verifier"):
        route_a_a12.accept_route_a_execution(
            **base, verifier_principal="execution-verifier",
            acceptor_principal=AuthenticatedPrincipal(
                "scc-acceptor", frozenset({"design:accept"}), "test-issuer"
            ),
        )
    with pytest.raises(AuthorizationError, match="lacks design:verify"):
        route_a_a12.accept_route_a_execution(
            **base,
            verifier_principal=AuthenticatedPrincipal(
                "execution-verifier", frozenset(), "test-issuer"
            ),
            acceptor_principal=AuthenticatedPrincipal(
                "scc-acceptor", frozenset({"design:accept"}), "test-issuer"
            ),
        )
    with pytest.raises(AuthorizationError, match="lacks design:accept"):
        route_a_a12.accept_route_a_execution(
            **base,
            verifier_principal=AuthenticatedPrincipal(
                "execution-verifier", frozenset({"design:verify"}), "test-issuer"
            ),
            acceptor_principal=AuthenticatedPrincipal(
                "scc-acceptor", frozenset(), "test-issuer"
            ),
        )


def test_a12_finalizes_from_separately_persisted_authenticated_decisions(tmp_path, monkeypatch):
    database = str(tmp_path / "scc.sqlite3")
    ledger = SQLiteRouteALedger(database)
    for phase_id in ROUTE_A_PHASE_IDS[:7]:
        ledger._accept_verified(
            project_id="project-finalize", request_id="request-finalize",
            phase_id=phase_id, digest_sha256="a" * 64, decided_by="scc",
        )
    a11_evidence = {
        "snapshot_id": "snapshot-finalize",
        "snapshot_digest": "c" * 64,
        "authorization_id": "authorization-finalize",
        "request_id": "request-finalize",
    }
    ledger._accept_verified(
        project_id="project-finalize", request_id="request-finalize", phase_id="A8",
        digest_sha256=route_a_a12._canonical_digest(a11_evidence), decided_by="scc",
    )
    for phase_id in ("A9", "A10"):
        ledger._accept_verified(
            project_id="project-finalize", request_id="request-finalize",
            phase_id=phase_id, digest_sha256="a" * 64, decided_by="scc",
        )
    verification_evidence = {
        "qcid": {
            "assessment_id": "qcid-finalize",
            "artifact_ref": "cayu-evidence:intent-finalize",
            "artifact_digest": "b" * 64,
            "verifier_id": "qcid-independent",
        }
    }
    verification_id = "verification-finalize"
    acceptance_evidence = {
        "verification_id": verification_id,
        "authorization_id": "authorization-finalize",
        "intent_id": "intent-finalize",
        "snapshot_id": "snapshot-finalize",
        "snapshot_digest": "c" * 64,
        "qcid_assessment_id": "qcid-finalize",
        "qcid_artifact_digest": "b" * 64,
        "qcid_verifier_id": "qcid-independent",
        "qcid_artifact_ref": "cayu-evidence:intent-finalize",
        "verification_evidence_digest": route_a_a12._canonical_digest(verification_evidence),
        "verified_by": "execution-verifier",
    }

    class PersistedDecisions:
        def __init__(self, database):
            self.database = database

        def get_execution_verification(self, *, verification_id):
            assert verification_id == "verification-finalize"
            return {
                "verification_id": verification_id,
                "snapshot_id": "snapshot-finalize",
                "snapshot_digest": "c" * 64,
                "authorization_id": "authorization-finalize",
                "intent_id": "intent-finalize",
                "evidence": verification_evidence,
                "verified_by": "execution-verifier",
            }

        def get_acceptance(self, *, acceptance_id):
            assert acceptance_id == "acceptance-finalize"
            return {
                "acceptance_id": acceptance_id,
                "snapshot_id": "snapshot-finalize",
                "snapshot_digest": "c" * 64,
                "result": "ACCEPTED",
                "evidence": acceptance_evidence,
                "accepted_by": "scc-acceptor",
            }

        def record_phase(self, **kwargs):
            assert kwargs["phase"] == 10
            assert kwargs["recorded_by"] == "scc-acceptor"
            return "phase-evidence-finalize"

    class Snapshot:
        route = "A"
        digest = "c" * 64

    class PersistedDecisionsWithSnapshot(PersistedDecisions):
        def get_snapshot(self, *, snapshot_id, project_id):
            assert snapshot_id == "snapshot-finalize"
            assert project_id == "project-finalize"
            return Snapshot()

    class ExecutionRecords:
        def __init__(self, database):
            self.database = database

        def get_authorization(self, authorization_id):
            from types import SimpleNamespace
            return SimpleNamespace(
                project_id="project-finalize", snapshot_id="snapshot-finalize",
                snapshot_digest_sha256="c" * 64,
            )

        def get_intent(self, intent_id):
            from types import SimpleNamespace
            return SimpleNamespace(
                project_id="project-finalize", snapshot_id="snapshot-finalize",
                approved_snapshot_digest="c" * 64,
                authorization_id="authorization-finalize",
            )

    monkeypatch.setattr(route_a_a12, "DesignStandardStore", PersistedDecisionsWithSnapshot)
    monkeypatch.setattr(route_a_a12, "ExecutionGovernanceStore", ExecutionRecords)

    monkeypatch.setattr(
        "scc_core.quality_director.QualityDirectorStore.require_independent_pass",
        lambda self, **kwargs: {"result": "PASS"},
    )
    result = route_a_a12.finalize_route_a_execution(
        database=database,
        project_id="project-finalize",
        request_id="request-finalize",
        snapshot_id="snapshot-finalize",
        snapshot_digest="c" * 64,
        authorization_id="authorization-finalize",
        intent_id="intent-finalize",
        verification_id=verification_id,
        acceptance_id="acceptance-finalize",
        acceptor_principal=AuthenticatedPrincipal(
            "scc-acceptor", frozenset({"design:accept"}), "trusted-test-issuer"
        ),
    )
    assert result.verification_id == verification_id
    assert result.acceptance_id == "acceptance-finalize"
    assert ledger.get(
        project_id="project-finalize", request_id="request-finalize", phase_id="A11"
    ).state == "ACCEPTED"



def test_a12_phase_evidence_and_ledger_are_idempotent_across_sqlite_reopen(tmp_path):
    import json
    import sqlite3
    from scc_core.design_standard import DesignStandardStore
    from scc_core.route_a_ledger import SQLiteRouteALedger
    from scc_core.store import SQLiteStore

    database = str(tmp_path / "a12-boundary-recovery.sqlite3")
    SQLiteStore(database)  # Initialize canonical projects table before FK-backed stores.
    design = DesignStandardStore(database)
    ledger = SQLiteRouteALedger(database)
    project_id = "project-a12-boundary"
    request_id = "request-a12-boundary"
    snapshot_id = "snapshot-a12-boundary"
    snapshot_manifest = {}
    snapshot_digest = route_a_a12._canonical_digest(snapshot_manifest)
    acceptance_id = "acceptance-a12-boundary"

    with sqlite3.connect(database) as conn:
        conn.execute(
            "INSERT INTO projects(project_id,name,description,status,created_at) VALUES(?,?,?,?,?)",
            (project_id, "A12 boundary recovery", "SQLite recovery fixture", "ACTIVE", "2026-12-28T00:00:00Z"),
        )
        conn.execute(
            "INSERT INTO design_snapshots(snapshot_id,project_id,route,revision,digest,manifest_json,status,created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (snapshot_id, project_id, "A", 1, snapshot_digest, json.dumps(snapshot_manifest), "ACCEPTED", "scc-snapshot-owner", "2026-12-28T00:00:00Z"),
        )
        conn.execute(
            "INSERT INTO design_acceptance(acceptance_id,snapshot_id,snapshot_digest,result,evidence_json,accepted_by,created_at) VALUES(?,?,?,?,?,?,?)",
            (acceptance_id, snapshot_id, snapshot_digest, "ACCEPTED", "{}", "scc-acceptor", "2026-12-28T00:00:00Z"),
        )
        a11_evidence = {
            "request_id": request_id,
            "snapshot_id": snapshot_id,
            "snapshot_digest": snapshot_digest,
            "authorization_id": "authorization-a12-boundary",
        }
        conn.execute(
            "INSERT INTO design_phase_evidence(evidence_id,project_id,route,phase,status,evidence_json,evidence_digest,recorded_by,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (
                "a11-evidence-boundary", project_id, "A", 10, "READY",
                json.dumps(a11_evidence, sort_keys=True, separators=(",", ":")),
                route_a_a12._canonical_digest(a11_evidence), "scc-a11-decider", "2026-12-28T00:00:00Z",
            ),
        )

    # A12's predecessor chain is represented by the real append-only ledger.
    for phase_id in ROUTE_A_PHASE_IDS[:11]:
        ledger._accept_verified(
            project_id=project_id,
            request_id=request_id,
            phase_id=phase_id,
            digest_sha256=(str(ROUTE_A_PHASE_IDS.index(phase_id) % 10) * 64),
            decided_by="scc-phase-decider",
        )

    evidence = {
        "request_id": request_id,
        "snapshot_id": snapshot_id,
        "snapshot_digest": snapshot_digest,
        "acceptance_id": acceptance_id,
    }
    first_evidence_id = design.record_phase(
        project_id=project_id, route="A", phase=11, status="READY",
        evidence=evidence, recorded_by="scc-acceptor",
        a12_governance_finalization=True,
    )

    # Reopen the SQLite-backed store to model restart after the evidence commit.
    reopened_design = DesignStandardStore(database)
    second_evidence_id = reopened_design.record_phase(
        project_id=project_id, route="A", phase=11, status="READY",
        evidence=evidence, recorded_by="scc-acceptor",
        a12_governance_finalization=True,
    )
    assert second_evidence_id == first_evidence_id

    phase_payload = {
        "project_id": project_id,
        "request_id": request_id,
        "phase_id": "A12",
        "snapshot_id": snapshot_id,
        "snapshot_digest": snapshot_digest,
        "authorization_id": "authorization-a12-boundary",
        "intent_id": "intent-a12-boundary",
        "verification_id": "verification-a12-boundary",
        "acceptance_id": acceptance_id,
        "phase_evidence_id": first_evidence_id,
    }
    phase_digest = route_a_a12._canonical_digest(phase_payload)
    first_record = ledger._accept_verified(
        project_id=project_id, request_id=request_id, phase_id="A12",
        digest_sha256=phase_digest, decided_by="scc-acceptor",
    )

    # Reopen the ledger as well; an identical retry must return the immutable row.
    reopened_ledger = SQLiteRouteALedger(database)
    second_record = reopened_ledger._accept_verified(
        project_id=project_id, request_id=request_id, phase_id="A12",
        digest_sha256=phase_digest, decided_by="scc-acceptor",
    )
    assert first_record == second_record
    assert second_record.state == "ACCEPTED"

    with sqlite3.connect(database) as conn:
        evidence_count = conn.execute(
            "SELECT COUNT(*) FROM design_phase_evidence WHERE project_id=? AND route='A' AND phase=11",
            (project_id,),
        ).fetchone()[0]
        ledger_count = conn.execute(
            "SELECT COUNT(*) FROM route_a_phase_records WHERE project_id=? AND request_id=? AND phase_id='A12'",
            (project_id, request_id),
        ).fetchone()[0]
    assert evidence_count == 1
    assert ledger_count == 1


def test_a12_finalization_rejects_acceptor_other_than_persisted_actor(tmp_path, monkeypatch):
    database = str(tmp_path / "scc.sqlite3")
    ledger = SQLiteRouteALedger(database)
    for phase_id in ROUTE_A_PHASE_IDS[:7]:
        ledger._accept_verified(
            project_id="p", request_id="r", phase_id=phase_id,
            digest_sha256="a" * 64, decided_by="scc",
        )
    a11_evidence = {
        "snapshot_id": "s", "snapshot_digest": "c" * 64,
        "authorization_id": "auth", "request_id": "r",
    }
    ledger._accept_verified(
        project_id="p", request_id="r", phase_id="A8",
        digest_sha256=route_a_a12._canonical_digest(a11_evidence), decided_by="scc",
    )
    for phase_id in ("A9", "A10"):
        ledger._accept_verified(
            project_id="p", request_id="r", phase_id=phase_id,
            digest_sha256="a" * 64, decided_by="scc",
        )

    class PersistedDecisions:
        def __init__(self, database):
            self.database = database

        def get_execution_verification(self, *, verification_id):
            return {
                "snapshot_id": "s", "snapshot_digest": "c" * 64,
                "authorization_id": "auth", "intent_id": "intent",
                "verified_by": "verifier",
                "evidence": {"qcid": {
                    "assessment_id": "qcid", "artifact_digest": "b" * 64,
                    "verifier_id": "qcid-reviewer", "artifact_ref": "cayu-evidence:intent"
                }},
            }

        def get_acceptance(self, *, acceptance_id):
            return {
                "snapshot_id": "s", "snapshot_digest": "c" * 64,
                "result": "ACCEPTED", "accepted_by": "another-acceptor",
                "evidence": {},
            }

    class Snapshot:
        route = "A"
        digest = "c" * 64

    class PersistedDecisionsWithSnapshot(PersistedDecisions):
        def get_snapshot(self, *, snapshot_id, project_id):
            return Snapshot()

    class ExecutionRecords:
        def __init__(self, database):
            self.database = database

        def get_authorization(self, authorization_id):
            from types import SimpleNamespace
            return SimpleNamespace(
                project_id="p", snapshot_id="s", snapshot_digest_sha256="c" * 64,
            )

        def get_intent(self, intent_id):
            from types import SimpleNamespace
            return SimpleNamespace(
                project_id="p", snapshot_id="s", approved_snapshot_digest="c" * 64,
                authorization_id="auth",
            )

    monkeypatch.setattr(route_a_a12, "DesignStandardStore", PersistedDecisionsWithSnapshot)
    monkeypatch.setattr(route_a_a12, "ExecutionGovernanceStore", ExecutionRecords)
    with pytest.raises(ConflictError, match="authenticated SCC acceptor"):
        route_a_a12.finalize_route_a_execution(
            database=database, project_id="p", request_id="r",
            snapshot_id="s", snapshot_digest="c" * 64, authorization_id="auth",
            intent_id="intent", verification_id="verification",
            acceptance_id="acceptance",
            acceptor_principal=AuthenticatedPrincipal(
                "scc-acceptor", frozenset({"design:accept"}), "trusted-test-issuer"
            ),
        )


def test_http_acceptance_scope_resolves_from_unique_digest_verified_a11(tmp_path, monkeypatch):
    import json
    import sqlite3
    from types import SimpleNamespace

    database = str(tmp_path / "http-a12.sqlite3")
    a11 = {
        "snapshot_id": "snapshot-http",
        "snapshot_digest": "c" * 64,
        "authorization_id": "authorization-http",
        "request_id": "request-http",
    }
    a11_digest = route_a_a12._canonical_digest(a11)
    with sqlite3.connect(database) as conn:
        conn.execute(
            "CREATE TABLE design_snapshots (snapshot_id TEXT PRIMARY KEY, project_id TEXT, route TEXT, digest TEXT)"
        )
        conn.execute(
            "CREATE TABLE design_phase_evidence (project_id TEXT, route TEXT, phase INTEGER, status TEXT, evidence_json TEXT, evidence_digest TEXT)"
        )
        conn.execute(
            "INSERT INTO design_snapshots VALUES (?, ?, ?, ?)",
            ("snapshot-http", "project-http", "A", "c" * 64),
        )
        conn.execute(
            "INSERT INTO design_phase_evidence VALUES (?, ?, ?, ?, ?, ?)",
            ("project-http", "A", 10, "READY", json.dumps(a11), a11_digest),
        )

    class PersistedAcceptance:
        def __init__(self, database):
            self.database = database

        def get_acceptance(self, *, acceptance_id):
            assert acceptance_id == "acceptance-http"
            return {
                "snapshot_id": "snapshot-http",
                "snapshot_digest": "c" * 64,
                "result": "ACCEPTED",
                "accepted_by": "scc-acceptor",
                "evidence": {
                    "authorization_id": "authorization-http",
                    "intent_id": "intent-http",
                    "verification_id": "verification-http",
                },
            }

    monkeypatch.setattr(route_a_a12, "DesignStandardStore", PersistedAcceptance)
    captured = {}

    def capture_finalizer(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(
            verification_id=kwargs["verification_id"],
            acceptance_id=kwargs["acceptance_id"],
            phase_evidence_id="phase-evidence-http",
            phase_digest_sha256="d" * 64,
        )

    monkeypatch.setattr(route_a_a12, "finalize_route_a_execution", capture_finalizer)
    principal = AuthenticatedPrincipal(
        "scc-acceptor", frozenset({"design:accept"}), "trusted-test-issuer"
    )
    result = route_a_a12.finalize_route_a_acceptance(
        database=database,
        snapshot_id="snapshot-http",
        snapshot_digest="c" * 64,
        acceptance_id="acceptance-http",
        acceptor_principal=principal,
    )
    assert captured["project_id"] == "project-http"
    assert captured["request_id"] == "request-http"
    assert captured["authorization_id"] == "authorization-http"
    assert captured["intent_id"] == "intent-http"
    assert captured["verification_id"] == "verification-http"
    assert result.phase_evidence_id == "phase-evidence-http"


def test_http_acceptance_scope_rejects_tampered_or_ambiguous_a11(tmp_path, monkeypatch):
    import json
    import sqlite3

    database = str(tmp_path / "http-a12-invalid.sqlite3")
    a11 = {
        "snapshot_id": "snapshot-http",
        "snapshot_digest": "c" * 64,
        "authorization_id": "authorization-http",
        "request_id": "request-http",
    }
    with sqlite3.connect(database) as conn:
        conn.execute(
            "CREATE TABLE design_snapshots (snapshot_id TEXT PRIMARY KEY, project_id TEXT, route TEXT, digest TEXT)"
        )
        conn.execute(
            "CREATE TABLE design_phase_evidence (project_id TEXT, route TEXT, phase INTEGER, status TEXT, evidence_json TEXT, evidence_digest TEXT)"
        )
        conn.execute(
            "INSERT INTO design_snapshots VALUES (?, ?, ?, ?)",
            ("snapshot-http", "project-http", "A", "c" * 64),
        )
        conn.execute(
            "INSERT INTO design_phase_evidence VALUES (?, ?, ?, ?, ?, ?)",
            ("project-http", "A", 10, "READY", json.dumps(a11), "0" * 64),
        )

    class PersistedAcceptance:
        def __init__(self, database):
            self.database = database

        def get_acceptance(self, *, acceptance_id):
            return {
                "snapshot_id": "snapshot-http",
                "snapshot_digest": "c" * 64,
                "result": "ACCEPTED",
                "accepted_by": "scc-acceptor",
                "evidence": {
                    "authorization_id": "authorization-http",
                    "intent_id": "intent-http",
                    "verification_id": "verification-http",
                },
            }

    monkeypatch.setattr(route_a_a12, "DesignStandardStore", PersistedAcceptance)
    monkeypatch.setattr(
        route_a_a12, "finalize_route_a_execution",
        lambda **kwargs: pytest.fail("must not finalize from tampered A11"),
    )
    with pytest.raises(ConflictError, match="unique project/request"):
        route_a_a12.finalize_route_a_acceptance(
            database=database,
            snapshot_id="snapshot-http",
            snapshot_digest="c" * 64,
            acceptance_id="acceptance-http",
            acceptor_principal=AuthenticatedPrincipal(
                "scc-acceptor", frozenset({"design:accept"}), "trusted-test-issuer"
            ),
        )


def test_a12_continuity_requires_a11_acceptance_and_is_replayable(tmp_path):
    import json
    from scc_core.design_standard import DesignStandardStore
    from scc_core.store import SQLiteStore

    database = str(tmp_path / "a12-continuity.sqlite3")
    core = SQLiteStore(database)
    project = core.create_project("A12 continuity fixture")
    design = DesignStandardStore(database)
    ledger = SQLiteRouteALedger(database)
    request_id = "request-a12-continuity"

    for phase_id in ROUTE_A_PHASE_IDS[:10]:
        ledger._accept_verified(
            project_id=project.project_id,
            request_id=request_id,
            phase_id=phase_id,
            digest_sha256="a" * 64,
            decided_by="scc",
        )
    acceptance_evidence = {
        "request_id": request_id,
        "snapshot_id": "snapshot-a11",
        "snapshot_digest": "b" * 64,
        "acceptance_id": "acceptance-a11",
    }
    evidence_json = json.dumps(
        acceptance_evidence, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    )
    evidence_digest = route_a_a12._canonical_digest(acceptance_evidence)
    import sqlite3
    with sqlite3.connect(database) as conn:
        conn.execute(
            "INSERT INTO design_phase_evidence "
            "(evidence_id,project_id,route,phase,status,evidence_json,evidence_digest,recorded_by,created_at) "
            "VALUES(?,?, 'A', 10, 'READY', ?, ?, 'acceptor', '2026-12-28T00:00:00+00:00')",
            ("a11-evidence", project.project_id, evidence_json, evidence_digest),
        )
    ledger._accept_verified(
        project_id=project.project_id, request_id=request_id, phase_id="A11",
        digest_sha256=evidence_digest, decided_by="acceptor",
    )

    principal = AuthenticatedPrincipal(
        "continuity-owner", frozenset({"lifecycle:continue"}), "trusted-test-issuer"
    )
    args = dict(
        database=database,
        project_id=project.project_id,
        request_id=request_id,
        continuity_decision="REPLAN",
        evidence_refs=["qcid:accepted", "execution:receipt"],
        actor_principal=principal,
    )
    first = route_a_a12.finalize_route_a_continuity(**args)
    replay = route_a_a12.finalize_route_a_continuity(**args)
    assert replay == first
    record = ledger.get(
        project_id=project.project_id, request_id=request_id, phase_id="A12"
    )
    assert record is not None and record.state == "ACCEPTED"
    assert record.digest_sha256 == first.phase_digest_sha256


def test_a12_continuity_rejects_missing_a11_acceptance(tmp_path):
    principal = AuthenticatedPrincipal(
        "continuity-owner", frozenset({"lifecycle:continue"}), "trusted-test-issuer"
    )
    with pytest.raises(ConflictError, match="requires the accepted A11"):
        route_a_a12.finalize_route_a_continuity(
            database=str(tmp_path / "a12-no-a11.sqlite3"),
            project_id="project-without-a11",
            request_id="request-without-a11",
            continuity_decision="CONTINUE",
            evidence_refs=["evidence:reference"],
            actor_principal=principal,
        )

