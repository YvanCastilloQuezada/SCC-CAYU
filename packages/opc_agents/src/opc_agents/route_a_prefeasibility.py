"""Route A A3 / enterprise Stage 4 pref feasibility domain contract.

This is distinct from historical OPC Stage 1-4 contracts. It is an early
viability gate, not full feasibility, an SCC approval, funding, or execution.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, UTC
from enum import Enum
from typing import Any
from collections.abc import Sequence
import hashlib
import json

CONTRACT = "scc.route_a.prefeasibility.enterprise_stage4.v1"
REVIEW_CONTRACT = "scc.route_a.prefeasibility.review.v1"


class PrefeasibilityEvidenceStatus(str, Enum):
    VERIFIED = "VERIFIED"
    DECLARED_UNVERIFIED = "DECLARED_UNVERIFIED"
    ESTIMATE = "ESTIMATE"
    ASSUMPTION = "ASSUMPTION"
    UNKNOWN = "UNKNOWN"


class PrefeasibilityDimensionStatus(str, Enum):
    PLAUSIBLE = "PLAUSIBLE"
    CONDITIONAL = "CONDITIONAL"
    ADVERSE = "ADVERSE"
    NOT_ASSESSED = "NOT_ASSESSED"


class PrefeasibilityRecommendation(str, Enum):
    PROCEED_TO_FEASIBILITY = "PROCEED_TO_FEASIBILITY"
    PROCEED_WITH_CONDITIONS = "PROCEED_WITH_CONDITIONS"
    REFORMULATE = "REFORMULATE"
    STOP = "STOP"


class PrefeasibilityReviewDecision(str, Enum):
    APPROVED = "APPROVED"
    APPROVED_WITH_CONDITIONS = "APPROVED_WITH_CONDITIONS"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    REJECTED = "REJECTED"


DIMENSIONS = ("problem_market", "technical", "regulatory", "operational", "economic")


@dataclass(frozen=True)
class PrefeasibilityEvidence:
    evidence_id: str
    claim: str
    source_ref: str
    source_date: str
    status: PrefeasibilityEvidenceStatus
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True)
class PrefeasibilityDimension:
    status: PrefeasibilityDimensionStatus
    rationale: str
    evidence_ids: tuple[str, ...]
    risks: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()


@dataclass(frozen=True)
class RouteAPrefeasibilityInput:
    project_id: str
    request_id: str
    originating_idea: str
    problem_definition: str
    target_users_or_customers: tuple[str, ...]
    proposed_solution: str
    dimensions: dict[str, PrefeasibilityDimension]
    evidence: tuple[PrefeasibilityEvidence, ...]
    alternatives: tuple[str, ...]
    critical_unknowns: tuple[str, ...]
    reformulation: str = ""
    preliminary_study_digest_sha256: str = ""


@dataclass(frozen=True)
class RouteAPrefeasibilityDossier:
    contract: str
    project_id: str
    request_id: str
    route_phase_id: str
    enterprise_stage: int
    status: str
    originating_idea: str
    problem_definition: str
    target_users_or_customers: list[str]
    proposed_solution: str
    dimensions: dict[str, dict[str, Any]]
    evidence: list[dict[str, Any]]
    alternatives: list[str]
    critical_unknowns: list[str]
    reformulation: str
    preliminary_study_digest_sha256: str
    recommendation: str
    decision_conditions: list[str]
    human_decision_required: bool
    funding_authorized: bool
    created_at: str
    digest_sha256: str


@dataclass(frozen=True)
class RouteAPrefeasibilityReview:
    contract: str
    review_id: str
    project_id: str
    request_id: str
    dossier_digest_sha256: str
    decision: str
    reviewer_ref: str
    comments: list[str]
    conditions: list[str]
    reviewed_at: str
    funding_authorized: bool
    digest_sha256: str


class RouteAPrefeasibilityError(ValueError):
    """Invalid enterprise Stage 4 pref feasibility contract."""


def _required(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RouteAPrefeasibilityError(f"{field} is required")
    return value.strip()


def _strings(values: Any, field: str, *, required: bool = False) -> list[str]:
    if isinstance(values, (str, bytes)) or not isinstance(values, (tuple, list)):
        raise RouteAPrefeasibilityError(f"{field} must be a sequence")
    result = [_required(value, f"{field}[{index}]") for index, value in enumerate(values)]
    if len(result) != len(set(result)):
        raise RouteAPrefeasibilityError(f"{field} contains duplicates")
    if required and not result:
        raise RouteAPrefeasibilityError(f"{field} cannot be empty")
    return result


def _digest(value: dict[str, Any]) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def verify_route_a_prefeasibility_dossier(dossier: RouteAPrefeasibilityDossier) -> bool:
    if not isinstance(dossier, RouteAPrefeasibilityDossier):
        return False
    try:
        body = asdict(dossier)
        expected = body.pop("digest_sha256", None)
        return (
            dossier.contract == CONTRACT
            and dossier.route_phase_id == "A3_PREFACTIBILIDAD"
            and dossier.enterprise_stage == 4
            and dossier.human_decision_required is True
            and dossier.funding_authorized is False
            and isinstance(expected, str)
            and expected == _digest(body)
        )
    except (TypeError, ValueError):
        return False


def build_route_a_prefeasibility_dossier(
    data: RouteAPrefeasibilityInput,
) -> RouteAPrefeasibilityDossier:
    if not isinstance(data, RouteAPrefeasibilityInput):
        raise TypeError("data must be RouteAPrefeasibilityInput")
    project_id = _required(data.project_id, "project_id")
    request_id = _required(data.request_id, "request_id")
    idea = _required(data.originating_idea, "originating_idea")
    problem = _required(data.problem_definition, "problem_definition")
    solution = _required(data.proposed_solution, "proposed_solution")
    targets = _strings(data.target_users_or_customers, "target_users_or_customers", required=True)
    alternatives = _strings(data.alternatives, "alternatives", required=True)
    unknowns = _strings(data.critical_unknowns, "critical_unknowns")

    if not isinstance(data.dimensions, dict) or set(data.dimensions) != set(DIMENSIONS):
        raise RouteAPrefeasibilityError(f"dimensions must contain exactly: {', '.join(DIMENSIONS)}")
    if not isinstance(data.evidence, (tuple, list)):
        raise RouteAPrefeasibilityError("evidence must be a sequence")

    evidence: list[dict[str, Any]] = []
    evidence_ids: set[str] = set()
    for index, item in enumerate(data.evidence):
        if not isinstance(item, PrefeasibilityEvidence):
            raise RouteAPrefeasibilityError(f"evidence[{index}] must be PrefeasibilityEvidence")
        evidence_id = _required(item.evidence_id, "evidence_id")
        if evidence_id in evidence_ids:
            raise RouteAPrefeasibilityError(f"duplicate evidence_id: {evidence_id}")
        evidence_ids.add(evidence_id)
        if not isinstance(item.status, PrefeasibilityEvidenceStatus):
            raise RouteAPrefeasibilityError(f"{evidence_id}.status is invalid")
        evidence.append({
            "evidence_id": evidence_id,
            "claim": _required(item.claim, f"{evidence_id}.claim"),
            "source_ref": _required(item.source_ref, f"{evidence_id}.source_ref"),
            "source_date": _required(item.source_date, f"{evidence_id}.source_date"),
            "status": item.status.value,
            "limitations": _strings(item.limitations, f"{evidence_id}.limitations"),
        })

    dimensions: dict[str, dict[str, Any]] = {}
    conditions: list[str] = []
    adverse = False
    reformulate = False
    for name in DIMENSIONS:
        item = data.dimensions[name]
        if not isinstance(item, PrefeasibilityDimension):
            raise RouteAPrefeasibilityError(f"{name} must be PrefeasibilityDimension")
        if not isinstance(item.status, PrefeasibilityDimensionStatus):
            raise RouteAPrefeasibilityError(f"{name}.status is invalid")
        ids = _strings(item.evidence_ids, f"{name}.evidence_ids")
        if set(ids) - evidence_ids:
            raise RouteAPrefeasibilityError(f"{name} references unknown evidence")
        if item.status == PrefeasibilityDimensionStatus.PLAUSIBLE and not ids:
            raise RouteAPrefeasibilityError(f"{name} PLAUSIBLE requires evidence references")
        if item.status == PrefeasibilityDimensionStatus.ADVERSE:
            adverse = True
        if item.status in {PrefeasibilityDimensionStatus.CONDITIONAL, PrefeasibilityDimensionStatus.NOT_ASSESSED}:
            conditions.append(f"{name} is {item.status.value}")
        risks = _strings(item.risks, f"{name}.risks")
        assumptions = _strings(item.assumptions, f"{name}.assumptions")
        dimensions[name] = {
            "status": item.status.value,
            "rationale": _required(item.rationale, f"{name}.rationale"),
            "evidence_ids": ids,
            "risks": risks,
            "assumptions": assumptions,
        }

    if not evidence:
        conditions.append("No evidence records supplied")
    if any(item["status"] != "VERIFIED" for item in evidence):
        conditions.append("Some evidence is estimated, assumed, unknown or unverified")
    if unknowns:
        conditions.append("Critical unknowns remain")
    reformulation = data.reformulation.strip() if isinstance(data.reformulation, str) else ""
    if adverse:
        recommendation = PrefeasibilityRecommendation.STOP
    elif reformulation:
        recommendation = PrefeasibilityRecommendation.REFORMULATE
    elif conditions:
        recommendation = PrefeasibilityRecommendation.PROCEED_WITH_CONDITIONS
    else:
        recommendation = PrefeasibilityRecommendation.PROCEED_TO_FEASIBILITY

    body = {
        "contract": CONTRACT,
        "project_id": project_id,
        "request_id": request_id,
        "route_phase_id": "A3_PREFACTIBILIDAD",
        "enterprise_stage": 4,
        "status": "READY_FOR_SCC_REVIEW",
        "originating_idea": idea,
        "problem_definition": problem,
        "target_users_or_customers": targets,
        "proposed_solution": solution,
        "dimensions": dimensions,
        "evidence": evidence,
        "alternatives": alternatives,
        "critical_unknowns": unknowns,
        "reformulation": reformulation,
        "preliminary_study_digest_sha256": data.preliminary_study_digest_sha256.strip(),
        "recommendation": recommendation.value,
        "decision_conditions": conditions,
        "human_decision_required": True,
        "funding_authorized": False,
        "created_at": datetime.now(UTC).isoformat(),
    }
    return RouteAPrefeasibilityDossier(**body, digest_sha256=_digest(body))


def record_route_a_prefeasibility_review(
    dossier: RouteAPrefeasibilityDossier, *, review_id: str,
    decision: PrefeasibilityReviewDecision, reviewer_ref: str,
    reviewed_digest_sha256: str, comments: Sequence[str] = (),
    conditions: Sequence[str] = (),
) -> RouteAPrefeasibilityReview:
    if not verify_route_a_prefeasibility_dossier(dossier):
        raise RouteAPrefeasibilityError("prefeasibility dossier digest is invalid")
    if not isinstance(decision, PrefeasibilityReviewDecision):
        raise RouteAPrefeasibilityError("decision must use PrefeasibilityReviewDecision")
    if _required(reviewed_digest_sha256, "reviewed_digest_sha256") != dossier.digest_sha256:
        raise RouteAPrefeasibilityError("review is not bound to the exact dossier digest")
    normalized_comments = _strings(comments, "comments")
    normalized_conditions = _strings(conditions, "conditions")
    if decision in {PrefeasibilityReviewDecision.APPROVED, PrefeasibilityReviewDecision.APPROVED_WITH_CONDITIONS}:
        if dossier.recommendation not in {
            PrefeasibilityRecommendation.PROCEED_TO_FEASIBILITY.value,
            PrefeasibilityRecommendation.PROCEED_WITH_CONDITIONS.value,
        }:
            raise RouteAPrefeasibilityError("only a proceed recommendation can be approved")
    if decision == PrefeasibilityReviewDecision.APPROVED_WITH_CONDITIONS and not normalized_conditions:
        raise RouteAPrefeasibilityError("conditional approval requires explicit conditions")
    if decision != PrefeasibilityReviewDecision.APPROVED_WITH_CONDITIONS and normalized_conditions:
        raise RouteAPrefeasibilityError("conditions require APPROVED_WITH_CONDITIONS")
    if decision == PrefeasibilityReviewDecision.REJECTED and not normalized_comments:
        raise RouteAPrefeasibilityError("rejection requires a reason")
    body = {
        "contract": REVIEW_CONTRACT,
        "review_id": _required(review_id, "review_id"),
        "project_id": dossier.project_id,
        "request_id": dossier.request_id,
        "dossier_digest_sha256": dossier.digest_sha256,
        "decision": decision.value,
        "reviewer_ref": _required(reviewer_ref, "reviewer_ref"),
        "comments": normalized_comments,
        "conditions": normalized_conditions,
        "reviewed_at": datetime.now(UTC).isoformat(),
        "funding_authorized": False,
    }
    return RouteAPrefeasibilityReview(**body, digest_sha256=_digest(body))


def verify_route_a_prefeasibility_review(
    review: RouteAPrefeasibilityReview, dossier: RouteAPrefeasibilityDossier,
) -> bool:
    if not isinstance(review, RouteAPrefeasibilityReview) or not verify_route_a_prefeasibility_dossier(dossier):
        return False
    try:
        body = asdict(review)
        expected = body.pop("digest_sha256", None)
        return (
            review.contract == REVIEW_CONTRACT
            and review.project_id == dossier.project_id
            and review.request_id == dossier.request_id
            and review.dossier_digest_sha256 == dossier.digest_sha256
            and review.funding_authorized is False
            and isinstance(expected, str)
            and expected == _digest(body)
        )
    except (TypeError, ValueError):
        return False
