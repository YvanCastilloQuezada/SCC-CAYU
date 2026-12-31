"""Stages 5-10 delivery contracts for Route A; SCC remains the approval authority.

This module defines sequential, digest-bound gates. It does not execute work,
authenticate reviewers, authorize spending, or prove external evidence.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, UTC
from enum import Enum
from typing import Any
from collections.abc import Mapping, Sequence
import hashlib
import json

from .feasibility import (
    FeasibilityDossier, FeasibilityReview, FeasibilityReviewDecision,
    verify_feasibility_dossier, verify_feasibility_review,
)

CONTRACT = "scc.lifecycle_delivery.stage.v1"
REVIEW_CONTRACT = "scc.lifecycle_delivery.review.v1"

STAGE_DEFINITIONS: dict[int, dict[str, Any]] = {
    5: {
        "name": "business_plan",
        "title": "Plan de negocio",
        "required_deliverables": (
            "market_strategy", "customer_segments", "value_proposition",
            "revenue_model", "pricing_strategy", "cost_structure",
            "financial_projection", "investment_requirements",
            "funding_strategy", "go_to_market", "operating_model",
        ),
    },
    6: {
        "name": "development",
        "title": "Desarrollo",
        "required_deliverables": (
            "requirements_baseline", "architecture_baseline",
            "implementation_scope", "source_code_and_configuration",
            "integration_results", "quality_assurance", "security_and_privacy",
            "technical_documentation", "release_candidate",
        ),
    },
    7: {
        "name": "implementation",
        "title": "Ejecución e implementación",
        "required_deliverables": (
            "deployment_plan", "infrastructure_readiness", "configuration",
            "data_migration", "integration_and_cutover", "user_training",
            "rollback_and_continuity", "operational_readiness",
        ),
    },
    8: {
        "name": "launch",
        "title": "Lanzamiento y comercialización",
        "required_deliverables": (
            "market_positioning", "commercial_offer", "sales_channels",
            "marketing_campaigns", "sales_enablement", "customer_onboarding",
            "launch_support", "launch_metrics",
        ),
    },
    9: {
        "name": "operations",
        "title": "Operación y mantenimiento",
        "required_deliverables": (
            "service_levels", "monitoring_and_alerting", "incident_management",
            "customer_support", "preventive_maintenance", "backup_and_recovery",
            "security_operations", "business_continuity", "operational_kpis",
        ),
    },
    10: {
        "name": "evolution",
        "title": "Optimización y evolución",
        "required_deliverables": (
            "performance_review", "customer_feedback", "product_roadmap",
            "optimization_backlog", "technical_debt_plan", "innovation_portfolio",
            "investment_priorities", "retirement_and_replacement_criteria",
        ),
    },
}

class DeliveryStatus(str, Enum):
    READY_FOR_SCC_REVIEW = "READY_FOR_SCC_REVIEW"
    CONDITIONAL = "CONDITIONAL"
    BLOCKED = "BLOCKED"

class DeliveryReviewDecision(str, Enum):
    ACCEPTED = "ACCEPTED"
    ACCEPTED_WITH_CONDITIONS = "ACCEPTED_WITH_CONDITIONS"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    REJECTED = "REJECTED"

@dataclass(frozen=True)
class DeliveryMilestone:
    milestone_id: str
    name: str
    owner_ref: str
    due_date: str
    acceptance_criteria: tuple[str, ...]
    evidence_refs: tuple[str, ...] = ()

@dataclass(frozen=True)
class StageDeliveryInput:
    stage: int
    project_id: str
    request_id: str
    previous_dossier: Any
    previous_review: Any
    deliverables: Mapping[str, str]
    deliverable_evidence_refs: Mapping[str, Sequence[str]]
    milestones: tuple[DeliveryMilestone, ...]
    risks: tuple[str, ...]
    dependencies: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    evidence_refs: tuple[str, ...] = ()
    unresolved_questions: tuple[str, ...] = ()

@dataclass(frozen=True)
class StageDeliveryDossier:
    contract: str
    project_id: str
    request_id: str
    stage: int
    stage_name: str
    title: str
    status: str
    previous_stage: int
    previous_dossier_digest_sha256: str
    deliverables: dict[str, str]
    deliverable_evidence_refs: dict[str, list[str]]
    milestones: list[dict[str, Any]]
    risks: list[str]
    dependencies: list[str]
    acceptance_criteria: list[str]
    evidence_refs: list[str]
    unresolved_questions: list[str]
    decision_conditions: list[str]
    human_decision_required: bool
    funding_authorized: bool
    external_actions_authorized: bool
    created_at: str
    digest_sha256: str

@dataclass(frozen=True)
class StageDeliveryReview:
    contract: str
    review_id: str
    project_id: str
    request_id: str
    stage: int
    dossier_digest_sha256: str
    decision: str
    reviewer_ref: str
    comments: list[str]
    conditions: list[str]
    reviewed_at: str
    funding_authorized: bool
    external_actions_authorized: bool
    digest_sha256: str

class StageDeliveryValidationError(ValueError):
    """Raised when a stage delivery dossier or review violates its contract."""

def _required(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise StageDeliveryValidationError(f"{name} is required")
    return value.strip()

def _deliverable_text(value: Any, name: str) -> str:
    text = _required(value, name)
    normalized = text.casefold().strip(" .:-_")
    if len(text) < 24 or normalized in {"tbd", "todo", "pending", "n/a", "na", "not applicable", "to be defined"}:
        raise StageDeliveryValidationError(f"{name} must contain substantive content, not a placeholder")
    return text

def _strings(values: Sequence[str], name: str) -> list[str]:
    if isinstance(values, (str, bytes, bytearray)) or not isinstance(values, (list, tuple)):
        raise StageDeliveryValidationError(f"{name} must be a list or tuple")
    result = [_required(value, f"{name}[{index}]") for index, value in enumerate(values)]
    if len(result) != len(set(result)):
        raise StageDeliveryValidationError(f"{name} contains duplicates")
    return result

def _digest(payload: Mapping[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def _valid_iso_datetime(value: str, field: str) -> str:
    normalized = _required(value, field)
    try:
        parsed = datetime.fromisoformat(normalized)
    except (TypeError, ValueError) as exc:
        raise StageDeliveryValidationError(f"{field} must be an ISO-8601 datetime with timezone") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise StageDeliveryValidationError(f"{field} must include an explicit timezone")
    return normalized

def _valid_iso_date(value: str, field: str) -> str:
    normalized = _required(value, field)
    try:
        parsed = date.fromisoformat(normalized)
    except (TypeError, ValueError) as exc:
        raise StageDeliveryValidationError(f"{field} must be a valid ISO date YYYY-MM-DD") from exc
    if parsed.isoformat() != normalized:
        raise StageDeliveryValidationError(f"{field} must use YYYY-MM-DD")
    return normalized

def _verify_previous(stage: int, dossier: Any, review: Any) -> tuple[int, str]:
    expected_previous = stage - 1
    if stage == 5:
        if not isinstance(dossier, FeasibilityDossier) or not isinstance(review, FeasibilityReview):
            raise StageDeliveryValidationError("Stage 5 requires the Stage 4 feasibility dossier and SCC review")
        if not verify_feasibility_dossier(dossier) or not verify_feasibility_review(review, dossier):
            raise StageDeliveryValidationError("Stage 4 dossier or SCC review is invalid")
        if (dossier.stage != 4 or dossier.status != "FEASIBLE_FOR_SCC_REVIEW"
                or review.decision != FeasibilityReviewDecision.ACCEPTED.value):
            raise StageDeliveryValidationError("Stage 4 must be FEASIBLE_FOR_SCC_REVIEW and explicitly ACCEPTED by SCC before Stage 5")
        if dossier.project_id != review.project_id or dossier.request_id != review.request_id:
            raise StageDeliveryValidationError("Stage 4 project/request identifiers do not match")
        return 4, dossier.digest_sha256

    if stage > 5 and isinstance(dossier, FeasibilityDossier):
        raise StageDeliveryValidationError(f"Stage {stage} requires Stage {expected_previous}, not Stage 4")
    if not isinstance(dossier, StageDeliveryDossier) or not isinstance(review, StageDeliveryReview):
        raise StageDeliveryValidationError(f"Stage {stage} requires the previous stage dossier and SCC review")
    if not verify_stage_delivery_dossier(dossier) or not verify_stage_delivery_review(review, dossier):
        raise StageDeliveryValidationError(f"Stage {expected_previous} dossier or SCC review is invalid")
    if dossier.stage != expected_previous or review.stage != expected_previous:
        raise StageDeliveryValidationError(f"Stage {stage} requires Stage {expected_previous}, not another stage")
    if dossier.status != DeliveryStatus.READY_FOR_SCC_REVIEW.value:
        raise StageDeliveryValidationError(f"Stage {expected_previous} dossier is not READY_FOR_SCC_REVIEW")
    if review.decision != DeliveryReviewDecision.ACCEPTED.value:
        raise StageDeliveryValidationError(f"Stage {expected_previous} must be explicitly ACCEPTED by SCC")
    if dossier.project_id != review.project_id or dossier.request_id != review.request_id:
        raise StageDeliveryValidationError("previous stage project/request identifiers do not match")
    return expected_previous, dossier.digest_sha256

def build_stage_delivery_dossier(data: StageDeliveryInput) -> StageDeliveryDossier:
    if not isinstance(data, StageDeliveryInput):
        raise TypeError("data must be StageDeliveryInput")
    if isinstance(data.stage, bool) or not isinstance(data.stage, int) or data.stage not in STAGE_DEFINITIONS:
        raise StageDeliveryValidationError("stage must be an integer from 5 through 10")
    stage = data.stage
    definition = STAGE_DEFINITIONS[stage]
    project_id = _required(data.project_id, "project_id")
    request_id = _required(data.request_id, "request_id")
    previous_stage, previous_digest = _verify_previous(stage, data.previous_dossier, data.previous_review)
    if data.previous_dossier.project_id != project_id or data.previous_dossier.request_id != request_id:
        raise StageDeliveryValidationError("previous stage belongs to a different project or request")

    if not isinstance(data.deliverables, Mapping):
        raise StageDeliveryValidationError("deliverables must be a mapping")
    expected = set(definition["required_deliverables"])
    supplied = set(data.deliverables)
    missing, extra = expected - supplied, supplied - expected
    if missing or extra:
        raise StageDeliveryValidationError(
            f"deliverables must contain exactly the required keys; missing={sorted(missing)}, extra={sorted(extra)}"
        )
    deliverables = {
        key: _deliverable_text(data.deliverables[key], f"deliverables.{key}")
        for key in definition["required_deliverables"]
    }
    if not isinstance(data.deliverable_evidence_refs, Mapping):
        raise StageDeliveryValidationError("deliverable_evidence_refs must be a mapping")
    evidence_keys = set(data.deliverable_evidence_refs)
    if evidence_keys != expected:
        raise StageDeliveryValidationError(
            "deliverable_evidence_refs must contain exactly one entry per required deliverable"
        )
    deliverable_evidence = {
        key: _strings(data.deliverable_evidence_refs[key], f"deliverable_evidence_refs.{key}")
        for key in definition["required_deliverables"]
    }
    if any(not refs for refs in deliverable_evidence.values()):
        raise StageDeliveryValidationError("every deliverable requires at least one evidence reference")

    if isinstance(data.milestones, (str, bytes, bytearray)) or not isinstance(data.milestones, (list, tuple)):
        raise StageDeliveryValidationError("milestones must be a list or tuple")
    if not data.milestones:
        raise StageDeliveryValidationError("at least one milestone is required")
    milestones: list[dict[str, Any]] = []
    milestone_ids: set[str] = set()
    for index, item in enumerate(data.milestones):
        if not isinstance(item, DeliveryMilestone):
            raise StageDeliveryValidationError(f"milestones[{index}] must be DeliveryMilestone")
        milestone_id = _required(item.milestone_id, f"milestones[{index}].milestone_id")
        if milestone_id in milestone_ids:
            raise StageDeliveryValidationError(f"duplicate milestone_id: {milestone_id}")
        milestone_ids.add(milestone_id)
        criteria = _strings(item.acceptance_criteria, f"{milestone_id}.acceptance_criteria")
        if not criteria:
            raise StageDeliveryValidationError(f"{milestone_id} requires acceptance criteria")
        due_date = _valid_iso_date(item.due_date, f"{milestone_id}.due_date")
        milestone_evidence = _strings(item.evidence_refs, f"{milestone_id}.evidence_refs")
        if not milestone_evidence:
            raise StageDeliveryValidationError(f"{milestone_id} requires at least one evidence reference")
        milestones.append({
            "milestone_id": milestone_id,
            "name": _required(item.name, f"{milestone_id}.name"),
            "owner_ref": _required(item.owner_ref, f"{milestone_id}.owner_ref"),
            "due_date": due_date,
            "acceptance_criteria": criteria,
            "evidence_refs": milestone_evidence,
        })

    risks = _strings(data.risks, "risks")
    dependencies = _strings(data.dependencies, "dependencies")
    acceptance = _strings(data.acceptance_criteria, "acceptance_criteria")
    if not acceptance:
        raise StageDeliveryValidationError("at least one stage-level acceptance criterion is required")
    evidence = _strings(data.evidence_refs, "evidence_refs")
    unresolved = _strings(data.unresolved_questions, "unresolved_questions")
    referenced_evidence = set(evidence)
    for deliverable, refs in deliverable_evidence.items():
        missing_refs = set(refs) - referenced_evidence
        if missing_refs:
            raise StageDeliveryValidationError(
                f"deliverable {deliverable} references evidence absent from the stage evidence register"
            )
    for milestone in milestones:
        missing_refs = set(milestone["evidence_refs"]) - referenced_evidence
        if missing_refs:
            raise StageDeliveryValidationError(
                f"milestone {milestone['milestone_id']} references evidence absent from the stage evidence register"
            )
    conditions: list[str] = []
    if unresolved:
        conditions.append("Unresolved questions remain: " + "; ".join(unresolved))
    if not evidence:
        conditions.append("No stage-level evidence references were supplied")
    status = DeliveryStatus.CONDITIONAL.value if conditions else DeliveryStatus.READY_FOR_SCC_REVIEW.value

    body = {
        "contract": CONTRACT, "project_id": project_id, "request_id": request_id,
        "stage": stage, "stage_name": definition["name"], "title": definition["title"],
        "status": status, "previous_stage": previous_stage,
        "previous_dossier_digest_sha256": previous_digest,
        "deliverables": deliverables, "deliverable_evidence_refs": deliverable_evidence,
        "milestones": milestones, "risks": risks,
        "dependencies": dependencies, "acceptance_criteria": acceptance,
        "evidence_refs": evidence, "unresolved_questions": unresolved,
        "decision_conditions": conditions, "human_decision_required": True,
        "funding_authorized": False, "external_actions_authorized": False,
        "created_at": datetime.now(UTC).isoformat(),
    }
    return StageDeliveryDossier(**body, digest_sha256=_digest(body))

def verify_stage_delivery_dossier(dossier: StageDeliveryDossier) -> bool:
    """Validate the full structural contract; SCC must separately verify evidence."""
    if not isinstance(dossier, StageDeliveryDossier):
        return False
    try:
        body = asdict(dossier)
        expected = body.pop("digest_sha256", None)
        if (dossier.contract != CONTRACT or isinstance(dossier.stage, bool)
                or not isinstance(dossier.stage, int) or dossier.stage not in STAGE_DEFINITIONS):
            return False
        definition = STAGE_DEFINITIONS[dossier.stage]
        for value in (dossier.project_id, dossier.request_id, dossier.stage_name,
                      dossier.title, dossier.previous_dossier_digest_sha256, dossier.created_at):
            if not isinstance(value, str) or not value.strip():
                return False
        if len(dossier.previous_dossier_digest_sha256) != 64 or any(
            char not in "0123456789abcdef" for char in dossier.previous_dossier_digest_sha256
        ):
            return False
        _valid_iso_datetime(dossier.created_at, "created_at")
        if not isinstance(dossier.deliverables, dict) or set(dossier.deliverables) != set(definition["required_deliverables"]):
            return False
        if any(not isinstance(value, str) or len(value.strip()) < 24 or value.strip().casefold() in {"tbd", "todo", "pending", "n/a", "na", "not applicable", "to be defined"} for value in dossier.deliverables.values()):
            return False
        if not isinstance(dossier.deliverable_evidence_refs, dict) or set(dossier.deliverable_evidence_refs) != set(definition["required_deliverables"]):
            return False
        if any(not _strings(refs, f"deliverable_evidence_refs.{key}") for key, refs in dossier.deliverable_evidence_refs.items()):
            return False
        if not isinstance(dossier.milestones, list) or not dossier.milestones:
            return False
        milestone_ids: set[str] = set()
        for item in dossier.milestones:
            if not isinstance(item, dict) or set(item) != {
                "milestone_id", "name", "owner_ref", "due_date",
                "acceptance_criteria", "evidence_refs",
            }:
                return False
            for field in ("milestone_id", "name", "owner_ref"):
                if not isinstance(item[field], str) or not item[field].strip():
                    return False
            if item["milestone_id"] in milestone_ids:
                return False
            milestone_ids.add(item["milestone_id"])
            _valid_iso_date(item["due_date"], "milestone.due_date")
            if not _strings(item["acceptance_criteria"], "milestone.acceptance_criteria"):
                return False
            if not _strings(item["evidence_refs"], "milestone.evidence_refs"):
                return False
        for field in ("risks", "dependencies", "acceptance_criteria", "evidence_refs", "unresolved_questions"):
            _strings(getattr(dossier, field), field)
        if not dossier.acceptance_criteria or not dossier.evidence_refs:
            return False
        evidence_register = set(dossier.evidence_refs)
        if any(set(refs) - evidence_register for refs in dossier.deliverable_evidence_refs.values()):
            return False
        if any(set(item["evidence_refs"]) - evidence_register for item in dossier.milestones):
            return False
        expected_status = (
            DeliveryStatus.CONDITIONAL.value
            if dossier.unresolved_questions or not dossier.evidence_refs
            else DeliveryStatus.READY_FOR_SCC_REVIEW.value
        )
        expected_conditions = []
        if dossier.unresolved_questions:
            expected_conditions.append("Unresolved questions remain: " + "; ".join(dossier.unresolved_questions))
        if not dossier.evidence_refs:
            expected_conditions.append("No stage-level evidence references were supplied")
        return (
            dossier.stage_name == definition["name"]
            and dossier.title == definition["title"]
            and dossier.previous_stage == dossier.stage - 1
            and dossier.status == expected_status
            and dossier.decision_conditions == expected_conditions
            and dossier.human_decision_required is True
            and dossier.funding_authorized is False
            and dossier.external_actions_authorized is False
            and isinstance(expected, str) and expected == _digest(body)
        )
    except (TypeError, ValueError, AttributeError, KeyError):
        return False

def record_stage_delivery_review(
    dossier: StageDeliveryDossier, *, review_id: str,
    decision: DeliveryReviewDecision, reviewer_ref: str,
    reviewed_digest_sha256: str, comments: Sequence[str] = (),
    conditions: Sequence[str] = (),
) -> StageDeliveryReview:
    if not verify_stage_delivery_dossier(dossier):
        raise StageDeliveryValidationError("stage delivery dossier digest or contract is invalid")
    if not isinstance(decision, DeliveryReviewDecision):
        raise StageDeliveryValidationError("decision must use DeliveryReviewDecision")
    if _required(reviewed_digest_sha256, "reviewed_digest_sha256") != dossier.digest_sha256:
        raise StageDeliveryValidationError("review is not bound to the current dossier")
    normalized_comments = _strings(comments, "comments")
    normalized_conditions = _strings(conditions, "conditions")
    if decision in {DeliveryReviewDecision.ACCEPTED, DeliveryReviewDecision.ACCEPTED_WITH_CONDITIONS}:
        if dossier.status != DeliveryStatus.READY_FOR_SCC_REVIEW.value:
            raise StageDeliveryValidationError("only READY_FOR_SCC_REVIEW can be accepted")
    if decision == DeliveryReviewDecision.ACCEPTED_WITH_CONDITIONS and not normalized_conditions:
        raise StageDeliveryValidationError("conditional acceptance requires conditions")
    if decision != DeliveryReviewDecision.ACCEPTED_WITH_CONDITIONS and normalized_conditions:
        raise StageDeliveryValidationError("conditions require ACCEPTED_WITH_CONDITIONS")
    if decision == DeliveryReviewDecision.REJECTED and not normalized_comments:
        raise StageDeliveryValidationError("rejection requires a reason")
    body = {
        "contract": REVIEW_CONTRACT, "review_id": _required(review_id, "review_id"),
        "project_id": dossier.project_id, "request_id": dossier.request_id,
        "stage": dossier.stage, "dossier_digest_sha256": dossier.digest_sha256,
        "decision": decision.value, "reviewer_ref": _required(reviewer_ref, "reviewer_ref"),
        "comments": normalized_comments, "conditions": normalized_conditions,
        "reviewed_at": datetime.now(UTC).isoformat(),
        "funding_authorized": False, "external_actions_authorized": False,
    }
    return StageDeliveryReview(**body, digest_sha256=_digest(body))

def verify_stage_delivery_review(review: StageDeliveryReview, dossier: StageDeliveryDossier) -> bool:
    if not isinstance(review, StageDeliveryReview) or not verify_stage_delivery_dossier(dossier):
        return False
    try:
        body = asdict(review)
        expected = body.pop("digest_sha256", None)
        valid_decisions = {item.value for item in DeliveryReviewDecision}
        comments = _strings(review.comments, "review.comments")
        conditions = _strings(review.conditions, "review.conditions")
        valid_conditions = (
            bool(conditions) if review.decision == DeliveryReviewDecision.ACCEPTED_WITH_CONDITIONS.value
            else not conditions
        )
        rejection_has_reason = review.decision != DeliveryReviewDecision.REJECTED.value or bool(comments)
        _valid_iso_datetime(review.reviewed_at, "review.reviewed_at")
        return (
            review.contract == REVIEW_CONTRACT
            and isinstance(review.review_id, str) and bool(review.review_id.strip())
            and review.project_id == dossier.project_id
            and review.request_id == dossier.request_id
            and review.stage == dossier.stage
            and review.dossier_digest_sha256 == dossier.digest_sha256
            and review.decision in valid_decisions
            and valid_conditions and rejection_has_reason
            and isinstance(review.reviewer_ref, str) and bool(review.reviewer_ref.strip())
            and review.funding_authorized is False
            and review.external_actions_authorized is False
            and isinstance(expected, str) and expected == _digest(body)
        )
    except (TypeError, ValueError, AttributeError, KeyError):
        return False

def build_stage5_business_plan(data: StageDeliveryInput) -> StageDeliveryDossier:
    if not isinstance(data, StageDeliveryInput) or data.stage != 5:
        raise StageDeliveryValidationError("Stage 5 requires StageDeliveryInput(stage=5)")
    return build_stage_delivery_dossier(data)

def build_stage6_development(data: StageDeliveryInput) -> StageDeliveryDossier:
    if not isinstance(data, StageDeliveryInput) or data.stage != 6:
        raise StageDeliveryValidationError("Stage 6 requires StageDeliveryInput(stage=6)")
    return build_stage_delivery_dossier(data)

def build_stage7_implementation(data: StageDeliveryInput) -> StageDeliveryDossier:
    if not isinstance(data, StageDeliveryInput) or data.stage != 7:
        raise StageDeliveryValidationError("Stage 7 requires StageDeliveryInput(stage=7)")
    return build_stage_delivery_dossier(data)

def build_stage8_launch(data: StageDeliveryInput) -> StageDeliveryDossier:
    if not isinstance(data, StageDeliveryInput) or data.stage != 8:
        raise StageDeliveryValidationError("Stage 8 requires StageDeliveryInput(stage=8)")
    return build_stage_delivery_dossier(data)

def build_stage9_operations(data: StageDeliveryInput) -> StageDeliveryDossier:
    if not isinstance(data, StageDeliveryInput) or data.stage != 9:
        raise StageDeliveryValidationError("Stage 9 requires StageDeliveryInput(stage=9)")
    return build_stage_delivery_dossier(data)

def build_stage10_evolution(data: StageDeliveryInput) -> StageDeliveryDossier:
    if not isinstance(data, StageDeliveryInput) or data.stage != 10:
        raise StageDeliveryValidationError("Stage 10 requires StageDeliveryInput(stage=10)")
    return build_stage_delivery_dossier(data)
