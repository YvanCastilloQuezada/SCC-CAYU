"""Canonical Route A A1-A7 adapter.

This adapter binds semantic canonical phases to existing domain contracts. It
does not create a lifecycle ledger, persist decisions, authorize execution or
reinterpret historical ordinal slots. SCC remains the only transition and
decision authority.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
import json
from typing import Any

from .phase_identity import canonical_route_a
from .preliminary_study import PreliminaryStudyDossier, verify_preliminary_study
from .project_intake import ProjectIntake, IntakeStatus
from .route_a_prefeasibility import (
    RouteAPrefeasibilityDossier, verify_route_a_prefeasibility_dossier,
)
from .feasibility import FeasibilityDossier, verify_feasibility_dossier
from .product_blueprint import ProductBlueprint


class CanonicalRouteAAdapterError(ValueError):
    """Canonical Route A phase evidence is incomplete or inconsistent."""


@dataclass(frozen=True, slots=True)
class CanonicalRouteAPhaseBinding:
    stage: int
    phase_id: str
    name: str
    source_contract: str
    evidence_type: str
    verifier_ref: str


@dataclass(frozen=True, slots=True)
class CanonicalRouteAEvidence:
    project_id: str
    request_id: str
    stage: int
    phase_id: str
    source_contract: str
    evidence_digest: str
    evidence: Any
    predecessor_evidence_digest: str = ""


_BINDINGS = (
    CanonicalRouteAPhaseBinding(1, "route_a.canonical.a1.v1", "reception_continuity",
        "scc.intake_request.v1", "IntakeRequestRecord", "SQLiteStore.get_intake_request"),
    CanonicalRouteAPhaseBinding(2, "route_a.canonical.a2.v1", "research_classification",
        "opc_agents.project_intake.v1", "ProjectIntake", "build_project_intake"),
    CanonicalRouteAPhaseBinding(3, "route_a.canonical.a3.v1", "discovery",
        "scc.preliminary_study.stage1.v1", "PreliminaryStudyDossier", "verify_preliminary_study"),
    CanonicalRouteAPhaseBinding(4, "route_a.canonical.a4.v1", "prefeasibility",
        "scc.route_a.prefeasibility.enterprise_stage4.v1", "RouteAPrefeasibilityDossier",
        "verify_route_a_prefeasibility_dossier"),
    CanonicalRouteAPhaseBinding(5, "route_a.canonical.a5.v1", "feasibility",
        "scc.feasibility.stage4.v1", "FeasibilityDossier", "verify_feasibility_dossier"),
    CanonicalRouteAPhaseBinding(6, "route_a.canonical.a6.v1", "scc_decision",
        "scc.governance.decision.v1", "HumanSCCDecision", "SCCGovernanceStore.authorize_transition"),
    CanonicalRouteAPhaseBinding(7, "route_a.canonical.a7.v1", "definition_planning",
        "scc.product_blueprint.stage3.v1", "ProductBlueprint", "build_product_blueprint"),
)
_BINDING_BY_STAGE = {item.stage: item for item in _BINDINGS}


def canonical_route_a_bindings() -> tuple[CanonicalRouteAPhaseBinding, ...]:
    """Return immutable canonical A1-A7 bindings."""
    return _BINDINGS


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CanonicalRouteAAdapterError(f"{field} is required")
    return value.strip()


def _validate_digest(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CanonicalRouteAAdapterError(f"{field} must be a 64-character SHA-256 hex digest")
    digest = value.strip().lower()
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise CanonicalRouteAAdapterError(f"{field} must be a 64-character SHA-256 hex digest")
    return digest


def _validate_scope(project_id: Any, request_id: Any) -> tuple[str, str]:
    return _required_text(project_id, "project_id"), _required_text(request_id, "request_id")


def _validate(stage: int, evidence: Any) -> tuple[str, str, str]:
    if stage == 1:
        if not isinstance(evidence, dict):
            raise CanonicalRouteAAdapterError("A1 requires the durable SCC intake request record")
        project_id = evidence.get("project_id") or "UNASSIGNED"
        request_id = _required_text(evidence.get("request_id"), "request_id")
        digest = _validate_digest(evidence.get("payload_digest"), "payload_digest")
        if evidence.get("status") != "RECEIVED" or evidence.get("execution_authorized") is not False:
            raise CanonicalRouteAAdapterError("A1 requires RECEIVED intake with execution_authorized=false")
        return _required_text(project_id, "project_id"), request_id, digest
    if stage == 2:
        if not isinstance(evidence, ProjectIntake) or evidence.status is not IntakeStatus.ROUTE_SELECTED:
            raise CanonicalRouteAAdapterError("A2 requires an unambiguous classified ProjectIntake")
        encoded = json.dumps(asdict(evidence), sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        project_id, request_id = _validate_scope(evidence.project_id, evidence.request_id)
        return project_id, request_id, digest
    if stage == 3:
        if not isinstance(evidence, PreliminaryStudyDossier) or not verify_preliminary_study(evidence):
            raise CanonicalRouteAAdapterError("A3 requires a valid preliminary discovery dossier")
        project_id, request_id = _validate_scope(evidence.project_id, evidence.request_id)
        digest = _validate_digest(evidence.digest_sha256, "digest_sha256")
        return project_id, request_id, digest
    if stage == 4:
        if not isinstance(evidence, RouteAPrefeasibilityDossier) or not verify_route_a_prefeasibility_dossier(evidence):
            raise CanonicalRouteAAdapterError("A4 requires a valid Route A prefeasibility dossier")
        project_id, request_id = _validate_scope(evidence.project_id, evidence.request_id)
        digest = _validate_digest(evidence.digest_sha256, "digest_sha256")
        return project_id, request_id, digest
    if stage == 5:
        if not isinstance(evidence, FeasibilityDossier) or not verify_feasibility_dossier(evidence):
            raise CanonicalRouteAAdapterError("A5 requires a valid feasibility dossier")
        project_id, request_id = _validate_scope(evidence.project_id, evidence.request_id)
        digest = _validate_digest(evidence.digest_sha256, "digest_sha256")
        return project_id, request_id, digest
    if stage == 6:
        if isinstance(evidence, dict):
            get = evidence.get
        else:
            get = lambda key: getattr(evidence, key, None)
        project_id = _required_text(get("project_id"), "project_id")
        request_id = _required_text(get("request_id"), "request_id")
        digest = _validate_digest(get("dossier_digest_sha256"), "dossier_digest_sha256")
        if get("actor_type") != "HUMAN" or get("decision") != "APPROVED":
            raise CanonicalRouteAAdapterError("A6 requires an exact APPROVED human SCC decision")
        _required_text(get("decision_id"), "decision_id")
        return project_id, request_id, digest
    if stage == 7:
        if not isinstance(evidence, ProductBlueprint):
            raise CanonicalRouteAAdapterError("A7 requires a typed ProductBlueprint")
        if evidence.status not in {"READY_FOR_SCC_REVIEW", "ACCEPTED"}:
            raise CanonicalRouteAAdapterError("A7 blueprint is not ready for SCC review")
        if evidence.funding_authorized is not False:
            raise CanonicalRouteAAdapterError("A7 cannot authorize funding or execution")
        project_id, request_id = _validate_scope(evidence.project_id, evidence.request_id)
        digest = _validate_digest(evidence.digest_sha256, "digest_sha256")
        return project_id, request_id, digest
    raise CanonicalRouteAAdapterError("canonical Route A adapter supports A1-A7 only")



def resolve_canonical_route_a_decision(
    governance_store: Any,
    *,
    credential: str,
    decision_id: str,
    project_id: str,
    request_id: str,
    dossier_digest_sha256: str,
) -> CanonicalRouteAEvidence:
    """Resolve A6 from SCC's authoritative decision store, never caller claims.

    SQLiteGovernanceStore.authorize_transition authenticates the human principal,
    verifies the stored decision digest, and matches the exact route/stage/scope.
    The canonical A6 identity is passed explicitly so historical A6 decisions
    cannot be mistaken for this semantic phase.
    """
    if governance_store is None or not callable(
        getattr(governance_store, "authorize_transition", None)
    ):
        raise CanonicalRouteAAdapterError("A6 requires the authoritative SCC governance store")
    try:
        identity = canonical_route_a(6)
        record = governance_store.authorize_transition(
            credential=_required_text(credential, "credential"),
            decision_id=_required_text(decision_id, "decision_id"),
            project_id=_required_text(project_id, "project_id"),
            request_id=_required_text(request_id, "request_id"),
            route="A", stage=6,
            dossier_digest_sha256=_validate_digest(
                dossier_digest_sha256, "dossier_digest_sha256"
            ),
            phase_id=identity.phase_id,
            sequence_id=identity.sequence_id,
        )
    except Exception as exc:
        raise CanonicalRouteAAdapterError(
            f"A6 SCC authoritative decision resolution failed: {exc}"
        ) from exc
    if getattr(record, "actor_type", None) != "HUMAN" or getattr(record, "decision", None) != "APPROVED":
        raise CanonicalRouteAAdapterError("A6 requires an approved human SCC decision")
    return adapt_canonical_route_a_phase(6, record)


def adapt_canonical_route_a_phase(stage: int, evidence: Any) -> CanonicalRouteAEvidence:
    """Validate and bind typed evidence to the semantic canonical phase identity."""
    if isinstance(stage, bool) or not isinstance(stage, int) or stage not in _BINDING_BY_STAGE:
        raise CanonicalRouteAAdapterError("canonical Route A adapter supports stages 1 through 7")
    project_id, request_id, digest = _validate(stage, evidence)
    binding = _BINDING_BY_STAGE[stage]
    identity = canonical_route_a(stage)
    if binding.phase_id != identity.phase_id:
        raise CanonicalRouteAAdapterError("canonical phase binding identity mismatch")
    return CanonicalRouteAEvidence(
        project_id=project_id, request_id=request_id, stage=stage,
        phase_id=identity.phase_id, source_contract=binding.source_contract,
        evidence_digest=digest, evidence=evidence,
    )



def link_canonical_route_a_chain(
    phases: tuple[CanonicalRouteAEvidence, ...],
) -> tuple[CanonicalRouteAEvidence, ...]:
    """Bind each canonical A2-A7 envelope to the exact preceding evidence digest.

    Domain dossiers remain immutable and retain their historical contracts. The
    predecessor link belongs to the canonical lifecycle envelope, avoiding a
    second dossier schema or persistence store.
    """
    if not isinstance(phases, tuple) or len(phases) != 7:
        raise CanonicalRouteAAdapterError("A1-A7 chain requires exactly seven adapted phases")
    if tuple(item.stage for item in phases if isinstance(item, CanonicalRouteAEvidence)) != tuple(range(1, 8)):
        raise CanonicalRouteAAdapterError("A1-A7 chain must be complete and ordered")
    linked = [replace(phases[0], predecessor_evidence_digest="")]
    for item in phases[1:]:
        linked.append(replace(item, predecessor_evidence_digest=linked[-1].evidence_digest))
    return validate_canonical_route_a_chain(tuple(linked))


def validate_canonical_route_a_chain(
    phases: tuple[CanonicalRouteAEvidence, ...],
) -> tuple[CanonicalRouteAEvidence, ...]:
    """Validate ordered scope and exact SHA-256 predecessor continuity A1-A7."""
    if not isinstance(phases, tuple) or len(phases) != 7:
        raise CanonicalRouteAAdapterError("A1-A7 chain requires exactly seven adapted phases")
    if any(not isinstance(item, CanonicalRouteAEvidence) for item in phases):
        raise CanonicalRouteAAdapterError("A1-A7 chain accepts only adapted canonical evidence")
    if tuple(item.stage for item in phases) != tuple(range(1, 8)):
        raise CanonicalRouteAAdapterError("A1-A7 chain must be complete and ordered")
    project_id, request_id = phases[0].project_id, phases[0].request_id
    if project_id == "UNASSIGNED":
        raise CanonicalRouteAAdapterError("A1 project scope must be bound before completing A1-A7")
    for expected_stage, item in enumerate(phases, 1):
        identity = canonical_route_a(expected_stage)
        if (
            item.phase_id != identity.phase_id
            or item.project_id != project_id
            or item.request_id != request_id
            or item.source_contract != _BINDING_BY_STAGE[expected_stage].source_contract
        ):
            raise CanonicalRouteAAdapterError(
                f"A{expected_stage} evidence scope or canonical identity differs from the chain"
            )
        _validate_digest(item.evidence_digest, f"A{expected_stage}.evidence_digest")
        expected_predecessor = "" if expected_stage == 1 else phases[expected_stage - 2].evidence_digest
        if item.predecessor_evidence_digest != expected_predecessor:
            raise CanonicalRouteAAdapterError(
                f"A{expected_stage} predecessor evidence digest does not match A{expected_stage - 1}"
                if expected_stage > 1 else "A1 must not declare a predecessor evidence digest"
            )
    return phases
