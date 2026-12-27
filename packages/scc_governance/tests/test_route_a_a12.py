from __future__ import annotations

import pytest

from scc_core import route_a_a12
from scc_core.errors import ConflictError
from scc_core.route_a_ledger import ROUTE_A_PHASE_IDS, SQLiteRouteALedger


class FakeDesignStandardStore:
    def __init__(self, database):
        self.database = database

    def verify_execution(self, **kwargs):
        assert kwargs["snapshot_id"] == "snapshot-1"
        assert kwargs["authorization_id"] == "authorization-1"
        assert kwargs["intent_id"] == "intent-1"
        return "verification-1"

    def accept(self, **kwargs):
        assert kwargs["result"] == "ACCEPTED"
        assert kwargs["evidence"]["verification_id"] == "verification-1"
        assert kwargs["accepted_by"] == "scc-acceptor"
        return "acceptance-1"

    def record_phase(self, **kwargs):
        assert kwargs["phase"] == 11
        assert kwargs["status"] == "READY"
        assert kwargs["evidence"]["acceptance_id"] == "acceptance-1"
        return "phase-evidence-1"


def test_a12_coordinator_is_replayable_and_does_not_reauthorize_or_dispatch(tmp_path, monkeypatch):
    database = str(tmp_path / "scc.sqlite3")
    ledger = SQLiteRouteALedger(database)
    for phase_id in ROUTE_A_PHASE_IDS[:11]:
        ledger.accept(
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
        verification_evidence=evidence, verified_by="execution-verifier",
        accepted_by="scc-acceptor",
    )
    first = route_a_a12.accept_route_a_execution(**args)
    replay = route_a_a12.accept_route_a_execution(**args)
    assert replay == first
    a12 = ledger.get(project_id="project-1", request_id="request-1", phase_id="A12")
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
            verified_by="same", accepted_by="same",
        )