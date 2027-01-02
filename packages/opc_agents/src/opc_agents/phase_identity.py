"""Compatibility exports for the SCC-owned canonical phase identity contract.

The implementation lives in scc_core because SCC owns lifecycle identity.
This module preserves the historical OPC import path without duplicating rules.
"""
from scc_core.phase_identity import (
    PhaseIdentity,
    PhaseIdentityError,
    canonical_route_a,
    historical_identity,
    validate_identity,
)

__all__ = [
    "PhaseIdentity",
    "PhaseIdentityError",
    "canonical_route_a",
    "historical_identity",
    "validate_identity",
]
