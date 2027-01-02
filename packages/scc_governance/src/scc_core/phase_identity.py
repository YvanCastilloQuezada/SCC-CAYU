"""Stable semantic identities for SCC lifecycle phases and sequences.

SCC owns canonical lifecycle identity. Other packages consume this module
through their declared dependency on scc-governance; ordinals remain
compatibility metadata and never imply equivalence between generations.
"""
from __future__ import annotations

from dataclasses import dataclass


class PhaseIdentityError(ValueError):
    """Raised when a lifecycle phase/sequence identity is invalid."""


@dataclass(frozen=True)
class PhaseIdentity:
    phase_id: str
    sequence_id: str
    route: str
    stage: int
    generation: str


_CANONICAL_A = {
    1: "reception_continuity",
    2: "research_classification",
    3: "discovery",
    4: "prefeasibility",
    5: "feasibility",
    6: "scc_decision",
    7: "definition_planning",
    8: "snapshot_authorization",
    9: "dispatch_execution",
    10: "results_evidence",
    11: "qcid_acceptance",
    12: "replanning_continuity",
}
_HISTORICAL_A = {
    1: "preliminary_study",
    2: "preinvestment",
    3: "product_blueprint",
    4: "feasibility_dossier",
    5: "stage_delivery_05",
    6: "stage_delivery_06",
    7: "stage_delivery_07",
    8: "stage_delivery_08",
    9: "stage_delivery_09",
    10: "stage_delivery_10",
    11: "legacy_gate_11",
    12: "legacy_gate_12",
}
_ROUTE_LIMITS = {"A": 12, "B": 7, "C": 12}


def canonical_route_a(stage: int) -> PhaseIdentity:
    """Return the explicitly defined canonical Route A phase identity."""
    if isinstance(stage, bool) or not isinstance(stage, int) or stage not in _CANONICAL_A:
        raise PhaseIdentityError("canonical Route A stage must be an integer from 1 to 12")
    return PhaseIdentity(
        phase_id=f"route_a.canonical.a{stage}.v1",
        sequence_id="route_a.canonical.v1",
        route="A",
        stage=stage,
        generation="canonical",
    )


def historical_identity(route: str, stage: int) -> PhaseIdentity:
    """Return a stable identity for an existing ordinal-based contract.

    This mapping preserves legacy semantics. It deliberately does not claim
    equivalence with canonical Route A phases.
    """
    normalized = route.upper() if isinstance(route, str) else ""
    if normalized not in _ROUTE_LIMITS:
        raise PhaseIdentityError("route must be A, B or C")
    limit = _ROUTE_LIMITS[normalized]
    if isinstance(stage, bool) or not isinstance(stage, int) or not 1 <= stage <= limit:
        raise PhaseIdentityError("stage is outside the selected lifecycle route")
    if normalized == "A":
        name = _HISTORICAL_A[stage]
    else:
        name = f"legacy_stage_{stage:02d}"
    return PhaseIdentity(
        phase_id=f"route_{normalized.lower()}.historical.{name}.v1",
        sequence_id=f"route_{normalized.lower()}.historical.v1",
        route=normalized,
        stage=stage,
        generation="historical",
    )


def validate_identity(
    *,
    route: str,
    stage: int,
    phase_id: str,
    sequence_id: str,
    allow_historical: bool = True,
) -> PhaseIdentity:
    """Validate identity as a complete tuple; ordinal-only matches are rejected."""
    normalized = route.upper() if isinstance(route, str) else ""
    if normalized not in _ROUTE_LIMITS:
        raise PhaseIdentityError("route must be A, B or C")
    if not isinstance(phase_id, str) or not phase_id.strip():
        raise PhaseIdentityError("phase_id is required")
    if not isinstance(sequence_id, str) or not sequence_id.strip():
        raise PhaseIdentityError("sequence_id is required")
    if normalized == "A" and phase_id == f"route_a.canonical.a{stage}.v1":
        expected = canonical_route_a(stage)
    elif allow_historical:
        expected = historical_identity(normalized, stage)
    else:
        raise PhaseIdentityError("phase identity is not canonical")
    if (phase_id, sequence_id) != (expected.phase_id, expected.sequence_id):
        raise PhaseIdentityError("phase_id/sequence_id do not match the route and stage contract")
    return expected
