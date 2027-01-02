"""Route A canonical-phase governance service.

Thin orchestration over the persistent Route A ledger. It does not re-implement
the historical lifecycle contracts or the human decision ledger.
"""
from __future__ import annotations

from .route_a_ledger import (
    ROUTE_A_PHASE_IDS,
    RouteALedgerError,
    SQLiteRouteALedger,
)


class RouteAGovernanceService:
    def __init__(self, ledger: SQLiteRouteALedger) -> None:
        self._ledger = ledger

    @property
    def phases(self) -> tuple[str, ...]:
        return ROUTE_A_PHASE_IDS

    def accept_phase(
        self,
        *,
        project_id: str,
        request_id: str,
        phase_id: str,
        digest_sha256: str,
        decided_by: str,
    ):
        return self._ledger.accept(
            project_id=project_id,
            request_id=request_id,
            phase_id=phase_id,
            digest_sha256=digest_sha256,
            decided_by=decided_by,
        )

    def accept_design_phase(self, *, project_id: str, request_id: str,
                            phase_id: str, digest_sha256: str, decided_by: str):
        """Accept A1..A10 against exact persisted DesignStandard evidence and independent SCC decision identity."""
        return self._ledger.accept_design_phase(
            project_id=project_id, request_id=request_id, phase_id=phase_id,
            digest_sha256=digest_sha256, decided_by=decided_by,
        )

    def assert_ready_for_execution(self, *, project_id: str, request_id: str) -> None:
        self._ledger.assert_ready_for_execution(project_id=project_id, request_id=request_id)


__all__ = ["RouteAGovernanceService", "RouteALedgerError"]
