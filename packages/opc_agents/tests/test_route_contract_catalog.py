from __future__ import annotations

import pytest

from opc_agents.governance_gate import Principal, SQLiteGovernanceStore
from opc_agents.lifecycle_service import LifecycleGovernanceService
from opc_agents.route_contract_catalog import (
    BindingStatus,
    RouteContractError,
    get_route_contract,
    validate_route_contract_catalog,
    validate_service_conformance,
)


def test_route_contract_catalog_covers_exact_a_b_c_phase_counts() -> None:
    validate_route_contract_catalog()
    assert {route: len(phases) for route, phases in (
        ("A", get_route_contract("A")),
        ("B", get_route_contract("B")),
        ("C", get_route_contract("C")),
    )} == {"A": 12, "B": 7, "C": 12}


def test_route_a_canonical_phases_are_not_silently_equated_to_historical_slots() -> None:
    phases = get_route_contract("A")
    assert phases[0].name == "reception_continuity"
    assert phases[0].binding_status is BindingStatus.CANONICAL_GATE
    assert phases[0].phase_id == "route_a.canonical.a1.v1"
    assert phases[0].implementation_ref == "opc_agents.canonical_route_a_adapter"
    assert all(phase.binding_status is BindingStatus.CANONICAL_GATE for phase in phases[:7])
    assert phases[7].binding_status is BindingStatus.DEDICATED_GATE
    assert phases[7].implementation_ref == "SCC_SNAPSHOT_EXECUTION_AUTHORIZATION"


def test_route_b_catalog_uses_authoritative_deliverables_and_exact_predecessor() -> None:
    phases = get_route_contract("B")
    assert phases[0].required_deliverables
    assert phases[0].preconditions == ("NO_PREDECESSOR",)
    assert phases[1].preconditions == ("B1_EXACT_DOSSIER_AND_SCC_ACCEPTED_REVIEW",)
    assert phases[4].name == "controlled_execution"
    assert "change_register" in phases[4].required_deliverables


def test_route_c_catalog_declares_hybrid_partition_and_late_gates() -> None:
    phases = get_route_contract("C")
    assert "NEW_EXISTING_SHARED" in phases[0].preconditions[0]
    assert "ONE_SCC_DECISION_PER_WORKSTREAM" in phases[5].preconditions
    assert "SNAPSHOT_ID_AND_SHA256_DIGEST" in phases[9].preconditions
    assert "SCC_AUTHORIZATION_AND_DISPATCH_INTENT" in phases[10].preconditions
    assert "EXACT_C11_SNAPSHOT_AUTHORIZATION_AND_INTENT" in phases[11].preconditions


def test_unknown_route_fails_closed() -> None:
    with pytest.raises(RouteContractError, match="A, B or C"):
        get_route_contract("D")


def test_lifecycle_service_conforms_to_route_catalog(tmp_path) -> None:
    principals = {
        "owner": Principal(
            "human:owner", "HUMAN",
            frozenset({"scc.governance.approve", "scc.governance.transition"}),
            frozenset({"PRJ-001"}),
        )
    }
    store = SQLiteGovernanceStore(
        tmp_path / "scc.sqlite3", lambda credential: principals.get(credential)
    )
    service = LifecycleGovernanceService(store)
    validate_service_conformance(service)


def test_service_conformance_rejects_missing_route_stage(tmp_path) -> None:
    principals = {
        "owner": Principal(
            "human:owner", "HUMAN",
            frozenset({"scc.governance.approve", "scc.governance.transition"}),
            frozenset({"PRJ-001"}),
        )
    }
    store = SQLiteGovernanceStore(
        tmp_path / "scc.sqlite3", lambda credential: principals.get(credential)
    )
    service = LifecycleGovernanceService(store, route_b_contracts={})
    with pytest.raises(RouteContractError, match="complete Route B"):
        validate_service_conformance(service)
