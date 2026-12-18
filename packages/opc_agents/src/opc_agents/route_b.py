"""Route B — existing-product intervention contracts for SCC.

Route B is deliberately separate from Route A (new product creation). It models
assessment, intervention strategy, target architecture, controlled execution,
acceptance and ongoing evolution. CAYU executes approved tasks; SCC governs gates.
This package does not scan repositories, run builds, deploy systems, authenticate
reviewers, or verify external evidence.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Mapping, Sequence
import hashlib
import json

CONTRACT = "scc.route_b.stage.v1"
REVIEW_CONTRACT = "scc.route_b.review.v1"
STAGES: dict[int, dict[str, Any]] = {
    1: {"name": "diagnosis_discovery", "required": (
        "repository_inventory", "source_code_inventory", "architecture_as_is",
        "capability_inventory", "data_inventory", "user_and_role_inventory",
        "infrastructure_inventory", "operations_inventory", "evidence_register",
    )},
    2: {"name": "state_viability_assessment", "required": (
        "technical_debt_assessment", "security_assessment", "quality_assessment",
        "cost_assessment", "risk_register", "commercial_value_assessment",
        "recoverability_assessment", "constraints_and_unknowns",
    )},
    3: {"name": "intervention_strategy", "required": (
        "selected_strategy", "decision_rationale", "alternatives_considered",
        "scope_inclusions", "scope_exclusions", "priority_order",
        "business_continuity_plan", "reversibility_assessment",
    )},
    4: {"name": "target_architecture_plan", "required": (
        "target_architecture", "gap_register", "target_requirements",
        "migration_plan", "dependency_plan", "resource_plan",
        "risk_treatment_plan", "acceptance_criteria",
    )},
    5: {"name": "controlled_execution", "required": (
        "approved_work_packages", "change_records", "implementation_results",
        "migration_results", "test_results", "deployment_records",
        "rollback_readiness", "residual_risks",
    )},
    6: {"name": "validation_acceptance", "required": (
        "regression_results", "security_validation", "data_integrity_validation",
        "performance_validation", "user_acceptance_results",
        "operational_readiness", "known_limitations", "acceptance_recommendation",
    )},
    7: {"name": "operations_evolution", "required": (
        "monitoring_baseline", "incident_process", "maintenance_plan",
        "support_model", "release_policy", "service_metrics",
        "evolution_backlog", "retirement_triggers",
    )},
}

class RouteBStatus(str, Enum):
    READY_FOR_SCC_REVIEW = "READY_FOR_SCC_REVIEW"
    CONDITIONAL = "CONDITIONAL"
    BLOCKED = "BLOCKED"

class RouteBDecision(str, Enum):
    ACCEPTED = "ACCEPTED"
    ACCEPTED_WITH_CONDITIONS = "ACCEPTED_WITH_CONDITIONS"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    REJECTED = "REJECTED"

class InterventionStrategy(str, Enum):
    CONTINUE = "CONTINUE"
    RECOVER = "RECOVER"
    MODERNIZE = "MODERNIZE"
    IMPROVE = "IMPROVE"
    TRANSFORM = "TRANSFORM"
    REPLACE = "REPLACE"
    CLOSE = "CLOSE"

@dataclass(frozen=True)
class RouteBEvidence:
    evidence_id: str
    claim: str
    source_ref: str
    evidence_type: str
    verification_status: str
    source_date: str
    limitations: tuple[str, ...] = ()

@dataclass(frozen=True)
class RouteBMilestone:
    milestone_id: str
    name: str
    owner_ref: str
    due_date: str
    acceptance_criteria: tuple[str, ...]
    evidence_refs: tuple[str, ...]

@dataclass(frozen=True)
class RouteBInput:
    stage: int
    project_id: str
    request_id: str
    product_id: str
    previous_dossier: Any
    previous_review: Any
    deliverables: Mapping[str, str]
    deliverable_evidence_refs: Mapping[str, Sequence[str]]
    milestones: tuple[RouteBMilestone, ...]
    risks: tuple[str, ...]
    dependencies: tuple[str, ...]
    unresolved_questions: tuple[str, ...] = ()
    evidence: tuple[RouteBEvidence, ...] = ()
    strategy: str = ""

@dataclass(frozen=True)
class RouteBDossier:
    contract: str
    route: str
    project_id: str
    request_id: str
    product_id: str
    stage: int
    stage_name: str
    status: str
    previous_stage: int
    previous_dossier_digest_sha256: str
    strategy: str
    deliverables: dict[str, str]
    deliverable_evidence_refs: dict[str, list[str]]
    milestones: list[dict[str, Any]]
    risks: list[str]
    dependencies: list[str]
    unresolved_questions: list[str]
    evidence: list[dict[str, Any]]
    decision_conditions: list[str]
    human_decision_required: bool
    funding_authorized: bool
    external_actions_authorized: bool
    created_at: str
    digest_sha256: str

@dataclass(frozen=True)
class RouteBReview:
    contract: str
    review_id: str
    project_id: str
    request_id: str
    product_id: str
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

class RouteBValidationError(ValueError):
    """A Route B dossier or review violates its contract."""

def _required(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RouteBValidationError(f"{field} is required")
    return value.strip()

def _strings(values: Sequence[str], field: str) -> list[str]:
    if isinstance(values, (str, bytes, bytearray)) or not isinstance(values, (list, tuple)):
        raise RouteBValidationError(f"{field} must be a list or tuple")
    result = [_required(v, f"{field}[{i}]") for i, v in enumerate(values)]
    if len(result) != len(set(result)):
        raise RouteBValidationError(f"{field} contains duplicates")
    return result

def _digest(payload: Mapping[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def _date(value: str, field: str) -> str:
    normalized = _required(value, field)
    try:
        parsed = datetime.strptime(normalized, "%Y-%m-%d").date()
    except ValueError as exc:
        raise RouteBValidationError(f"{field} must be a real YYYY-MM-DD date") from exc
    if parsed.isoformat() != normalized:
        raise RouteBValidationError(f"{field} must use YYYY-MM-DD")
    return normalized

def _previous(stage: int, dossier: Any, review: Any) -> tuple[int, str]:
    from .delivery_lifecycle import (
        StageDeliveryDossier, StageDeliveryReview, DeliveryReviewDecision,
        DeliveryStatus, verify_stage_delivery_dossier, verify_stage_delivery_review,
    )
    if stage == 1:
        if dossier is not None or review is not None:
            raise RouteBValidationError("Route B Stage 1 must start without a predecessor")
        return 0, "0" * 64
    if not isinstance(dossier, RouteBDossier) or not isinstance(review, RouteBReview):
        raise RouteBValidationError(f"Route B Stage {stage} requires the preceding Route B dossier and SCC review")
    if not verify_route_b_dossier(dossier) or not verify_route_b_review(review, dossier):
        raise RouteBValidationError("preceding Route B dossier/review is invalid")
    if dossier.stage != stage - 1 or review.stage != stage - 1:
        raise RouteBValidationError(f"Route B Stage {stage} requires Stage {stage - 1}")
    if dossier.status != RouteBStatus.READY_FOR_SCC_REVIEW.value:
        raise RouteBValidationError("preceding Route B dossier is not ready for SCC review")
    if review.decision != RouteBDecision.ACCEPTED.value:
        raise RouteBValidationError("preceding Route B stage must be explicitly ACCEPTED")
    if (dossier.project_id, dossier.request_id, dossier.product_id) != (
        review.project_id, review.request_id, review.product_id
    ):
        raise RouteBValidationError("preceding Route B project/request/product identifiers do not match")
    return dossier.stage, dossier.digest_sha256

def build_route_b_dossier(data: RouteBInput) -> RouteBDossier:
    if not isinstance(data, RouteBInput):
        raise TypeError("data must be RouteBInput")
    if isinstance(data.stage, bool) or not isinstance(data.stage, int) or data.stage not in STAGES:
        raise RouteBValidationError("stage must be an integer from 1 through 7")
    stage = data.stage
    project = _required(data.project_id, "project_id")
    request = _required(data.request_id, "request_id")
    product = _required(data.product_id, "product_id")
    previous_stage, previous_digest = _previous(stage, data.previous_dossier, data.previous_review)
    if stage > 1 and (
        data.previous_dossier.project_id != project
        or data.previous_dossier.request_id != request
        or data.previous_dossier.product_id != product
    ):
        raise RouteBValidationError("previous dossier belongs to a different project/request/product")
    if stage > 3 and data.previous_dossier.strategy == InterventionStrategy.CLOSE.value:
        raise RouteBValidationError("CLOSE is terminal: no execution, validation or operations stage may follow")
    required = set(STAGES[stage]["required"])
    if not isinstance(data.deliverables, Mapping) or set(data.deliverables) != required:
        missing = sorted(required - set(data.deliverables)) if isinstance(data.deliverables, Mapping) else sorted(required)
        extra = sorted(set(data.deliverables) - required) if isinstance(data.deliverables, Mapping) else []
        raise RouteBValidationError(f"deliverables must match required keys; missing={missing}, extra={extra}")
    deliverables = {k: _required(data.deliverables[k], f"deliverables.{k}") for k in STAGES[stage]["required"]}
    if not isinstance(data.deliverable_evidence_refs, Mapping) or set(data.deliverable_evidence_refs) != required:
        raise RouteBValidationError("deliverable_evidence_refs must map every required deliverable")
    evidence_map = {k: _strings(data.deliverable_evidence_refs[k], f"deliverable_evidence_refs.{k}") for k in STAGES[stage]["required"]}
    if any(not refs for refs in evidence_map.values()):
        raise RouteBValidationError("every Route B deliverable requires at least one evidence reference")
    if stage in {5, 6, 7} and not isinstance(data.previous_dossier, RouteBDossier):
        raise RouteBValidationError("execution, acceptance and operations require an approved strategy dossier")
    if stage == 5 and data.previous_dossier.strategy == InterventionStrategy.CLOSE.value:
        raise RouteBValidationError("CLOSE is terminal and cannot authorize execution")
    evidence_ids: set[str] = set()
    evidence: list[dict[str, Any]] = []
    for index, item in enumerate(data.evidence):
        if not isinstance(item, RouteBEvidence):
            raise RouteBValidationError(f"evidence[{index}] must be RouteBEvidence")
        eid = _required(item.evidence_id, f"evidence[{index}].evidence_id")
        if eid in evidence_ids:
            raise RouteBValidationError(f"duplicate evidence_id: {eid}")
        evidence_ids.add(eid)
        kind = _required(item.evidence_type, f"{eid}.evidence_type").upper()
        status = _required(item.verification_status, f"{eid}.verification_status").upper()
        if kind not in {"PRIMARY", "SECONDARY", "ESTIMATE", "ASSUMPTION", "SYSTEM_OBSERVATION", "CODE_INSPECTION", "TEST_RESULT", "USER_INTERVIEW"}:
            raise RouteBValidationError(f"{eid}.evidence_type is invalid")
        if status not in {"VERIFIED", "DECLARED_UNVERIFIED", "NOT_VERIFIABLE"}:
            raise RouteBValidationError(f"{eid}.verification_status is invalid")
        if kind == "ASSUMPTION" and status == "VERIFIED":
            raise RouteBValidationError("an assumption cannot be VERIFIED")
        evidence.append({
            "evidence_id": eid,
            "claim": _required(item.claim, f"{eid}.claim"),
            "source_ref": _required(item.source_ref, f"{eid}.source_ref"),
            "source_date": _date(item.source_date, f"{eid}.source_date"),
            "evidence_type": kind,
            "verification_status": status,
            "limitations": _strings(item.limitations, f"{eid}.limitations"),
        })
    # Route B evidence must be referentially closed: every declared evidence
    # id must exist, and every referenced id must be present in the typed register.
    referenced_evidence = {
        ref
        for refs in evidence_map.values()
        for ref in refs
    }
    known_evidence = {item["evidence_id"] for item in evidence}
    if referenced_evidence - known_evidence:
        raise RouteBValidationError(
            "deliverable evidence references unknown evidence IDs: "
            + ", ".join(sorted(referenced_evidence - known_evidence))
        )
    unresolved = _strings(data.unresolved_questions, "unresolved_questions")
    risks = _strings(data.risks, "risks")
    dependencies = _strings(data.dependencies, "dependencies")
    if stage == 6:
        required_validation_evidence = {
            "regression_results": "TEST_RESULT",
            "security_validation": "TEST_RESULT",
            "data_integrity_validation": "TEST_RESULT",
            "performance_validation": "TEST_RESULT",
            "user_acceptance_results": "USER_INTERVIEW",
        }
        by_id = {item["evidence_id"]: item for item in evidence}
        for deliverable, required_type in required_validation_evidence.items():
            refs = evidence_map[deliverable]
            if not any(by_id[ref]["evidence_type"] == required_type for ref in refs):
                raise RouteBValidationError(
                    f"{deliverable} requires evidence of type {required_type}"
                )
    conditions: list[str] = []
    if unresolved:
        conditions.append("Unresolved questions remain: " + "; ".join(unresolved))
    if not evidence:
        conditions.append("No typed evidence register was supplied")
    unverified = [item["evidence_id"] for item in evidence if item["verification_status"] != "VERIFIED"]
    if unverified:
        conditions.append("Evidence remains unverified: " + ", ".join(unverified))
    if stage == 3:
        try:
            strategy = InterventionStrategy(_required(data.strategy, "strategy")).value
        except ValueError as exc:
            raise RouteBValidationError("strategy must be one of CONTINUE/RECOVER/MODERNIZE/IMPROVE/TRANSFORM/REPLACE/CLOSE") from exc
    elif data.strategy:
        strategy = _required(data.strategy, "strategy")
        if stage > 3 and data.previous_dossier.strategy and strategy != data.previous_dossier.strategy:
            raise RouteBValidationError("intervention strategy cannot change after Stage 3 without a new Stage 3 decision")
    else:
        strategy = data.previous_dossier.strategy if stage > 1 else ""
    milestones: list[dict[str, Any]] = []
    if not isinstance(data.milestones, (list, tuple)) or not data.milestones:
        raise RouteBValidationError("at least one milestone is required")
    milestone_ids: set[str] = set()
    for i, item in enumerate(data.milestones):
        if not isinstance(item, RouteBMilestone):
            raise RouteBValidationError(f"milestones[{i}] must be RouteBMilestone")
        mid = _required(item.milestone_id, f"milestones[{i}].milestone_id")
        if mid in milestone_ids:
            raise RouteBValidationError(f"duplicate milestone_id: {mid}")
        milestone_ids.add(mid)
        criteria = _strings(item.acceptance_criteria, f"{mid}.acceptance_criteria")
        refs = _strings(item.evidence_refs, f"{mid}.evidence_refs")
        if not criteria or not refs:
            raise RouteBValidationError(f"{mid} requires acceptance criteria and evidence refs")
        milestones.append({
            "milestone_id": mid, "name": _required(item.name, f"{mid}.name"),
            "owner_ref": _required(item.owner_ref, f"{mid}.owner_ref"),
            "due_date": _date(item.due_date, f"{mid}.due_date"),
            "acceptance_criteria": criteria, "evidence_refs": refs,
        })
    status = RouteBStatus.CONDITIONAL.value if conditions else RouteBStatus.READY_FOR_SCC_REVIEW.value
    body = {
        "contract": CONTRACT, "route": "B_EXISTING_PRODUCT",
        "project_id": project, "request_id": request, "product_id": product,
        "stage": stage, "stage_name": STAGES[stage]["name"], "status": status,
        "previous_stage": previous_stage, "previous_dossier_digest_sha256": previous_digest,
        "strategy": strategy, "deliverables": deliverables,
        "deliverable_evidence_refs": evidence_map, "milestones": milestones,
        "risks": risks, "dependencies": dependencies, "unresolved_questions": unresolved,
        "evidence": evidence, "decision_conditions": conditions,
        "human_decision_required": True, "funding_authorized": False,
        "external_actions_authorized": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    return RouteBDossier(**body, digest_sha256=_digest(body))

def verify_route_b_dossier(dossier: RouteBDossier) -> bool:
    if not isinstance(dossier, RouteBDossier):
        return False
    try:
        body = asdict(dossier)
        expected = body.pop("digest_sha256", None)
        if dossier.contract != CONTRACT or dossier.route != "B_EXISTING_PRODUCT":
            return False
        if isinstance(dossier.stage, bool) or not isinstance(dossier.stage, int) or dossier.stage not in STAGES:
            return False
        if (not dossier.project_id.strip() or not dossier.request_id.strip()
                or not dossier.product_id.strip() or dossier.stage_name != STAGES[dossier.stage]["name"]):
            return False
        if dossier.previous_stage != dossier.stage - 1 or len(dossier.previous_dossier_digest_sha256) != 64:
            return False
        required = set(STAGES[dossier.stage]["required"])
        if set(dossier.deliverables) != required or set(dossier.deliverable_evidence_refs) != required:
            return False
        if any(not isinstance(v, str) or not v.strip() for v in dossier.deliverables.values()):
            return False
        if any(not _strings(refs, "deliverable_evidence_refs") for refs in dossier.deliverable_evidence_refs.values()):
            return False
        if not dossier.milestones or any(
            not isinstance(m, dict) or not m.get("milestone_id") or not m.get("owner_ref")
            or not m.get("acceptance_criteria") or not m.get("evidence_refs")
            for m in dossier.milestones
        ):
            return False
        conditions = []
        if dossier.unresolved_questions:
            conditions.append("Unresolved questions remain: " + "; ".join(dossier.unresolved_questions))
        if not dossier.evidence:
            conditions.append("No typed evidence register was supplied")
        unverified = [x["evidence_id"] for x in dossier.evidence if x["verification_status"] != "VERIFIED"]
        if unverified:
            conditions.append("Evidence remains unverified: " + ", ".join(unverified))
        expected_status = RouteBStatus.CONDITIONAL.value if conditions else RouteBStatus.READY_FOR_SCC_REVIEW.value
        return (
            dossier.status == expected_status
            and dossier.decision_conditions == conditions
            and dossier.human_decision_required is True
            and dossier.funding_authorized is False
            and dossier.external_actions_authorized is False
            and isinstance(expected, str) and expected == _digest(body)
        )
    except (TypeError, ValueError, AttributeError, KeyError):
        return False

def record_route_b_review(
    dossier: RouteBDossier, *, review_id: str, decision: RouteBDecision,
    reviewer_ref: str, reviewed_digest_sha256: str,
    comments: Sequence[str] = (), conditions: Sequence[str] = (),
) -> RouteBReview:
    if not verify_route_b_dossier(dossier):
        raise RouteBValidationError("Route B dossier is invalid")
    if not isinstance(decision, RouteBDecision):
        raise RouteBValidationError("decision must use RouteBDecision")
    if _required(reviewed_digest_sha256, "reviewed_digest_sha256") != dossier.digest_sha256:
        raise RouteBValidationError("review is not bound to exact dossier digest")
    normalized_comments = _strings(comments, "comments")
    normalized_conditions = _strings(conditions, "conditions")
    if decision in {RouteBDecision.ACCEPTED, RouteBDecision.ACCEPTED_WITH_CONDITIONS}:
        if dossier.status != RouteBStatus.READY_FOR_SCC_REVIEW.value:
            raise RouteBValidationError("only READY_FOR_SCC_REVIEW can be accepted")
    if decision == RouteBDecision.ACCEPTED_WITH_CONDITIONS and not normalized_conditions:
        raise RouteBValidationError("conditional acceptance requires conditions")
    if decision != RouteBDecision.ACCEPTED_WITH_CONDITIONS and normalized_conditions:
        raise RouteBValidationError("conditions require ACCEPTED_WITH_CONDITIONS")
    if decision == RouteBDecision.REJECTED and not normalized_comments:
        raise RouteBValidationError("rejection requires a reason")
    if dossier.stage == 3 and dossier.strategy == InterventionStrategy.CLOSE.value:
        if decision != RouteBDecision.ACCEPTED:
            raise RouteBValidationError("CLOSE requires explicit unconditional SCC acceptance of the closure decision")
    body = {
        "contract": REVIEW_CONTRACT, "review_id": _required(review_id, "review_id"),
        "project_id": dossier.project_id, "request_id": dossier.request_id,
        "product_id": dossier.product_id, "stage": dossier.stage,
        "dossier_digest_sha256": dossier.digest_sha256,
        "decision": decision.value, "reviewer_ref": _required(reviewer_ref, "reviewer_ref"),
        "comments": normalized_comments, "conditions": normalized_conditions,
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
        "funding_authorized": False, "external_actions_authorized": False,
    }
    return RouteBReview(**body, digest_sha256=_digest(body))

def verify_route_b_review(review: RouteBReview, dossier: RouteBDossier) -> bool:
    if not isinstance(review, RouteBReview) or not verify_route_b_dossier(dossier):
        return False
    try:
        body = asdict(review)
        expected = body.pop("digest_sha256", None)
        return (
            review.contract == REVIEW_CONTRACT
            and review.review_id.strip() != ""
            and review.project_id == dossier.project_id
            and review.request_id == dossier.request_id
            and review.product_id == dossier.product_id
            and review.stage == dossier.stage
            and review.dossier_digest_sha256 == dossier.digest_sha256
            and review.decision in {x.value for x in RouteBDecision}
            and isinstance(review.reviewer_ref, str) and bool(review.reviewer_ref.strip())
            and review.funding_authorized is False
            and review.external_actions_authorized is False
            and isinstance(expected, str) and expected == _digest(body)
        )
    except (TypeError, ValueError, AttributeError):
        return False

def _stage_builder(stage: int, data: RouteBInput) -> RouteBDossier:
    if not isinstance(data, RouteBInput) or data.stage != stage:
        raise RouteBValidationError(f"Route B Stage {stage} requires RouteBInput(stage={stage})")
    return build_route_b_dossier(data)

def build_route_b1_diagnosis(data: RouteBInput) -> RouteBDossier:
    return _stage_builder(1, data)

def build_route_b2_assessment(data: RouteBInput) -> RouteBDossier:
    return _stage_builder(2, data)

def build_route_b3_strategy(data: RouteBInput) -> RouteBDossier:
    return _stage_builder(3, data)

def build_route_b4_architecture(data: RouteBInput) -> RouteBDossier:
    return _stage_builder(4, data)

def build_route_b5_execution(data: RouteBInput) -> RouteBDossier:
    return _stage_builder(5, data)

def build_route_b6_acceptance(data: RouteBInput) -> RouteBDossier:
    return _stage_builder(6, data)

def build_route_b7_operations(data: RouteBInput) -> RouteBDossier:
    return _stage_builder(7, data)
