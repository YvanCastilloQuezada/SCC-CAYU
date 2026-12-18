"""Route B contracts for intervention of an existing product.

Route B is intentionally separate from Route A. These contracts capture evidence,
decisions and change-control boundaries; they do not inspect repositories, run tests,
migrate data, deploy software or authenticate SCC reviewers.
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

STAGE_DEFINITIONS: dict[int, dict[str, Any]] = {
    1: {"name": "diagnosis", "title": "Diagnóstico y descubrimiento",
        "deliverables": ("product_identity", "repository_inventory", "code_and_dependency_inventory",
            "architecture_and_integrations", "functionality_and_user_flows", "data_inventory",
            "users_roles_and_permissions", "infrastructure_and_environments", "operations_baseline",
            "documentation_and_test_inventory", "evidence_register", "unknowns_and_initial_risks")},
    2: {"name": "assessment", "title": "Evaluación de estado y viabilidad",
        "deliverables": ("code_quality_and_technical_debt", "architecture_health", "security_assessment",
            "data_quality_and_integrity", "test_reliability", "operational_recoverability",
            "cost_and_vendor_assessment", "commercial_value_and_adoption", "viability_by_dimension",
            "risk_register", "health_matrix", "intervention_scenarios")},
    3: {"name": "intervention_strategy", "title": "Estrategia de intervención",
        "deliverables": ("options_compared", "selected_strategy", "rejected_options_and_reasons",
            "component_disposition", "scope_and_exclusions", "cost_benefit_assessment",
            "continuity_and_reversibility", "success_criteria", "human_decisions_required")},
    4: {"name": "target_architecture_plan", "title": "Arquitectura y plan objetivo",
        "deliverables": ("current_and_target_architecture", "gap_matrix", "requirements_baseline",
            "data_migration_and_rollback_strategy", "api_and_integration_contracts", "work_breakdown",
            "milestones_and_owners", "test_and_acceptance_plan", "transition_and_deployment_plan",
            "resources_budget_estimate_and_residual_risks")},
    5: {"name": "controlled_execution", "title": "Ejecución controlada",
        "deliverables": ("change_register", "source_and_configuration_changes", "data_and_migration_changes",
            "integration_changes", "executed_test_results", "security_findings_and_remediation",
            "backup_and_rollback_records", "execution_log_and_version_map", "residual_defects")},
    6: {"name": "validation_acceptance", "title": "Validación y aceptación",
        "deliverables": ("unit_integration_system_and_regression_tests", "security_validation",
            "data_reconciliation", "performance_and_capacity_results", "interface_compatibility",
            "backup_recovery_and_rollback_test", "user_acceptance", "residual_risk_register",
            "acceptance_recommendation")},
    7: {"name": "operations_evolution", "title": "Operación y evolución",
        "deliverables": ("accepted_release_baseline", "service_ownership_and_runbooks",
            "slos_slas_and_monitoring", "incident_and_customer_support", "maintenance_and_security",
            "backup_and_recovery_operations", "cost_and_service_metrics", "evolution_backlog",
            "next_review_or_lifecycle_decision")},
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
    observed_at: str
    method: str
    verification_status: str
    limitations: tuple[str, ...] = ()

@dataclass(frozen=True)
class RouteBFinding:
    finding_id: str
    title: str
    description: str
    severity: str
    confidence: str
    impact: str
    evidence_ids: tuple[str, ...]
    component_ref: str = ""

@dataclass(frozen=True)
class RouteBChange:
    change_id: str
    description: str
    component_ref: str
    baseline_version: str
    resulting_version: str
    owner_ref: str
    affected_assets: tuple[str, ...]
    test_evidence_refs: tuple[str, ...]
    rollback_ref: str
    external_effect: bool = False

@dataclass(frozen=True)
class RouteBInput:
    stage: int
    project_id: str
    request_id: str
    product_id: str
    product_version: str
    previous_dossier: Any
    previous_review: Any
    deliverables: Mapping[str, str]
    deliverable_evidence_refs: Mapping[str, Sequence[str]]
    findings: tuple[RouteBFinding, ...] = ()
    evidence: tuple[RouteBEvidence, ...] = ()
    changes: tuple[RouteBChange, ...] = ()
    validated_change_ids: tuple[str, ...] = ()
    risks: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    unresolved_questions: tuple[str, ...] = ()
    acceptance_criteria: tuple[str, ...] = ()
    selected_strategy: str = ""
    human_authorization_refs: tuple[str, ...] = ()

@dataclass(frozen=True)
class RouteBDossier:
    contract: str
    project_id: str
    request_id: str
    product_id: str
    product_version: str
    stage: int
    stage_name: str
    title: str
    status: str
    previous_stage: int
    previous_dossier_digest_sha256: str
    deliverables: dict[str, str]
    deliverable_evidence_refs: dict[str, list[str]]
    findings: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    changes: list[dict[str, Any]]
    validated_change_ids: list[str]
    risks: list[str]
    dependencies: list[str]
    unresolved_questions: list[str]
    acceptance_criteria: list[str]
    selected_strategy: str
    human_authorization_refs: list[str]
    read_only_diagnosis: bool
    funding_authorized: bool
    external_actions_authorized: bool
    human_decision_required: bool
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
    """Route B stage or review contract violation."""

def _required(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RouteBValidationError(f"{name} is required")
    return value.strip()

def _valid_iso_datetime(value: str, field: str) -> str:
    normalized = _required(value, field)
    try:
        parsed = datetime.fromisoformat(normalized)
    except (TypeError, ValueError) as exc:
        raise RouteBValidationError(f"{field} must be an ISO-8601 datetime with timezone") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise RouteBValidationError(f"{field} must include an explicit timezone")
    return normalized

def _deliverable_text(value: Any, name: str) -> str:
    text = _required(value, name)
    normalized = text.casefold().strip(" .:-_")
    if len(text) < 24 or normalized in {"tbd", "todo", "pending", "n/a", "na", "not applicable", "to be defined"}:
        raise RouteBValidationError(f"{name} must contain substantive content, not a placeholder")
    return text

def _strings(values: Sequence[str], name: str, required: bool = False) -> list[str]:
    if isinstance(values, (str, bytes, bytearray)) or not isinstance(values, (list, tuple)):
        raise RouteBValidationError(f"{name} must be a list or tuple")
    result = [_required(v, f"{name}[{i}]") for i, v in enumerate(values)]
    if len(result) != len(set(result)):
        raise RouteBValidationError(f"{name} contains duplicates")
    if required and not result:
        raise RouteBValidationError(f"{name} cannot be empty")
    return result

def _digest(value: Mapping[str, Any]) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def _verify_predecessor(data: RouteBInput) -> tuple[int, str]:
    if data.stage == 1:
        if data.previous_dossier is not None or data.previous_review is not None:
            raise RouteBValidationError("B1 must start a new Route B chain")
        return 0, "0" * 64
    previous, review = data.previous_dossier, data.previous_review
    if not verify_route_b_dossier(previous) or not verify_route_b_review(review, previous):
        raise RouteBValidationError(f"B{data.stage-1} dossier and SCC review must be valid")
    if previous.stage != data.stage - 1 or review.stage != data.stage - 1:
        raise RouteBValidationError(f"B{data.stage} requires B{data.stage-1}; skipping stages is forbidden")
    if previous.status != RouteBStatus.READY_FOR_SCC_REVIEW.value:
        raise RouteBValidationError("previous stage is not READY_FOR_SCC_REVIEW")
    if review.decision != RouteBDecision.ACCEPTED.value:
        raise RouteBValidationError("previous stage requires exact SCC ACCEPTED decision")
    if (previous.project_id, previous.request_id, previous.product_id) != (
        data.project_id, data.request_id, data.product_id
    ):
        raise RouteBValidationError("previous stage project/request/product identity mismatch")
    return previous.stage, previous.digest_sha256

def build_route_b_dossier(data: RouteBInput) -> RouteBDossier:
    if not isinstance(data, RouteBInput):
        raise TypeError("data must be RouteBInput")
    if isinstance(data.stage, bool) or not isinstance(data.stage, int) or data.stage not in STAGE_DEFINITIONS:
        raise RouteBValidationError("stage must be an integer from 1 through 7")
    identifiers = {
        key: _required(getattr(data, key), key)
        for key in ("project_id", "request_id", "product_id", "product_version")
    }
    previous_stage, previous_digest = _verify_predecessor(data)
    expected = set(STAGE_DEFINITIONS[data.stage]["deliverables"])
    if not isinstance(data.deliverables, Mapping) or set(data.deliverables) != expected:
        raise RouteBValidationError("deliverables must contain exactly the required stage outputs")
    deliverables = {k: _deliverable_text(data.deliverables[k], f"deliverables.{k}")
                    for k in STAGE_DEFINITIONS[data.stage]["deliverables"]}
    if not isinstance(data.deliverable_evidence_refs, Mapping) or set(data.deliverable_evidence_refs) != expected:
        raise RouteBValidationError("each required deliverable must have an evidence-reference entry")
    deliverable_evidence = {k: _strings(data.deliverable_evidence_refs[k], f"evidence.{k}", required=True)
                            for k in STAGE_DEFINITIONS[data.stage]["deliverables"]}

    if not isinstance(data.evidence, (list, tuple)):
        raise RouteBValidationError("evidence must be a list or tuple")
    evidence: list[dict[str, Any]] = []
    evidence_ids: set[str] = set()
    evidence_source_refs: set[str] = set()
    for item in data.evidence:
        if not isinstance(item, RouteBEvidence):
            raise RouteBValidationError("evidence entries must be RouteBEvidence")
        eid = _required(item.evidence_id, "evidence_id")
        if eid in evidence_ids:
            raise RouteBValidationError(f"duplicate evidence_id: {eid}")
        evidence_ids.add(eid)
        source_ref = _required(item.source_ref, f"{eid}.source_ref")
        if source_ref in evidence_source_refs:
            raise RouteBValidationError(f"duplicate evidence source_ref: {source_ref}")
        evidence_source_refs.add(source_ref)
        observed_at = _valid_iso_datetime(item.observed_at, f"{eid}.observed_at")
        status = _required(item.verification_status, f"{eid}.verification_status").upper()
        if status not in {"VERIFIED", "DECLARED_UNVERIFIED", "NOT_VERIFIABLE"}:
            raise RouteBValidationError(f"{eid}.verification_status is invalid")
        evidence.append({
            "evidence_id": eid, "claim": _required(item.claim, f"{eid}.claim"),
            "source_ref": source_ref,
            "observed_at": observed_at, "method": _required(item.method, f"{eid}.method"),
            "verification_status": status, "limitations": _strings(item.limitations, f"{eid}.limitations"),
        })

    findings: list[dict[str, Any]] = []
    finding_ids: set[str] = set()
    for item in data.findings:
        if not isinstance(item, RouteBFinding):
            raise RouteBValidationError("findings entries must be RouteBFinding")
        fid = _required(item.finding_id, "finding_id")
        if fid in finding_ids:
            raise RouteBValidationError(f"duplicate finding_id: {fid}")
        finding_ids.add(fid)
        refs = _strings(item.evidence_ids, f"{fid}.evidence_ids")
        if set(refs) - evidence_ids:
            raise RouteBValidationError(f"{fid} references unknown evidence IDs")
        severity = _required(item.severity, f"{fid}.severity").upper()
        confidence = _required(item.confidence, f"{fid}.confidence").upper()
        if severity not in {"CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"}:
            raise RouteBValidationError(f"{fid}.severity is invalid")
        if confidence not in {"HIGH", "MEDIUM", "LOW", "UNKNOWN"}:
            raise RouteBValidationError(f"{fid}.confidence is invalid")
        findings.append({
            "finding_id": fid, "title": _required(item.title, f"{fid}.title"),
            "description": _required(item.description, f"{fid}.description"),
            "severity": severity, "confidence": confidence,
            "impact": _required(item.impact, f"{fid}.impact"),
            "evidence_ids": refs, "component_ref": _required(item.component_ref, f"{fid}.component_ref") if item.component_ref else "",
        })

    evidence_sources = {item["source_ref"] for item in evidence}
    evidence_ids_set = {item["evidence_id"] for item in evidence}
    for deliverable, refs in deliverable_evidence.items():
        if set(refs) - evidence_sources - evidence_ids_set:
            raise RouteBValidationError(
                f"deliverable {deliverable} references evidence that is not present in the evidence register"
            )

    changes: list[dict[str, Any]] = []
    change_ids: set[str] = set()
    for item in data.changes:
        if not isinstance(item, RouteBChange):
            raise RouteBValidationError("changes entries must be RouteBChange")
        cid = _required(item.change_id, "change_id")
        if cid in change_ids:
            raise RouteBValidationError(f"duplicate change_id: {cid}")
        change_ids.add(cid)
        affected_assets = _strings(item.affected_assets, f"{cid}.affected_assets", required=True)
        test_evidence_refs = _strings(item.test_evidence_refs, f"{cid}.test_evidence_refs")
        if not test_evidence_refs:
            raise RouteBValidationError(f"{cid} requires test evidence references")
        rollback_ref = _required(item.rollback_ref, f"{cid}.rollback_ref")
        if not isinstance(item.external_effect, bool):
            raise RouteBValidationError(f"{cid}.external_effect must be boolean")
        changes.append({
            "change_id": cid, "description": _required(item.description, f"{cid}.description"),
            "component_ref": _required(item.component_ref, f"{cid}.component_ref"),
            "baseline_version": _required(item.baseline_version, f"{cid}.baseline_version"),
            "resulting_version": _required(item.resulting_version, f"{cid}.resulting_version"),
            "owner_ref": _required(item.owner_ref, f"{cid}.owner_ref"),
            "affected_assets": affected_assets, "test_evidence_refs": test_evidence_refs,
            "rollback_ref": rollback_ref, "external_effect": item.external_effect,
        })

    strategy = data.selected_strategy.strip().upper()
    if data.stage == 3:
        if strategy not in {item.value for item in InterventionStrategy}:
            raise RouteBValidationError("B3 requires a valid selected intervention strategy")
    elif strategy and strategy not in {item.value for item in InterventionStrategy}:
        raise RouteBValidationError("selected_strategy is invalid")
    if data.stage == 1 and (data.changes or data.human_authorization_refs):
        raise RouteBValidationError("B1 is read-only and cannot contain changes or execution authorizations")
    if data.stage == 5 and not changes:
        raise RouteBValidationError("B5 requires at least one explicitly registered change")
    if data.stage != 5 and changes:
        raise RouteBValidationError("change execution records are only valid in B5")
    if data.stage == 6 and data.changes:
        raise RouteBValidationError("B6 validates changes; it does not execute new changes")
    if data.stage == 6 and data.acceptance_criteria == ():
        raise RouteBValidationError("B6 requires explicit validation acceptance criteria")
    validated_change_ids = _strings(data.validated_change_ids, "validated_change_ids")
    if data.stage == 6:
        if data.previous_dossier is None or not data.previous_dossier.changes:
            raise RouteBValidationError("B6 requires a non-empty B5 change set to validate")
        expected_change_ids = {item["change_id"] for item in data.previous_dossier.changes}
        if set(validated_change_ids) != expected_change_ids:
            raise RouteBValidationError("B6 must explicitly validate every B5 change exactly once")
    elif validated_change_ids:
        raise RouteBValidationError("validated_change_ids is only valid in B6")
    if data.stage == 7 and not data.acceptance_criteria:
        raise RouteBValidationError("B7 requires operational acceptance criteria")
    if any(item["external_effect"] for item in changes) and not data.human_authorization_refs:
        raise RouteBValidationError("external-effect changes require explicit authorization references")
    risks = _strings(data.risks, "risks")
    dependencies = _strings(data.dependencies, "dependencies")
    unresolved = _strings(data.unresolved_questions, "unresolved_questions")
    acceptance = _strings(data.acceptance_criteria, "acceptance_criteria")
    evidence_status_unverified = any(x["verification_status"] != "VERIFIED" for x in evidence)
    verified_evidence_refs = {
        ref for item in evidence if item["verification_status"] == "VERIFIED"
        for ref in (item["source_ref"], item["evidence_id"])
    }
    changes_evidence_unverified = any(
        ref not in verified_evidence_refs
        for change in changes for ref in change["test_evidence_refs"]
    )
    conditions = []
    if unresolved:
        conditions.append("Unresolved questions remain")
    if evidence_status_unverified:
        conditions.append("Evidence contains unverified or unverifiable records")
    if data.stage == 5 and changes_evidence_unverified:
        conditions.append("B5 test evidence must resolve to VERIFIED evidence records")
    if any(x["severity"] == "CRITICAL" for x in findings) and data.stage in {1, 2, 3, 4, 6, 7}:
        conditions.append("Critical findings require explicit resolution or risk decision")
    if data.stage in {1, 2, 3, 4, 6, 7} and not evidence:
        conditions.append("Evidence register is empty")
    if data.stage == 5 and not all(x["test_evidence_refs"] for x in changes):
        conditions.append("One or more changes lack test evidence")
    status = RouteBStatus.CONDITIONAL.value if conditions else RouteBStatus.READY_FOR_SCC_REVIEW.value
    body = {
        "contract": CONTRACT, **identifiers,
        "stage": data.stage, "stage_name": STAGE_DEFINITIONS[data.stage]["name"],
        "title": STAGE_DEFINITIONS[data.stage]["title"], "status": status,
        "previous_stage": previous_stage, "previous_dossier_digest_sha256": previous_digest,
        "deliverables": deliverables, "deliverable_evidence_refs": deliverable_evidence,
        "findings": findings, "evidence": evidence, "changes": changes,
        "validated_change_ids": validated_change_ids, "risks": risks, "dependencies": dependencies, "unresolved_questions": unresolved,
        "acceptance_criteria": acceptance, "selected_strategy": strategy,
        "human_authorization_refs": _strings(data.human_authorization_refs, "human_authorization_refs"),
        "read_only_diagnosis": data.stage == 1, "funding_authorized": False,
        "external_actions_authorized": False, "human_decision_required": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    return RouteBDossier(**body, digest_sha256=_digest(body))

def verify_route_b_dossier(dossier: RouteBDossier) -> bool:
    if not isinstance(dossier, RouteBDossier):
        return False
    try:
        body = asdict(dossier)
        expected = body.pop("digest_sha256", None)
        stage = dossier.stage
        if dossier.contract != CONTRACT or isinstance(stage, bool) or not isinstance(stage, int):
            return False
        if stage not in STAGE_DEFINITIONS:
            return False
        definition = STAGE_DEFINITIONS[stage]
        for value in (
            dossier.project_id, dossier.request_id, dossier.product_id,
            dossier.product_version, dossier.stage_name, dossier.title,
            dossier.previous_dossier_digest_sha256, dossier.created_at,
        ):
            if not isinstance(value, str) or not value.strip():
                return False
        _valid_iso_datetime(dossier.created_at, "created_at")
        if len(dossier.previous_dossier_digest_sha256) != 64 or any(
            char not in "0123456789abcdef" for char in dossier.previous_dossier_digest_sha256
        ):
            return False
        if (dossier.stage_name, dossier.title, dossier.previous_stage) != (
            definition["name"], definition["title"], stage - 1
        ):
            return False
        if not isinstance(dossier.deliverables, dict) or set(dossier.deliverables) != set(definition["deliverables"]):
            return False
        if any(not isinstance(value, str) or len(value.strip()) < 24 or value.strip().casefold() in {"tbd", "todo", "pending", "n/a", "na", "not applicable", "to be defined"} for value in dossier.deliverables.values()):
            return False
        if not isinstance(dossier.deliverable_evidence_refs, dict):
            return False
        if set(dossier.deliverable_evidence_refs) != set(definition["deliverables"]):
            return False
        for key, refs in dossier.deliverable_evidence_refs.items():
            if not _strings(refs, f"evidence.{key}", required=True):
                return False
        if not isinstance(dossier.evidence, list) or not isinstance(dossier.findings, list) or not isinstance(dossier.changes, list):
            return False
        if not isinstance(dossier.validated_change_ids, list):
            return False
        normalized_change_ids = _strings(dossier.validated_change_ids, "validated_change_ids", required=False)
        if normalized_change_ids != dossier.validated_change_ids:
            return False
        if stage == 6 and not normalized_change_ids:
            return False
        if stage != 6 and normalized_change_ids:
            return False
        evidence_by_source: dict[str, dict[str, Any]] = {}
        evidence_by_id: dict[str, dict[str, Any]] = {}
        for item in dossier.evidence:
            if not isinstance(item, dict):
                return False
            source_ref = item.get("source_ref")
            evidence_id = item.get("evidence_id")
            status = item.get("verification_status")
            if not all(isinstance(v, str) and v.strip() for v in (source_ref, evidence_id)):
                return False
            if status not in {"VERIFIED", "DECLARED_UNVERIFIED", "NOT_VERIFIABLE"}:
                return False
            if source_ref in evidence_by_source or evidence_id in evidence_by_id:
                return False
            _valid_iso_datetime(item["observed_at"], "evidence.observed_at")
            evidence_by_source[source_ref] = item
            evidence_by_id[evidence_id] = item
        for refs in dossier.deliverable_evidence_refs.values():
            for ref in refs:
                evidence = evidence_by_source.get(ref) or evidence_by_id.get(ref)
                if evidence is None:
                    return False
        for finding in dossier.findings:
            if not isinstance(finding, dict):
                return False
            if set(finding.get("evidence_ids", ())) - set(evidence_by_id):
                return False
        required_change_fields = {
            "change_id", "description", "component_ref", "baseline_version",
            "resulting_version", "owner_ref", "affected_assets",
            "test_evidence_refs", "rollback_ref", "external_effect",
        }
        change_ids: set[str] = set()
        for change in dossier.changes:
            if not isinstance(change, dict) or set(change) != required_change_fields:
                return False
            for field in (
                "change_id", "description", "component_ref", "baseline_version",
                "resulting_version", "owner_ref", "rollback_ref",
            ):
                if not isinstance(change[field], str) or not change[field].strip():
                    return False
            if change["change_id"] in change_ids:
                return False
            change_ids.add(change["change_id"])
            if not isinstance(change["external_effect"], bool):
                return False
            if not _strings(change["affected_assets"], "change.affected_assets", required=True):
                return False
            if not _strings(change["test_evidence_refs"], "change.test_evidence_refs", required=True):
                return False
        if (stage == 5) != bool(dossier.changes):
            return False
        if stage == 6 and not dossier.acceptance_criteria:
            return False
        if stage != 6 and dossier.validated_change_ids:
            return False
        if dossier.read_only_diagnosis is not (stage == 1):
            return False
        if dossier.funding_authorized is not False or dossier.external_actions_authorized is not False:
            return False
        if dossier.human_decision_required is not True:
            return False
        if dossier.status not in {item.value for item in RouteBStatus}:
            return False
        if stage == 1 and dossier.changes:
            return False
        if stage == 5 and not dossier.changes:
            return False
        unverified = any(item["verification_status"] != "VERIFIED" for item in dossier.evidence)
        test_refs = {
            ref for item in dossier.evidence if item["verification_status"] == "VERIFIED"
            for ref in (item["source_ref"], item["evidence_id"])
        }
        changes_unverified = any(
            not set(item["test_evidence_refs"]).issubset(test_refs)
            for item in dossier.changes
        )
        conditions = (
            bool(dossier.unresolved_questions) or unverified
            or (stage in {1, 2, 3, 4, 6, 7} and not dossier.evidence)
            or (stage == 5 and changes_unverified)
            or (stage in {1, 2, 3, 4, 5, 6, 7}
                and any(x["severity"] == "CRITICAL" for x in dossier.findings))
        )
        if dossier.status == RouteBStatus.READY_FOR_SCC_REVIEW.value and conditions:
            return False
        if dossier.status == RouteBStatus.CONDITIONAL.value and not conditions:
            return False
        if stage == 3 and dossier.selected_strategy not in {x.value for x in InterventionStrategy}:
            return False
        if stage != 3 and dossier.selected_strategy and dossier.selected_strategy not in {x.value for x in InterventionStrategy}:
            return False
        if any(item["external_effect"] for item in dossier.changes) and not dossier.human_authorization_refs:
            return False
        if not _strings(dossier.human_authorization_refs, "human_authorization_refs"):
            return False
        if stage == 1 and dossier.human_authorization_refs:
            return False
        if not _strings(dossier.risks, "risks") or not _strings(dossier.dependencies, "dependencies"):
            return False
        if not _strings(dossier.unresolved_questions, "unresolved_questions"):
            return False
        if not _strings(dossier.acceptance_criteria, "acceptance_criteria"):
            return False
        if not dossier.acceptance_criteria:
            return False
        if not isinstance(dossier.findings, list):
            return False
        for finding in dossier.findings:
            if not isinstance(finding, dict):
                return False
            if finding.get("severity") not in {"CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"}:
                return False
            if finding.get("confidence") not in {"HIGH", "MEDIUM", "LOW", "UNKNOWN"}:
                return False
        return isinstance(expected, str) and expected == _digest(body)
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
    if reviewed_digest_sha256 != dossier.digest_sha256:
        raise RouteBValidationError("review must reference the exact dossier digest")
    comments_list = _strings(comments, "comments")
    conditions_list = _strings(conditions, "conditions")
    if decision in {RouteBDecision.ACCEPTED, RouteBDecision.ACCEPTED_WITH_CONDITIONS}:
        if dossier.status != RouteBStatus.READY_FOR_SCC_REVIEW.value:
            raise RouteBValidationError("only READY_FOR_SCC_REVIEW dossiers can be accepted")
    if decision == RouteBDecision.ACCEPTED_WITH_CONDITIONS and not conditions_list:
        raise RouteBValidationError("conditional acceptance requires conditions")
    if decision != RouteBDecision.ACCEPTED_WITH_CONDITIONS and conditions_list:
        raise RouteBValidationError("conditions require ACCEPTED_WITH_CONDITIONS")
    if decision == RouteBDecision.REJECTED and not comments_list:
        raise RouteBValidationError("rejection requires a reason")
    body = {
        "contract": REVIEW_CONTRACT, "review_id": _required(review_id, "review_id"),
        "project_id": dossier.project_id, "request_id": dossier.request_id,
        "product_id": dossier.product_id, "stage": dossier.stage,
        "dossier_digest_sha256": dossier.digest_sha256, "decision": decision.value,
        "reviewer_ref": _required(reviewer_ref, "reviewer_ref"),
        "comments": comments_list, "conditions": conditions_list,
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
        if review.contract != REVIEW_CONTRACT:
            return False
        _valid_iso_datetime(review.reviewed_at, "review.reviewed_at")
        if not isinstance(review.review_id, str) or not review.review_id.strip():
            return False
        if (review.project_id, review.request_id, review.product_id, review.stage) != (
            dossier.project_id, dossier.request_id, dossier.product_id, dossier.stage
        ):
            return False
        if review.dossier_digest_sha256 != dossier.digest_sha256:
            return False
        if review.decision not in {x.value for x in RouteBDecision}:
            return False
        if review.funding_authorized is not False or review.external_actions_authorized is not False:
            return False
        if not review.reviewer_ref.strip():
            return False
        if review.decision == RouteBDecision.ACCEPTED_WITH_CONDITIONS.value and not review.conditions:
            return False
        if review.decision != RouteBDecision.ACCEPTED_WITH_CONDITIONS.value and review.conditions:
            return False
        if review.decision == RouteBDecision.REJECTED.value and not review.comments:
            return False
        return isinstance(expected, str) and expected == _digest(body)
    except (TypeError, ValueError, AttributeError):
        return False
