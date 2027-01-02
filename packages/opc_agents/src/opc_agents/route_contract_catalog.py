"""Versioned conformance catalogue for canonical SCC lifecycle routes A/B/C.

The catalogue deliberately distinguishes canonical Route A phase identities from
historical ordinal dossier contracts. An equal stage number is not proof of
semantic equivalence. Route B/C phase definitions are imported from their
authoritative domain contracts.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any
from collections.abc import Mapping

from .phase_identity import canonical_route_a, historical_identity
from .route_b import STAGE_DEFINITIONS as ROUTE_B_STAGES
from .route_c import STAGE_DEFINITIONS as ROUTE_C_STAGES


class RouteContractError(ValueError):
    """Lifecycle route catalogue or implementation conformance failure."""


class BindingStatus(StrEnum):
    CANONICAL_GATE = "CANONICAL_GATE"
    HISTORICAL_DOMAIN_CONTRACT = "HISTORICAL_DOMAIN_CONTRACT"
    DEDICATED_GATE = "DEDICATED_GATE"
    UNRECONCILED = "UNRECONCILED"


@dataclass(frozen=True, slots=True)
class PhaseContractSpec:
    route: str
    stage: int
    phase_id: str
    sequence_id: str
    name: str
    title: str
    required_deliverables: tuple[str, ...]
    preconditions: tuple[str, ...]
    required_evidence: tuple[str, ...]
    accepted_decisions: tuple[str, ...]
    output: str
    binding_status: BindingStatus
    implementation_ref: str


_ROUTE_A_CANONICAL = (
    ("reception_continuity", "Recepción y continuidad"),
    ("research_classification", "Investigación y clasificación"),
    ("discovery", "Discovery"),
    ("prefeasibility", "Prefactibilidad"),
    ("feasibility", "Factibilidad"),
    ("scc_decision", "Decisión SCC"),
    ("definition_planning", "Definición y planificación"),
    ("snapshot_authorization", "Snapshot y autorización"),
    ("dispatch_execution", "Dispatch y ejecución"),
    ("results_evidence", "Resultados y evidencia"),
    ("qcid_acceptance", "QCID y aceptación"),
    ("replanning_continuity", "Replanificación y continuidad"),
)

_A_GATE_TYPES = {
    8: ("SCC_SNAPSHOT_EXECUTION_AUTHORIZATION", "SCC Snapshot + digest + autorización exacta"),
    9: ("CAYU_DISPATCH_EXECUTION", "CAYU dispatch + execution receipt"),
    10: ("CAYU_RESULTS_EVIDENCE", "Resultados CAYU + evidencia durable"),
    11: ("INDEPENDENT_QCID_ACCEPTANCE", "Verificación QCID independiente + aceptación SCC"),
    12: ("REPLANNING_CONTINUITY", "Nueva línea de continuidad y replanificación"),
}


def _route_a_specs() -> tuple[PhaseContractSpec, ...]:
    result = []
    for stage, (name, title) in enumerate(_ROUTE_A_CANONICAL, 1):
        identity = canonical_route_a(stage)
        if stage <= 7:
            # Canonical semantic adapter binds existing domain validators without
            # reassigning historical ordinal slots or creating a second ledger.
            from .canonical_route_a_adapter import canonical_route_a_bindings
            binding = canonical_route_a_bindings()[stage - 1]
            result.append(PhaseContractSpec(
                "A", stage, identity.phase_id, identity.sequence_id, name, title,
                (binding.evidence_type,),
                ("PREVIOUS_CANONICAL_PHASE_ACCEPTED" if stage > 1 else "INTAKE_REQUEST_RECEIVED",),
                ("DIGEST_BOUND_DOMAIN_EVIDENCE",), ("SCC_APPROVED",),
                "Canonical typed evidence bound to semantic phase identity",
                BindingStatus.CANONICAL_GATE, "opc_agents.canonical_route_a_adapter",
            ))
        else:
            gate_kind, output = _A_GATE_TYPES[stage]
            result.append(PhaseContractSpec(
                "A", stage, identity.phase_id, identity.sequence_id, name, title,
                (), ("A7_DEFINITION_AND_PLANNING_ACCEPTED",) if stage == 8 else
                    (f"A{stage-1}_GATE_ACCEPTED",),
                ("EXACT_SNAPSHOT_DIGEST", "SCC_DECISION_REFERENCE"),
                ("SCC_APPROVED",), output, BindingStatus.DEDICATED_GATE, gate_kind,
            ))
    return tuple(result)


def _route_b_specs() -> tuple[PhaseContractSpec, ...]:
    result = []
    for stage, definition in sorted(ROUTE_B_STAGES.items()):
        identity = historical_identity("B", stage)
        result.append(PhaseContractSpec(
            "B", stage, identity.phase_id, identity.sequence_id,
            definition["name"], definition["title"],
            tuple(definition["deliverables"]),
            ("NO_PREDECESSOR" if stage == 1 else f"B{stage-1}_EXACT_DOSSIER_AND_SCC_ACCEPTED_REVIEW",),
            ("EVIDENCE_REGISTER", "EVIDENCE_PER_REQUIRED_DELIVERABLE"),
            ("ACCEPTED",), "Digest-bound Route B dossier and review",
            BindingStatus.HISTORICAL_DOMAIN_CONTRACT, "opc_agents.route_b",
        ))
    return tuple(result)


def _route_c_specs() -> tuple[PhaseContractSpec, ...]:
    result = []
    for stage, definition in sorted(ROUTE_C_STAGES.items()):
        identity = historical_identity("C", stage)
        preconditions = (
            ("NO_PREDECESSOR_AND_COMPLETE_NEW_EXISTING_SHARED_PARTITION",)
            if stage == 1 else (f"C{stage-1}_EXACT_DOSSIER_AND_SCC_ACCEPTED_REVIEW",)
        )
        if stage == 6:
            preconditions += ("ONE_SCC_DECISION_PER_WORKSTREAM",)
        if stage == 10:
            preconditions += ("SNAPSHOT_ID_AND_SHA256_DIGEST",)
        if stage == 11:
            preconditions += ("EXACT_C10_SNAPSHOT", "SCC_AUTHORIZATION_AND_DISPATCH_INTENT",
                              "AUTHORIZED_WORKSTREAMS_EQUAL_APPROVED_WORKSTREAMS")
        if stage == 12:
            preconditions += ("EXACT_C11_SNAPSHOT_AUTHORIZATION_AND_INTENT",)
        result.append(PhaseContractSpec(
            "C", stage, identity.phase_id, identity.sequence_id,
            definition["name"], definition["name"].replace("_", " ").title(),
            tuple(definition["deliverables"]), preconditions,
            ("EVIDENCE_PER_REQUIRED_DELIVERABLE",),
            ("ACCEPTED",), "Digest-bound integrated Route C dossier and review",
            BindingStatus.HISTORICAL_DOMAIN_CONTRACT, "opc_agents.route_c",
        ))
    return tuple(result)


ROUTE_CONTRACTS: Mapping[str, tuple[PhaseContractSpec, ...]] = {
    "A": _route_a_specs(),
    "B": _route_b_specs(),
    "C": _route_c_specs(),
}


def get_route_contract(route: str) -> tuple[PhaseContractSpec, ...]:
    normalized = route.strip().upper() if isinstance(route, str) else ""
    try:
        return ROUTE_CONTRACTS[normalized]
    except KeyError as exc:
        raise RouteContractError("route must be A, B or C") from exc


def validate_route_contract_catalog() -> None:
    if tuple(ROUTE_CONTRACTS) != ("A", "B", "C"):
        raise RouteContractError("catalogue must define routes A, B and C")
    expected_counts = {"A": 12, "B": 7, "C": 12}
    for route, expected in expected_counts.items():
        phases = ROUTE_CONTRACTS[route]
        if len(phases) != expected or tuple(item.stage for item in phases) != tuple(range(1, expected + 1)):
            raise RouteContractError(f"Route {route} must define stages 1 through {expected}")
        if len({item.phase_id for item in phases}) != expected:
            raise RouteContractError(f"Route {route} contains duplicate phase identities")
        for phase in phases:
            if not phase.name or not phase.title or not phase.preconditions:
                raise RouteContractError(f"Route {route} stage {phase.stage} has incomplete contract metadata")
            if not phase.accepted_decisions or not phase.output:
                raise RouteContractError(f"Route {route} stage {phase.stage} lacks decision/output metadata")


def validate_service_conformance(service: Any) -> None:
    """Verify runtime lifecycle slots and dedicated A gates against this catalogue."""
    validate_route_contract_catalog()
    expected = {"A": 12, "B": 7, "C": 12}
    for route, count in expected.items():
        contracts = getattr(service, f"route_{route.lower()}_contracts", None)
        if not isinstance(contracts, Mapping) or set(contracts) != set(range(1, count + 1)):
            raise RouteContractError(f"Lifecycle service does not expose complete Route {route} contracts")
    gate_expectations = {
        8: "SCC_SNAPSHOT_EXECUTION_AUTHORIZATION",
        9: "CAYU_DISPATCH_EXECUTION",
        10: "CAYU_RESULTS_EVIDENCE",
        11: "INDEPENDENT_QCID_ACCEPTANCE",
        12: "REPLANNING_CONTINUITY",
    }
    for stage, expected_gate in gate_expectations.items():
        actual = service.route_a_contracts[stage].gate_kind
        if actual != expected_gate:
            raise RouteContractError(f"Route A A{stage} must use {expected_gate}")
    if service.route_c_contracts is None:
        raise RouteContractError("Route C must have twelve explicit contracts")
    for route in ("B", "C"):
        phases = ROUTE_CONTRACTS[route]
        for phase in phases:
            contract = getattr(service, f"route_{route.lower()}_contracts")[phase.stage]
            if contract.gate_kind != "DOSSIER_REVIEW":
                raise RouteContractError(
                    f"Route {route} stage {phase.stage} must use its dossier/review contract"
                )
