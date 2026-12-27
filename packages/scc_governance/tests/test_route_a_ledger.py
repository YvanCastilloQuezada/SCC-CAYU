from __future__ import annotations

import pytest

from scc_core.route_a_ledger import (
    ROUTE_A_PHASE_IDS,
    RouteALedgerError,
    SQLiteRouteALedger,
)


def _digest() -> str:
    return "a" * 64


def test_route_a_phase_sequence_is_enforced(tmp_path):
    ledger = SQLiteRouteALedger(str(tmp_path / "route_a.sqlite3"))
    with pytest.raises(RouteALedgerError, match="requires A1 to be ACCEPTED"):
        ledger.accept(
            project_id="p1",
            request_id="r1",
            phase_id="A2",
            digest_sha256=_digest(),
            decided_by="scc",
        )


def test_route_a_accepts_twelve_canonical_phases_in_order(tmp_path):
    ledger = SQLiteRouteALedger(str(tmp_path / "route_a.sqlite3"))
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


def test_route_a_execution_requires_a1_to_a11_accepted(tmp_path):
    ledger = SQLiteRouteALedger(str(tmp_path / "route_a.sqlite3"))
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


def test_route_a_rejects_unknown_phase(tmp_path):
    ledger = SQLiteRouteALedger(str(tmp_path / "route_a.sqlite3"))
    with pytest.raises(RouteALedgerError, match="Unknown Route A phase"):
        ledger.accept(
            project_id="p1",
            request_id="r1",
            phase_id="A13",
            digest_sha256=_digest(),
            decided_by="scc",
        )
