from __future__ import annotations

import pytest

from scc_core.phase_zero_baseline import (
    BASELINE,
    BaselineDisposition,
    get_baseline,
    validate_baseline,
)


def test_phase_zero_baseline_covers_p1_to_p10() -> None:
    validate_baseline()
    assert [entry.capability_id for entry in BASELINE] == [
        f"P{number}" for number in range(1, 11)
    ]


def test_p1_reuses_existing_intake_and_does_not_claim_durable_registry() -> None:
    p1 = get_baseline("P1")
    assert any(asset.path.endswith("project_intake.py") for asset in p1.assets)
    assert "not a durable request registry" in p1.phase_zero_finding
    assert any(asset.disposition is BaselineDisposition.EXTEND for asset in p1.assets)


def test_p2_reuses_existing_lifecycle_and_route_contracts() -> None:
    p2 = get_baseline("P2")
    paths = {asset.path for asset in p2.assets}
    assert "packages/opc_agents/src/opc_agents/lifecycle_service.py" in paths
    assert "packages/opc_agents/src/opc_agents/route_b.py" in paths
    assert "packages/opc_agents/src/opc_agents/route_c.py" in paths


def test_p4_keeps_active_recovery_as_a_gap() -> None:
    assert "remains a known gap" in get_baseline("P4").phase_zero_finding


def test_unknown_baseline_capability_fails_closed() -> None:
    with pytest.raises(KeyError, match="unknown baseline capability"):
        get_baseline("P11")

def test_phase_zero_referenced_assets_exist_in_repository() -> None:
    from pathlib import Path

    repository_root = Path(__file__).resolve().parents[3]
    missing = sorted({
        asset.path
        for entry in BASELINE
        for asset in entry.assets
        if not (repository_root / asset.path).exists()
    })
    assert not missing, f"Phase 0 baseline references missing assets: {missing}"
