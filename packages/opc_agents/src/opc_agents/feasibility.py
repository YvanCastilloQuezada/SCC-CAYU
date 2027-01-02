"""Stage 4 feasibility assessment contract; SCC retains the decision authority."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, UTC
from enum import Enum
from typing import Any
from collections.abc import Mapping, Sequence
import hashlib
import json
import math

from .product_blueprint import (
    ProductBlueprint, BlueprintReview, ReviewDecision,
    verify_product_blueprint, verify_blueprint_review,
)

CONTRACT = "scc.feasibility.stage4.v1"
DIMENSIONS = ("commercial", "technical", "legal", "financial", "operational")


class FeasibilityGate(str, Enum):
    VALIDATED = "VALIDATED"
    CONDITIONAL = "CONDITIONAL"
    FAILED = "FAILED"
    NOT_ASSESSED = "NOT_ASSESSED"


class FeasibilityStatus(str, Enum):
    FEASIBLE_FOR_SCC_REVIEW = "FEASIBLE_FOR_SCC_REVIEW"
    CONDITIONAL = "CONDITIONAL"
    NOT_FEASIBLE = "NOT_FEASIBLE"


@dataclass(frozen=True)
class FeasibilityFinding:
    finding_id: str
    statement: str
    severity: str
    evidence_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class DimensionAssessment:
    status: FeasibilityGate
    method: str
    findings: tuple[FeasibilityFinding, ...]
    assumptions: tuple[str, ...] = ()
    risks: tuple[str, ...] = ()
    mitigations: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class FeasibilityAlternative:
    alternative_id: str
    description: str
    estimated_cost: float
    cost_currency: str
    estimated_duration_days: int
    advantages: tuple[str, ...]
    disadvantages: tuple[str, ...]


@dataclass(frozen=True)
class SensitivityCase:
    variable: str
    baseline: float
    downside: float
    upside: float
    unit: str
    impact_summary: str


@dataclass(frozen=True)
class FinancialIndicator:
    name: str
    value: float
    unit: str
    interpretation: str


@dataclass(frozen=True)
class FeasibilityInput:
    project_id: str
    request_id: str
    blueprint: ProductBlueprint
    stage3_review: BlueprintReview
    selected_alternative_id: str
    alternatives: tuple[FeasibilityAlternative, ...]
    assessments: Mapping[str, DimensionAssessment]
    sensitivities: tuple[SensitivityCase, ...]
    financial_indicators: tuple[FinancialIndicator, ...]
    implementation_constraints: tuple[str, ...]
    unresolved_questions: tuple[str, ...]
    evidence_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class FeasibilityDossier:
    contract: str
    project_id: str
    request_id: str
    stage: int
    stage_name: str
    status: str
    blueprint_digest_sha256: str
    selected_alternative_id: str
    alternatives: list[dict[str, Any]]
    assessments: dict[str, dict[str, Any]]
    sensitivities: list[dict[str, Any]]
    financial_indicators: list[dict[str, Any]]
    implementation_constraints: list[str]
    unresolved_questions: list[str]
    evidence_refs: list[str]
    decision_conditions: list[str]
    human_decision_required: bool
    funding_authorized: bool
    created_at: str
    digest_sha256: str


class FeasibilityValidationError(ValueError):
    """Raised when the Stage 4 feasibility dossier is structurally invalid."""


def _required(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FeasibilityValidationError(f"{name} is required")
    return value.strip()


def _sequence(value: Any, name: str) -> Sequence[Any]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, (list, tuple)):
        raise FeasibilityValidationError(f"{name} must be a list or tuple")
    return value


def _strings(value: Sequence[str], name: str) -> list[str]:
    result = [_required(item, f"{name}[{i}]") for i, item in enumerate(_sequence(value, name))]
    if len(result) != len(set(result)):
        raise FeasibilityValidationError(f"{name} contains duplicates")
    return result


def _number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise FeasibilityValidationError(f"{name} must be a finite number")
    return float(value)


def _digest(payload: Mapping[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def build_feasibility_dossier(data: FeasibilityInput) -> FeasibilityDossier:
    if not isinstance(data, FeasibilityInput):
        raise TypeError("data must be FeasibilityInput")
    project_id = _required(data.project_id, "project_id")
    request_id = _required(data.request_id, "request_id")
    if not verify_product_blueprint(data.blueprint):
        raise FeasibilityValidationError("a valid Stage 3 blueprint is required")
    if not verify_blueprint_review(data.stage3_review, data.blueprint):
        raise FeasibilityValidationError("a valid SCC review for this Stage 3 blueprint is required")
    if data.stage3_review.decision != ReviewDecision.ACCEPTED.value:
        raise FeasibilityValidationError("Stage 3 must be explicitly accepted by SCC before Stage 4")
    if data.blueprint.project_id != project_id or data.blueprint.request_id != request_id:
        raise FeasibilityValidationError("Stage 3 blueprint project/request identifiers do not match")
    blueprint_digest = data.blueprint.digest_sha256

    alternatives_in = _sequence(data.alternatives, "alternatives")
    if not alternatives_in:
        raise FeasibilityValidationError("at least one alternative is required")
    alternatives: list[dict[str, Any]] = []
    alternative_ids: set[str] = set()
    for index, item in enumerate(alternatives_in):
        if not isinstance(item, FeasibilityAlternative):
            raise FeasibilityValidationError(f"alternatives[{index}] must be FeasibilityAlternative")
        aid = _required(item.alternative_id, "alternative_id")
        if aid in alternative_ids:
            raise FeasibilityValidationError(f"duplicate alternative_id: {aid}")
        alternative_ids.add(aid)
        cost = _number(item.estimated_cost, f"{aid}.estimated_cost")
        if cost < 0:
            raise FeasibilityValidationError(f"{aid}.estimated_cost cannot be negative")
        if isinstance(item.estimated_duration_days, bool) or not isinstance(item.estimated_duration_days, int) or item.estimated_duration_days <= 0:
            raise FeasibilityValidationError(f"{aid}.estimated_duration_days must be a positive integer")
        alternatives.append({
            "alternative_id": aid,
            "description": _required(item.description, f"{aid}.description"),
            "estimated_cost": cost,
            "cost_currency": _required(item.cost_currency, f"{aid}.cost_currency").upper(),
            "estimated_duration_days": item.estimated_duration_days,
            "advantages": _strings(item.advantages, f"{aid}.advantages"),
            "disadvantages": _strings(item.disadvantages, f"{aid}.disadvantages"),
        })
    selected_id = _required(data.selected_alternative_id, "selected_alternative_id")
    if selected_id not in alternative_ids:
        raise FeasibilityValidationError("selected_alternative_id does not exist")

    if not isinstance(data.assessments, Mapping):
        raise FeasibilityValidationError("assessments must be a mapping")
    if set(data.assessments) != set(DIMENSIONS):
        raise FeasibilityValidationError(f"assessments must contain exactly: {', '.join(DIMENSIONS)}")
    assessments: dict[str, dict[str, Any]] = {}
    conditions: list[str] = []
    for dimension in DIMENSIONS:
        item = data.assessments[dimension]
        if not isinstance(item, DimensionAssessment):
            raise FeasibilityValidationError(f"{dimension} must be DimensionAssessment")
        if not isinstance(item.status, FeasibilityGate):
            raise FeasibilityValidationError(f"{dimension}.status must use FeasibilityGate")
        findings = []
        finding_ids: set[str] = set()
        for index, finding in enumerate(_sequence(item.findings, f"{dimension}.findings")):
            if not isinstance(finding, FeasibilityFinding):
                raise FeasibilityValidationError(f"{dimension}.findings[{index}] must be FeasibilityFinding")
            fid = _required(finding.finding_id, "finding_id")
            if fid in finding_ids:
                raise FeasibilityValidationError(f"duplicate finding_id in {dimension}: {fid}")
            finding_ids.add(fid)
            severity = _required(finding.severity, f"{fid}.severity").upper()
            if severity not in {"CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"}:
                raise FeasibilityValidationError(f"{fid}.severity is invalid")
            findings.append({
                "finding_id": fid,
                "statement": _required(finding.statement, f"{fid}.statement"),
                "severity": severity,
                "evidence_refs": _strings(finding.evidence_refs, f"{fid}.evidence_refs"),
            })
        if item.status != FeasibilityGate.VALIDATED:
            conditions.append(f"{dimension.upper()} feasibility is {item.status.value}")
        assessments[dimension] = {
            "status": item.status.value,
            "method": _required(item.method, f"{dimension}.method"),
            "findings": findings,
            "assumptions": _strings(item.assumptions, f"{dimension}.assumptions"),
            "risks": _strings(item.risks, f"{dimension}.risks"),
            "mitigations": _strings(item.mitigations, f"{dimension}.mitigations"),
            "evidence_refs": _strings(item.evidence_refs, f"{dimension}.evidence_refs"),
        }

    sensitivities = []
    seen_variables: set[str] = set()
    for index, item in enumerate(_sequence(data.sensitivities, "sensitivities")):
        if not isinstance(item, SensitivityCase):
            raise FeasibilityValidationError(f"sensitivities[{index}] must be SensitivityCase")
        variable = _required(item.variable, "sensitivity.variable")
        if variable in seen_variables:
            raise FeasibilityValidationError(f"duplicate sensitivity variable: {variable}")
        seen_variables.add(variable)
        baseline = _number(item.baseline, f"{variable}.baseline")
        downside = _number(item.downside, f"{variable}.downside")
        upside = _number(item.upside, f"{variable}.upside")
        if downside > baseline or baseline > upside:
            raise FeasibilityValidationError(f"{variable} must satisfy downside <= baseline <= upside")
        sensitivities.append({
            "variable": variable, "baseline": baseline, "downside": downside,
            "upside": upside, "unit": _required(item.unit, f"{variable}.unit"),
            "impact_summary": _required(item.impact_summary, f"{variable}.impact_summary"),
        })

    indicators = []
    indicator_names: set[str] = set()
    for index, item in enumerate(_sequence(data.financial_indicators, "financial_indicators")):
        if not isinstance(item, FinancialIndicator):
            raise FeasibilityValidationError(f"financial_indicators[{index}] must be FinancialIndicator")
        name = _required(item.name, "financial_indicator.name")
        if name in indicator_names:
            raise FeasibilityValidationError(f"duplicate financial indicator: {name}")
        indicator_names.add(name)
        indicators.append({
            "name": name, "value": _number(item.value, f"{name}.value"),
            "unit": _required(item.unit, f"{name}.unit"),
            "interpretation": _required(item.interpretation, f"{name}.interpretation"),
        })

    critical_findings = [
        finding["finding_id"]
        for assessment in assessments.values()
        for finding in assessment["findings"]
        if finding["severity"] == "CRITICAL"
    ]
    if critical_findings:
        conditions.append("Critical feasibility findings remain: " + ", ".join(sorted(critical_findings)))

    if any(value["status"] == FeasibilityGate.FAILED.value for value in assessments.values()) or critical_findings:
        status = FeasibilityStatus.NOT_FEASIBLE
    elif conditions or any(value["status"] == FeasibilityGate.NOT_ASSESSED.value for value in assessments.values()):
        status = FeasibilityStatus.CONDITIONAL
    else:
        status = FeasibilityStatus.FEASIBLE_FOR_SCC_REVIEW

    body = {
        "contract": CONTRACT,
        "project_id": project_id,
        "request_id": request_id,
        "stage": 4,
        "stage_name": "feasibility",
        "status": status.value,
        "blueprint_digest_sha256": blueprint_digest,
        "selected_alternative_id": selected_id,
        "alternatives": alternatives,
        "assessments": assessments,
        "sensitivities": sensitivities,
        "financial_indicators": indicators,
        "implementation_constraints": _strings(data.implementation_constraints, "implementation_constraints"),
        "unresolved_questions": _strings(data.unresolved_questions, "unresolved_questions"),
        "evidence_refs": _strings(data.evidence_refs, "evidence_refs"),
        "decision_conditions": conditions,
        "human_decision_required": True,
        "funding_authorized": False,
        "created_at": datetime.now(UTC).isoformat(),
    }
    return FeasibilityDossier(**body, digest_sha256=_digest(body))


def verify_feasibility_dossier(dossier: FeasibilityDossier) -> bool:
    if not isinstance(dossier, FeasibilityDossier):
        return False
    try:
        body = asdict(dossier)
        expected = body.pop("digest_sha256", None)
        return isinstance(expected, str) and expected == _digest(body)
    except (TypeError, ValueError):
        return False


def feasibility_to_dict(dossier: FeasibilityDossier) -> dict[str, Any]:
    if not isinstance(dossier, FeasibilityDossier):
        raise TypeError("dossier must be FeasibilityDossier")
    return asdict(dossier)


class FeasibilityReviewDecision(str, Enum):
    ACCEPTED = "ACCEPTED"
    ACCEPTED_WITH_CONDITIONS = "ACCEPTED_WITH_CONDITIONS"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class FeasibilityReview:
    contract: str
    review_id: str
    project_id: str
    request_id: str
    feasibility_digest_sha256: str
    decision: str
    reviewer_ref: str
    comments: list[str]
    conditions: list[str]
    reviewed_at: str
    funding_authorized: bool
    digest_sha256: str


REVIEW_CONTRACT = "scc.feasibility.review.v1"


def record_feasibility_review(
    dossier: FeasibilityDossier,
    *,
    review_id: str,
    decision: FeasibilityReviewDecision,
    reviewer_ref: str,
    reviewed_digest_sha256: str,
    comments: Sequence[str] = (),
    conditions: Sequence[str] = (),
) -> FeasibilityReview:
    """Record SCC's explicit decision, bound to this exact feasibility dossier."""
    if not verify_feasibility_dossier(dossier):
        raise FeasibilityValidationError("feasibility dossier digest is invalid")
    if not isinstance(decision, FeasibilityReviewDecision):
        raise FeasibilityValidationError("decision must use FeasibilityReviewDecision")
    if _required(reviewed_digest_sha256, "reviewed_digest_sha256") != dossier.digest_sha256:
        raise FeasibilityValidationError("review is not bound to the current feasibility dossier")
    if decision in {FeasibilityReviewDecision.ACCEPTED, FeasibilityReviewDecision.ACCEPTED_WITH_CONDITIONS}:
        if dossier.status != FeasibilityStatus.FEASIBLE_FOR_SCC_REVIEW.value:
            raise FeasibilityValidationError("only FEASIBLE_FOR_SCC_REVIEW can be accepted")
    normalized_comments = _strings(comments, "comments")
    normalized_conditions = _strings(conditions, "conditions")
    if decision == FeasibilityReviewDecision.ACCEPTED_WITH_CONDITIONS and not normalized_conditions:
        raise FeasibilityValidationError("conditional acceptance requires conditions")
    if decision != FeasibilityReviewDecision.ACCEPTED_WITH_CONDITIONS and normalized_conditions:
        raise FeasibilityValidationError("conditions are only valid for conditional acceptance")
    if decision == FeasibilityReviewDecision.REJECTED and not normalized_comments:
        raise FeasibilityValidationError("rejection requires a reason")
    body = {
        "contract": REVIEW_CONTRACT,
        "review_id": _required(review_id, "review_id"),
        "project_id": dossier.project_id,
        "request_id": dossier.request_id,
        "feasibility_digest_sha256": dossier.digest_sha256,
        "decision": decision.value,
        "reviewer_ref": _required(reviewer_ref, "reviewer_ref"),
        "comments": normalized_comments,
        "conditions": normalized_conditions,
        "reviewed_at": datetime.now(UTC).isoformat(),
        "funding_authorized": False,
    }
    return FeasibilityReview(**body, digest_sha256=_digest(body))


def verify_feasibility_review(review: FeasibilityReview, dossier: FeasibilityDossier) -> bool:
    if not isinstance(review, FeasibilityReview) or not verify_feasibility_dossier(dossier):
        return False
    try:
        body = asdict(review)
        expected = body.pop("digest_sha256", None)
        return (
            review.contract == REVIEW_CONTRACT
            and review.project_id == dossier.project_id
            and review.request_id == dossier.request_id
            and review.feasibility_digest_sha256 == dossier.digest_sha256
            and review.funding_authorized is False
            and isinstance(expected, str)
            and expected == _digest(body)
        )
    except (TypeError, ValueError):
        return False


def feasibility_review_to_dict(review: FeasibilityReview) -> dict[str, Any]:
    if not isinstance(review, FeasibilityReview):
        raise TypeError("review must be FeasibilityReview")
    return asdict(review)
