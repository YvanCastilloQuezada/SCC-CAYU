"""Stage 3 product blueprint and SCC review contracts."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, UTC
from enum import Enum
from typing import Any
from collections.abc import Mapping, Sequence
import hashlib
import json

from .preinvestment import (
    PreinvestmentDossier, PreinvestmentReview,
    verify_preinvestment_dossier, verify_preinvestment_review,
)

CONTRACT = "scc.product_blueprint.stage3.v1"
REVIEW_CONTRACT = "scc.product_blueprint.review.v1"


class GateStatus(str, Enum):
    VALIDATED = "VALIDATED"
    CONDITIONAL = "CONDITIONAL"
    FAILED = "FAILED"
    NOT_ASSESSED = "NOT_ASSESSED"


class BlueprintStatus(str, Enum):
    READY_FOR_SCC_REVIEW = "READY_FOR_SCC_REVIEW"
    REVISION_REQUIRED = "REVISION_REQUIRED"
    BLOCKED = "BLOCKED"


class ReviewDecision(str, Enum):
    ACCEPTED = "ACCEPTED"
    ACCEPTED_WITH_CONDITIONS = "ACCEPTED_WITH_CONDITIONS"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class ViabilityAssessment:
    commercial: GateStatus
    technical: GateStatus
    legal: GateStatus
    financial: GateStatus
    committee_recommendation: str
    committee_dossier_ref: str


@dataclass(frozen=True)
class ProductUser:
    segment: str
    problem: str
    desired_outcome: str


@dataclass(frozen=True)
class ProductRequirement:
    requirement_id: str
    description: str
    priority: str
    rationale: str
    acceptance_criteria: tuple[str, ...]
    requirement_type: str = "FUNCTIONAL"
    source_user_segments: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    verification_method: str = ""
    component_refs: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = ()


@dataclass(frozen=True)
class ArchitectureComponent:
    component_id: str
    responsibility: str
    interfaces: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    requirement_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class BlueprintInput:
    project_id: str
    request_id: str
    product_name: str
    problem_statement: str
    value_proposition: str
    target_users: tuple[ProductUser, ...]
    in_scope: tuple[str, ...]
    out_of_scope: tuple[str, ...]
    requirements: tuple[ProductRequirement, ...]
    architecture: tuple[ArchitectureComponent, ...]
    key_user_journeys: tuple[str, ...]
    constraints: tuple[str, ...]
    assumptions: tuple[str, ...]
    risks: tuple[str, ...]
    open_questions: tuple[str, ...]
    preinvestment_dossier: PreinvestmentDossier
    preinvestment_review: PreinvestmentReview
    viability: ViabilityAssessment
    evidence_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class ProductBlueprint:
    contract: str
    project_id: str
    request_id: str
    stage: int
    stage_name: str
    status: str
    product_name: str
    problem_statement: str
    value_proposition: str
    target_users: list[dict[str, str]]
    scope: dict[str, list[str]]
    requirements: list[dict[str, Any]]
    conceptual_architecture: list[dict[str, Any]]
    key_user_journeys: list[str]
    constraints: list[str]
    assumptions: list[str]
    risks: list[str]
    open_questions: list[str]
    viability: dict[str, str]
    evidence_refs: list[str]
    decision_conditions: list[str]
    human_acceptance_required: bool
    funding_authorized: bool
    created_at: str
    digest_sha256: str


@dataclass(frozen=True)
class BlueprintReview:
    contract: str
    review_id: str
    project_id: str
    request_id: str
    blueprint_digest_sha256: str
    decision: str
    reviewer_ref: str
    comments: list[str]
    conditions: list[str]
    reviewed_at: str
    funding_authorized: bool
    digest_sha256: str


class BlueprintValidationError(ValueError):
    """Raised when a Stage 3 contract violates its structural invariants."""


def _required(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BlueprintValidationError(f"{name} is required")
    return value.strip()


def _sequence(values: Any, name: str) -> Sequence[Any]:
    if isinstance(values, (str, bytes, bytearray)) or not isinstance(values, (list, tuple)):
        raise BlueprintValidationError(f"{name} must be a list or tuple")
    return values


def _strings(values: Sequence[str], name: str) -> list[str]:
    result = [_required(item, f"{name}[{index}]") for index, item in enumerate(_sequence(values, name))]
    if len(result) != len(set(result)):
        raise BlueprintValidationError(f"{name} contains duplicate values")
    return result


def _digest(payload: Mapping[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _unique_ids(items: list[dict[str, Any]], key: str, label: str) -> set[str]:
    values = [item[key] for item in items]
    if len(values) != len(set(values)):
        raise BlueprintValidationError(f"duplicate {label}")
    return set(values)


def build_product_blueprint(data: BlueprintInput) -> ProductBlueprint:
    if not isinstance(data, BlueprintInput):
        raise TypeError("data must be BlueprintInput")

    identifiers = {
        name: _required(getattr(data, name), name)
        for name in ("project_id", "request_id", "product_name", "problem_statement", "value_proposition")
    }
    users_in = _sequence(data.target_users, "target_users")
    requirements_in = _sequence(data.requirements, "requirements")
    architecture_in = _sequence(data.architecture, "architecture")
    if not users_in or not requirements_in or not architecture_in:
        raise BlueprintValidationError("target_users, requirements and architecture cannot be empty")
    if not isinstance(data.viability, ViabilityAssessment):
        raise BlueprintValidationError("viability assessment is required")

    if not verify_preinvestment_dossier(data.preinvestment_dossier):
        raise BlueprintValidationError("a valid Stage 2 pre-investment dossier is required")
    if not verify_preinvestment_review(data.preinvestment_review, data.preinvestment_dossier):
        raise BlueprintValidationError("a valid SCC review for the Stage 2 dossier is required")
    if data.preinvestment_review.decision != "APPROVED":
        raise BlueprintValidationError("Stage 2 must be explicitly APPROVED by SCC before Stage 3")
    if data.preinvestment_dossier.status != "READY_FOR_SCC_DECISION":
        raise BlueprintValidationError("Stage 2 dossier is not ready for SCC approval")
    if data.preinvestment_dossier.project_id != identifiers["project_id"] or data.preinvestment_dossier.request_id != identifiers["request_id"]:
        raise BlueprintValidationError("Stage 2 project/request identifiers do not match")
    assessment = data.viability
    recommendation = _required(assessment.committee_recommendation, "committee_recommendation").upper()
    if recommendation != data.preinvestment_dossier.committee_recommendation:
        raise BlueprintValidationError("Stage 3 committee recommendation differs from approved Stage 2")
    if _required(assessment.committee_dossier_ref, "committee_dossier_ref") != data.preinvestment_dossier.digest_sha256:
        raise BlueprintValidationError("Stage 3 must reference the exact approved Stage 2 dossier digest")
    for dimension in ("commercial", "technical", "legal", "financial"):
        expected_status = GateStatus(data.preinvestment_dossier.assessments[dimension]["status"])
        if getattr(assessment, dimension) != expected_status:
            raise BlueprintValidationError(f"{dimension} viability differs from approved Stage 2 assessment")
    if recommendation not in {"GO", "PIVOT", "NO_GO"}:
        raise BlueprintValidationError("committee recommendation must be GO, PIVOT or NO_GO")
    dossier_ref = _required(assessment.committee_dossier_ref, "committee_dossier_ref")
    conditions: list[str] = []
    viability: dict[str, str] = {}
    for name in ("commercial", "technical", "legal", "financial"):
        gate = getattr(assessment, name)
        if not isinstance(gate, GateStatus):
            raise BlueprintValidationError(f"{name} viability must use GateStatus")
        viability[name] = gate.value
        if gate != GateStatus.VALIDATED:
            conditions.append(f"{name.upper()} viability is {gate.value}")

    if recommendation == "NO_GO":
        status = BlueprintStatus.BLOCKED
        conditions.append("Preinvestment committee recommendation is NO_GO")
    elif recommendation == "PIVOT":
        status = BlueprintStatus.REVISION_REQUIRED
        conditions.append("Preinvestment committee requires a pivot")
    elif conditions:
        status = BlueprintStatus.REVISION_REQUIRED
    else:
        status = BlueprintStatus.READY_FOR_SCC_REVIEW

    users: list[dict[str, str]] = []
    for index, user in enumerate(users_in):
        if not isinstance(user, ProductUser):
            raise BlueprintValidationError(f"target_users[{index}] must be ProductUser")
        users.append({
            "segment": _required(user.segment, f"target_users[{index}].segment"),
            "problem": _required(user.problem, f"target_users[{index}].problem"),
            "desired_outcome": _required(user.desired_outcome, f"target_users[{index}].desired_outcome"),
        })
    user_segments = _unique_ids(users, "segment", "target user segments")

    requirements: list[dict[str, Any]] = []
    for index, req in enumerate(requirements_in):
        if not isinstance(req, ProductRequirement):
            raise BlueprintValidationError(f"requirements[{index}] must be ProductRequirement")
        rid = _required(req.requirement_id, "requirement_id")
        priority = _required(req.priority, f"{rid}.priority").upper()
        if priority not in {"MUST", "SHOULD", "COULD", "WONT"}:
            raise BlueprintValidationError(f"{rid}.priority must be MUST/SHOULD/COULD/WONT")
        req_type = _required(req.requirement_type, f"{rid}.requirement_type").upper()
        if req_type not in {"FUNCTIONAL", "NON_FUNCTIONAL"}:
            raise BlueprintValidationError(f"{rid}.requirement_type must be FUNCTIONAL or NON_FUNCTIONAL")
        criteria = _strings(req.acceptance_criteria, f"{rid}.acceptance_criteria")
        if not criteria:
            raise BlueprintValidationError(f"{rid} requires acceptance criteria")
        source_segments = _strings(req.source_user_segments, f"{rid}.source_user_segments")
        unknown_segments = set(source_segments) - user_segments
        if unknown_segments:
            raise BlueprintValidationError(f"{rid} references unknown user segments: {sorted(unknown_segments)}")
        req_evidence = _strings(req.evidence_refs, f"{rid}.evidence_refs")
        verification_method = (
            _required(req.verification_method, f"{rid}.verification_method")
            if req.verification_method else ""
        )
        component_refs = _strings(req.component_refs, f"{rid}.component_refs")
        depends_on = _strings(req.depends_on, f"{rid}.depends_on")
        requirements.append({
            "requirement_id": rid,
            "description": _required(req.description, f"{rid}.description"),
            "priority": priority,
            "requirement_type": req_type,
            "rationale": _required(req.rationale, f"{rid}.rationale"),
            "acceptance_criteria": criteria,
            "source_user_segments": source_segments,
            "evidence_refs": req_evidence,
            "verification_method": verification_method,
            "component_refs": component_refs,
            "depends_on": depends_on,
        })
    requirement_ids = _unique_ids(requirements, "requirement_id", "requirement_id")
    requirement_map = {item["requirement_id"]: set(item["depends_on"]) for item in requirements}
    for requirement in requirements:
        rid = requirement["requirement_id"]
        unknown_dependencies = requirement_map[rid] - requirement_ids
        if unknown_dependencies:
            raise BlueprintValidationError(
                f"{rid} depends on unknown requirements: {sorted(unknown_dependencies)}"
            )

    visiting_requirements: set[str] = set()
    visited_requirements: set[str] = set()

    def visit_requirement(requirement_id: str) -> None:
        if requirement_id in visiting_requirements:
            raise BlueprintValidationError(
                f"requirement dependency cycle detected at {requirement_id}"
            )
        if requirement_id in visited_requirements:
            return
        visiting_requirements.add(requirement_id)
        for dependency in sorted(requirement_map[requirement_id]):
            visit_requirement(dependency)
        visiting_requirements.remove(requirement_id)
        visited_requirements.add(requirement_id)

    for requirement_id in sorted(requirement_map):
        visit_requirement(requirement_id)

    components: list[dict[str, Any]] = []
    for index, comp in enumerate(architecture_in):
        if not isinstance(comp, ArchitectureComponent):
            raise BlueprintValidationError(f"architecture[{index}] must be ArchitectureComponent")
        components.append({
            "component_id": _required(comp.component_id, "component_id"),
            "responsibility": _required(comp.responsibility, f"{comp.component_id}.responsibility"),
            "interfaces": _strings(comp.interfaces, f"{comp.component_id}.interfaces"),
            "dependencies": _strings(comp.dependencies, f"{comp.component_id}.dependencies"),
            "requirement_ids": _strings(comp.requirement_ids, f"{comp.component_id}.requirement_ids"),
        })
    component_ids = _unique_ids(components, "component_id", "architecture component")
    for requirement in requirements:
        unknown_components = set(requirement["component_refs"]) - component_ids
        if unknown_components:
            raise BlueprintValidationError(
                f"{requirement['requirement_id']} references unknown architecture components: {sorted(unknown_components)}"
            )
    dependency_map = {item["component_id"]: set(item["dependencies"]) for item in components}
    for component in components:
        cid = component["component_id"]
        unknown_deps = dependency_map[cid] - component_ids
        if unknown_deps:
            raise BlueprintValidationError(f"{cid} has unknown dependencies: {sorted(unknown_deps)}")
        unknown_reqs = set(component["requirement_ids"]) - requirement_ids
        if unknown_reqs:
            raise BlueprintValidationError(f"{cid} traces unknown requirements: {sorted(unknown_reqs)}")

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(component_id: str) -> None:
        if component_id in visiting:
            raise BlueprintValidationError(f"architecture dependency cycle detected at {component_id}")
        if component_id in visited:
            return
        visiting.add(component_id)
        for dependency in sorted(dependency_map[component_id]):
            visit(dependency)
        visiting.remove(component_id)
        visited.add(component_id)

    for component_id in sorted(dependency_map):
        visit(component_id)

    in_scope = _strings(data.in_scope, "in_scope")
    out_scope = _strings(data.out_of_scope, "out_of_scope")
    overlap = set(in_scope) & set(out_scope)
    if overlap:
        raise BlueprintValidationError(f"scope items cannot be both in and out of scope: {sorted(overlap)}")

    body = {
        "contract": CONTRACT,
        **identifiers,
        "stage": 3,
        "stage_name": "product_preliminary_design",
        "status": status.value,
        "target_users": users,
        "scope": {"in_scope": in_scope, "out_of_scope": out_scope},
        "requirements": requirements,
        "conceptual_architecture": components,
        "key_user_journeys": _strings(data.key_user_journeys, "key_user_journeys"),
        "constraints": _strings(data.constraints, "constraints"),
        "assumptions": _strings(data.assumptions, "assumptions"),
        "risks": _strings(data.risks, "risks"),
        "open_questions": _strings(data.open_questions, "open_questions"),
        "viability": {
            **viability,
            "committee_recommendation": recommendation,
            "committee_dossier_ref": dossier_ref,
        },
        "evidence_refs": _strings(data.evidence_refs, "evidence_refs"),
        "decision_conditions": conditions,
        "human_acceptance_required": True,
        "funding_authorized": False,
        "created_at": datetime.now(UTC).isoformat(),
    }
    return ProductBlueprint(**body, digest_sha256=_digest(body))


def verify_product_blueprint(blueprint: ProductBlueprint) -> bool:
    if not isinstance(blueprint, ProductBlueprint):
        return False
    try:
        body = asdict(blueprint)
        expected = body.pop("digest_sha256", None)
        return isinstance(expected, str) and expected == _digest(body)
    except (TypeError, ValueError):
        return False


def record_blueprint_review(
    blueprint: ProductBlueprint,
    *,
    review_id: str,
    decision: ReviewDecision,
    reviewer_ref: str,
    comments: Sequence[str] = (),
    conditions: Sequence[str] = (),
    reviewed_digest_sha256: str,
) -> BlueprintReview:
    """Create an SCC review record bound to the exact blueprint digest.

    reviewer_ref is an identity reference supplied by SCC's trusted authorization
    boundary; this package does not authenticate the reviewer or grant permissions.
    """
    if not verify_product_blueprint(blueprint):
        raise BlueprintValidationError("blueprint digest is invalid")
    if not isinstance(decision, ReviewDecision):
        raise BlueprintValidationError("decision must use ReviewDecision")
    if _required(reviewed_digest_sha256, "reviewed_digest_sha256") != blueprint.digest_sha256:
        raise BlueprintValidationError("review is not bound to the current blueprint version")
    if decision in {ReviewDecision.ACCEPTED, ReviewDecision.ACCEPTED_WITH_CONDITIONS}:
        if blueprint.status != BlueprintStatus.READY_FOR_SCC_REVIEW.value:
            raise BlueprintValidationError("only a READY_FOR_SCC_REVIEW blueprint can be accepted")
    normalized_comments = _strings(comments, "comments")
    normalized_conditions = _strings(conditions, "conditions")
    if decision == ReviewDecision.ACCEPTED_WITH_CONDITIONS and not normalized_conditions:
        raise BlueprintValidationError("conditional acceptance requires at least one condition")
    if decision != ReviewDecision.ACCEPTED_WITH_CONDITIONS and normalized_conditions:
        raise BlueprintValidationError("conditions are only valid for ACCEPTED_WITH_CONDITIONS")
    if decision == ReviewDecision.REJECTED and not normalized_comments:
        raise BlueprintValidationError("rejection requires a reason in comments")

    body = {
        "contract": REVIEW_CONTRACT,
        "review_id": _required(review_id, "review_id"),
        "project_id": blueprint.project_id,
        "request_id": blueprint.request_id,
        "blueprint_digest_sha256": blueprint.digest_sha256,
        "decision": decision.value,
        "reviewer_ref": _required(reviewer_ref, "reviewer_ref"),
        "comments": normalized_comments,
        "conditions": normalized_conditions,
        "reviewed_at": datetime.now(UTC).isoformat(),
        "funding_authorized": False,
    }
    return BlueprintReview(**body, digest_sha256=_digest(body))


def verify_blueprint_review(review: BlueprintReview, blueprint: ProductBlueprint) -> bool:
    if not isinstance(review, BlueprintReview) or not verify_product_blueprint(blueprint):
        return False
    try:
        body = asdict(review)
        expected = body.pop("digest_sha256", None)
        return (
            review.contract == REVIEW_CONTRACT
            and review.project_id == blueprint.project_id
            and review.request_id == blueprint.request_id
            and review.blueprint_digest_sha256 == blueprint.digest_sha256
            and review.funding_authorized is False
            and isinstance(expected, str)
            and expected == _digest(body)
        )
    except (TypeError, ValueError):
        return False


def verify_product_blueprint_payload(payload: Mapping[str, Any]) -> bool:
    """Verify a serialized blueprint payload without trusting its dataclass wrapper."""
    if not isinstance(payload, Mapping):
        return False
    try:
        body = dict(payload)
        expected = body.pop("digest_sha256", None)
        return (
            body.get("contract") == CONTRACT
            and isinstance(expected, str)
            and expected == _digest(body)
        )
    except (TypeError, ValueError):
        return False


def blueprint_to_dict(blueprint: ProductBlueprint) -> dict[str, Any]:
    if not isinstance(blueprint, ProductBlueprint):
        raise TypeError("blueprint must be ProductBlueprint")
    if not verify_product_blueprint(blueprint):
        raise BlueprintValidationError("cannot serialize a blueprint with an invalid digest")
    return asdict(blueprint)


def blueprint_review_to_dict(review: BlueprintReview) -> dict[str, Any]:
    if not isinstance(review, BlueprintReview):
        raise TypeError("review must be BlueprintReview")
    return asdict(review)
