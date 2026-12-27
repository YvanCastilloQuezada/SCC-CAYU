from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from scc_core.route_a_ledger import (
    ROUTE_A_PHASE_IDS,
    RouteALedgerError,
    SQLiteRouteALedger,
)

# Ruta real dentro del repo. No usar /tmp ni tmp_path.
REAL_DB = Path(__file__).resolve().parents[1] / "data" / "route_a_ledger_test.sqlite3"


def _digest() -> str:
    return "a" * 64


def _clean_db() -> None:
    REAL_DB.parent.mkdir(parents=True, exist_ok=True)
    if REAL_DB.exists():
        REAL_DB.unlink()


@pytest.fixture(autouse=True)
def _real_db_per_test():
    _clean_db()
    yield
    _clean_db()


def test_route_a_phase_sequence_is_enforced():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    with pytest.raises(RouteALedgerError, match="requires A1 to be ACCEPTED"):
        ledger.accept(
            project_id="p1",
            request_id="r1",
            phase_id="A2",
            digest_sha256=_digest(),
            decided_by="scc",
        )


def test_route_a_accepts_twelve_canonical_phases_in_order():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    for phase in ROUTE_A_PHASE_IDS:
        ledger.accept(
            project_id="p1",
            request_id="r1",
            phase_id=phase,
            digest_sha256=_digest(),
            decided_by="scc",
        )
    records = ledger.list_for_request(project_id="p1", request_id="r1")
    assert [record.phase_id for record in records] == list(ROUTE_A_PHASE_IDS)
    assert all(record.state == "ACCEPTED" for record in records)


def test_route_a_execution_requires_a1_to_a11_accepted():
    ledger = SQLiteRouteALedger(str(REAL_DB))
    for phase in ROUTE_A_PHASE_IDS[:10]:
        ledger.accept(
            project_id="p1",
            request_id="r1",
            phase_id=phase,
            digest_sha256=_digest(),
            decided_by="scc",
        )
    with pytest.raises(RouteALedgerError, match="missing: A11"):
        ledger.assert_ready_for_execution(project_id="p1", request_id="r1")
    ledger.accept(
        project_id="p1",
        request_id="r1",
        phase_id="A11",
        digest_sha256=_digest(),
        decided_by="scc",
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
    first = ledger.accept(
        project_id="p1", request_id="r1", phase_id="A1",
        digest_sha256=_digest(), decided_by="scc",
    )
    replay = ledger.accept(
        project_id="p1", request_id="r1", phase_id="A1",
        digest_sha256=_digest(), decided_by="scc",
    )
    assert replay == first
    with pytest.raises(RouteALedgerError, match="immutable decision"):
        ledger.accept(
            project_id="p1", request_id="r1", phase_id="A1",
            digest_sha256="b" * 64, decided_by="scc",
        )



@pytest.mark.parametrize("bad_digest", ["A" * 64, "g" * 64, "a" * 63, "a" * 65, ""])
def test_route_a_rejects_noncanonical_phase_digest(bad_digest):
    ledger = SQLiteRouteALedger(str(REAL_DB))
    with pytest.raises(RouteALedgerError, match="lowercase SHA-256"):
        ledger.accept(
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
        "project_id": "p1", "request_id": "r1", "phase_id": "A1",
        "digest_sha256": _digest(), "decided_by": "scc",
    }
    args[field] = value
    with pytest.raises(RouteALedgerError, match=f"{field} must be a non-empty string"):
        ledger.accept(**args)



def test_route_a_concurrent_exact_replays_serialize_to_one_immutable_record():
    from concurrent.futures import ThreadPoolExecutor

    ledger = SQLiteRouteALedger(str(REAL_DB))
    ledger.accept(
        project_id="p-concurrent", request_id="r-concurrent", phase_id="A1",
        digest_sha256=_digest(), decided_by="scc",
    )

    def accept_a2():
        return ledger.accept(
            project_id="p-concurrent", request_id="r-concurrent", phase_id="A2",
            digest_sha256="b" * 64, decided_by="scc",
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: accept_a2(), range(16)))

    assert len({record.decided_at for record in results}) == 1
    assert all(record.phase_id == "A2" for record in results)
    assert len(ledger.list_for_request(
        project_id="p-concurrent", request_id="r-concurrent"
    )) == 2
