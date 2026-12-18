"""Stage 3 — Product preliminary design (anteproyecto de producto)."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Mapping, Sequence
import hashlib, json

CONTRACT = "scc.product_blueprint.stage3.v1"

class GateStatus(str, Enum):
    VALIDATED = "VALIDATED"
    CONDITIONAL = "CONDITIONAL"
    FAILED = "FAILED"
    NOT_ASSESSED = "NOT_ASSESSED"

class BlueprintStatus(str, Enum):
    READY_FOR_SCC_REVIEW = "READY_FOR_SCC_REVIEW"
    REVISION_REQUIRED = "REVISION_REQUIRED"
    BLOCKED = "BLOCKED"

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

@dataclass(frozen=True)
class ArchitectureComponent:
    component_id: str
    responsibility: str
    interfaces: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()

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

class BlueprintValidationError(ValueError):
    pass

def _required(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BlueprintValidationError(f"{name} is required")
    return value.strip()

def _strings(values: Sequence[str], name: str) -> list[str]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise BlueprintValidationError(f"{name} must be a sequence of strings")
    result = []
    for item in values:
        if not isinstance(item, str) or not item.strip():
            raise BlueprintValidationError(f"{name} contains an empty or non-string item")
        result.append(item.strip())
    return result

def _digest(payload: Mapping[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def build_product_blueprint(data: BlueprintInput) -> ProductBlueprint:
    if not isinstance(data, BlueprintInput):
        raise TypeError("data must be BlueprintInput")
    for name in ("project_id", "request_id", "product_name", "problem_statement", "value_proposition"):
        _required(getattr(data, name), name)
    if not data.target_users or not data.requirements or not data.architecture:
        raise BlueprintValidationError("target_users, requirements and architecture cannot be empty")
    assessment = data.viability
    if not isinstance(assessment, ViabilityAssessment):
        raise BlueprintValidationError("viability assessment is required")
    recommendation = str(assessment.committee_recommendation).upper()
    if recommendation not in {"GO", "PIVOT", "NO_GO"}:
        raise BlueprintValidationError("committee recommendation must be GO, PIVOT or NO_GO")
    dossier_ref = _required(assessment.committee_dossier_ref, "committee_dossier_ref")
    conditions = []
    for name in ("commercial", "technical", "legal", "financial"):
        status = getattr(assessment, name)
        if not isinstance(status, GateStatus):
            raise BlueprintValidationError(f"{name} viability must use GateStatus")
        if status != GateStatus.VALIDATED:
            conditions.append(f"{name.upper()} viability is {status.value}")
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

    users = [{"segment": _required(x.segment, "user.segment"),
              "problem": _required(x.problem, "user.problem"),
              "desired_outcome": _required(x.desired_outcome, "user.desired_outcome")}
             for x in data.target_users]
    requirements, req_ids = [], set()
    for req in data.requirements:
        rid = _required(req.requirement_id, "requirement_id")
        if rid in req_ids:
            raise BlueprintValidationError(f"duplicate requirement_id: {rid}")
        req_ids.add(rid)
        priority = _required(req.priority, f"{rid}.priority").upper()
        if priority not in {"MUST", "SHOULD", "COULD", "WONT"}:
            raise BlueprintValidationError(f"{rid}.priority must be MUST/SHOULD/COULD/WONT")
        req_type = _required(req.requirement_type, f"{rid}.requirement_type").upper()
        if req_type not in {"FUNCTIONAL", "NON_FUNCTIONAL"}:
            raise BlueprintValidationError(f"{rid}.requirement_type must be FUNCTIONAL or NON_FUNCTIONAL")
        criteria = _strings(req.acceptance_criteria, f"{rid}.acceptance_criteria")
        if not criteria:
            raise BlueprintValidationError(f"{rid} requires acceptance criteria")
        requirements.append({"requirement_id": rid, "description": _required(req.description, rid),
            "priority": priority, "requirement_type": req_type,
            "rationale": _required(req.rationale, f"{rid}.rationale"),
            "acceptance_criteria": criteria})

    components, component_ids = [], set()
    for comp in data.architecture:
        cid = _required(comp.component_id, "component_id")
        if cid in component_ids:
            raise BlueprintValidationError(f"duplicate architecture component: {cid}")
        component_ids.add(cid)
        components.append({"component_id": cid, "responsibility": _required(comp.responsibility, cid),
            "interfaces": _strings(comp.interfaces, f"{cid}.interfaces"),
            "dependencies": _strings(comp.dependencies, f"{cid}.dependencies")})
    dependency_map = {comp["component_id"]: set(comp["dependencies"]) for comp in components}
    for comp in components:
        unknown = dependency_map[comp["component_id"]] - component_ids
        if unknown:
            raise BlueprintValidationError(f"{comp['component_id']} has unknown dependencies: {sorted(unknown)}")

    visiting, visited = set(), set()
    def visit(component_id: str) -> None:
        if component_id in visiting:
            raise BlueprintValidationError(f"architecture dependency cycle detected at {component_id}")
        if component_id in visited:
            return
        visiting.add(component_id)
        for dependency in dependency_map[component_id]:
            visit(dependency)
        visiting.remove(component_id)
        visited.add(component_id)
    for component_id in dependency_map:
        visit(component_id)

    body = {"contract": CONTRACT, "project_id": data.project_id.strip(), "request_id": data.request_id.strip(),
        "stage": 3, "stage_name": "product_preliminary_design", "status": status.value,
        "product_name": data.product_name.strip(), "problem_statement": data.problem_statement.strip(),
        "value_proposition": data.value_proposition.strip(), "target_users": users,
        "scope": {"in_scope": _strings(data.in_scope, "in_scope"),
                  "out_of_scope": _strings(data.out_of_scope, "out_of_scope")},
        "requirements": requirements, "conceptual_architecture": components,
        "key_user_journeys": _strings(data.key_user_journeys, "key_user_journeys"),
        "constraints": _strings(data.constraints, "constraints"),
        "assumptions": _strings(data.assumptions, "assumptions"),
        "risks": _strings(data.risks, "risks"),
        "open_questions": _strings(data.open_questions, "open_questions"),
        "viability": {"commercial": assessment.commercial.value, "technical": assessment.technical.value,
            "legal": assessment.legal.value, "financial": assessment.financial.value,
            "committee_recommendation": recommendation, "committee_dossier_ref": dossier_ref},
        "evidence_refs": _strings(data.evidence_refs, "evidence_refs"),
        "decision_conditions": conditions, "human_acceptance_required": True,
        "funding_authorized": False, "created_at": datetime.now(timezone.utc).isoformat()}
    return ProductBlueprint(**body, digest_sha256=_digest(body))

def verify_product_blueprint(blueprint: ProductBlueprint) -> bool:
    if not isinstance(blueprint, ProductBlueprint):
        return False
    body = asdict(blueprint)
    expected = body.pop("digest_sha256", None)
    return isinstance(expected, str) and expected == _digest(body)

def blueprint_to_dict(blueprint: ProductBlueprint) -> dict[str, Any]:
    if not isinstance(blueprint, ProductBlueprint):
        raise TypeError("blueprint must be ProductBlueprint")
    return asdict(blueprint)
