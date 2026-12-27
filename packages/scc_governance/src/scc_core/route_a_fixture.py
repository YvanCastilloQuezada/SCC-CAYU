"""Fixture for a canonical Route A (new product) intake.

Creates the minimal persistent records that let a new Route A project exist in
SCC and the persistent Route A ledger. It does not decide phases; it only
seeds the request so the governance service can accept phases later.
"""
from __future__ import annotations

from .project_intake import ProjectIntake, classify_route
from .route_a_ledger import ROUTE_A, SQLiteRouteALedger


def prepare_route_a_intake(
    *,
    database: str,
    project_id: str,
    request_id: str,
    owner: str,
    idea: str,
) -> dict:
    intake = ProjectIntake(
        project_id=project_id,
        request_id=request_id,
        owner=owner,
        idea=idea,
    )
    route = classify_route(intake)
    if route != ROUTE_A:
        raise ValueError(f"prepare_route_a_intake requires ROUTE_A, got {route!r}")
    ledger = SQLiteRouteALedger(database)
    return {
        "project_id": project_id,
        "request_id": request_id,
        "owner": owner,
        "idea": idea,
        "route": route,
        "canonical_phases": ledger.phases if hasattr(ledger, "phases") else tuple(
            f"A{i}" for i in range(1, 13)
        ),
    }
