"""Route C integrated dossier/review contracts.

The contract binds each hybrid phase to a canonical project/request, an exact
predecessor digest, an explicit NEW/EXISTING/SHARED workstream partition and
phase-specific deliverables. It is an integration envelope: domain-specific
A/B verifiers remain authoritative for their own source dossiers.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, UTC
from enum import Enum
from typing import Any
from collections.abc import Mapping
import hashlib
import json
import re


CONTRACT = "scc.route_c.integrated_stage.v1"
REVIEW_CONTRACT = "scc.route_c.integrated_review.v1"

STAGE_DEFINITIONS: dict[int, dict[str, Any]] = {
    1: {"name": "hybrid_intake", "deliverables": (
        "mandate", "sponsor_and_owner", "expected_outcome", "known_existing_assets",
        "new_capacity_requested", "scope_limits_and_constraints")},
    2: {"name": "workstream_partition", "deliverables": (
        "workstream_partition", "scope_and_exclusions", "ownership_map",
        "dependency_graph", "preliminary_interface_map")},
    3: {"name": "new_capacity_discovery", "deliverables": (
        "product_brief", "user_problem_and_alternatives", "discovery_evidence",
        "hypotheses_and_metrics", "uncertainties_and_resolution_plan")},
    4: {"name": "existing_asset_diagnosis", "deliverables": (
        "as_is_baseline", "component_and_data_inventory", "interface_inventory",
        "test_and_operations_baseline", "risks_and_unknowns")},
    5: {"name": "integrated_feasibility", "deliverables": (
        "workstream_scenarios", "cost_benefit_and_tco", "resources_and_schedule",
        "risk_and_dependency_assessment", "integration_feasibility")},
    6: {"name": "scc_workstream_decisions", "deliverables": (
        "workstream_decisions", "integration_decision", "budget_and_limits",
        "conditions_and_accepted_risks", "exit_criteria")},
    7: {"name": "integrated_requirements_architecture", "deliverables": (
        "requirements_traceability", "as_is_to_be_architecture", "trust_boundaries",
        "architecture_decisions", "data_ownership_and_interface_catalog")},
    8: {"name": "security_migration_integration_tests", "deliverables": (
        "threat_model", "versioned_interface_contracts", "compatibility_assessment",
        "migration_coexistence_and_rollback", "requirements_test_evidence_matrix")},
    9: {"name": "multidisciplinary_review", "deliverables": (
        "review_record", "severity_findings_and_dispositions", "exceptions_register",
        "reviewer_assignments", "cross_workstream_conflict_resolution")},
    10: {"name": "integrated_design_baseline", "deliverables": (
        "design_package_manifest", "interface_matrix", "workstream_baselines",
        "dependency_execution_order", "snapshot_id_and_digest")},
    11: {"name": "governed_execution_authorization", "deliverables": (
        "authorization_reference", "dispatch_intent_reference", "authorized_workstreams",
        "execution_order", "receipt_and_evidence_plan")},
    12: {"name": "integrated_verification_acceptance", "deliverables": (
        "workstream_verification_results", "interface_test_results",
        "integrated_system_results", "data_and_change_reconciliation",
        "qcid_review_and_scc_acceptance", "operational_handoff")},
}


class RouteCValidationError(ValueError):
    """Invalid Route C integrated dossier or review."""


class WorkstreamKind(str, Enum):
    NEW = "NEW"
    EXISTING = "EXISTING"
    SHARED = "SHARED"


class WorkstreamDecision(str, Enum):
    APPROVED = "APPROVED"
    CONDITIONAL = "CONDITIONAL"
    DEFERRED = "DEFERRED"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class RouteCWorkstream:
    workstream_id: str
    kind: str
    owner: str
    scope: str
    dependencies: tuple[str, ...] = ()
    provider_owner: str = ""
    consumer_owner: str = ""
    existing_asset_id: str = ""


@dataclass(frozen=True)
class RouteCStageInput:
    stage: int
    project_id: str
    request_id: str
    workstreams: tuple[RouteCWorkstream, ...]
    deliverables: Mapping[str, str]
    evidence_refs: Mapping[str, tuple[str, ...]]
    previous_dossier: Any = None
    previous_review: Any = None
    workstream_decisions: Mapping[str, str] | None = None
    authorized_workstream_ids: tuple[str, ...] = ()
    interface_ids: tuple[str, ...] = ()
    snapshot_id: str = ""
    snapshot_digest_sha256: str = ""
    authorization_ref: str = ""
    dispatch_intent_ref: str = ""


@dataclass(frozen=True)
class RouteCStageDossier:
    contract: str
    project_id: str
    request_id: str
    stage: int
    stage_name: str
    status: str
    workstreams: list[dict[str, Any]]
    deliverables: dict[str, str]
    evidence_refs: dict[str, list[str]]
    workstream_decisions: dict[str, str]
    authorized_workstream_ids: list[str]
    interface_ids: list[str]
    snapshot_id: str
    snapshot_digest_sha256: str
    authorization_ref: str
    dispatch_intent_ref: str
    previous_stage: int
    previous_dossier_digest_sha256: str
    created_at: str
    digest_sha256: str


@dataclass(frozen=True)
class RouteCStageReview:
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
    digest_sha256: str


def _required(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RouteCValidationError(f"{field} is required")
    return value.strip()


def _strings(value: Any, field: str, *, required: bool = False) -> list[str]:
    if not isinstance(value, (list, tuple)) or isinstance(value, (str, bytes, bytearray)):
        raise RouteCValidationError(f"{field} must be a list or tuple")
    result = [_required(item, f"{field}[{index}]") for index, item in enumerate(value)]
    if len(result) != len(set(result)):
        raise RouteCValidationError(f"{field} contains duplicates")
    if required and not result:
        raise RouteCValidationError(f"{field} cannot be empty")
    return result


def _digest(payload: Mapping[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _valid_sha256(value: str) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _normalize_workstreams(items: Any) -> list[dict[str, Any]]:
    if not isinstance(items, (tuple, list)) or not items:
        raise RouteCValidationError("Route C requires a non-empty workstream partition")
    normalized: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, item in enumerate(items):
        if not isinstance(item, RouteCWorkstream):
            raise RouteCValidationError(f"workstreams[{index}] must be RouteCWorkstream")
        wid = _required(item.workstream_id, f"workstreams[{index}].workstream_id")
        kind = _required(item.kind, f"{wid}.kind").upper()
        if kind not in {entry.value for entry in WorkstreamKind}:
            raise RouteCValidationError(f"{wid}.kind is invalid")
        if wid in seen:
            raise RouteCValidationError("workstream IDs must be unique")
        seen.add(wid)
        dependencies = _strings(item.dependencies, f"{wid}.dependencies")
        if wid in dependencies:
            raise RouteCValidationError(f"{wid} cannot depend on itself")
        owner = _required(item.owner, f"{wid}.owner")
        scope = _required(item.scope, f"{wid}.scope")
        provider = item.provider_owner.strip() if isinstance(item.provider_owner, str) else ""
        consumer = item.consumer_owner.strip() if isinstance(item.consumer_owner, str) else ""
        asset_id = item.existing_asset_id.strip() if isinstance(item.existing_asset_id, str) else ""
        if kind == WorkstreamKind.SHARED.value and (not provider or not consumer):
            raise RouteCValidationError(f"{wid} SHARED workstream requires provider and consumer owners")
        if kind in {WorkstreamKind.EXISTING.value, WorkstreamKind.SHARED.value} and not asset_id:
            raise RouteCValidationError(f"{wid} {kind} workstream requires existing_asset_id")
        if kind == WorkstreamKind.NEW.value and asset_id:
            raise RouteCValidationError(f"{wid} NEW workstream cannot declare existing_asset_id")
        normalized_item = {
            "workstream_id": wid, "kind": kind, "owner": owner, "scope": scope,
            "dependencies": dependencies, "provider_owner": provider,
            "consumer_owner": consumer,
        }
        if asset_id:
            normalized_item["existing_asset_id"] = asset_id
        normalized.append(normalized_item)
    known = {item["workstream_id"] for item in normalized}
    for item in normalized:
        if set(item["dependencies"]) - known:
            raise RouteCValidationError(f"{item['workstream_id']} has an unknown dependency")
    kinds = {item["kind"] for item in normalized}
    if not {"NEW", "EXISTING", "SHARED"}.issubset(kinds):
        raise RouteCValidationError(
            "Route C requires at least one NEW and one EXISTING workstream plus one SHARED workstream"
        )
    return normalized


def _verify_predecessor(data: RouteCStageInput) -> tuple[int, str]:
    if data.stage == 1:
        if data.previous_dossier is not None or data.previous_review is not None:
            raise RouteCValidationError("C1 cannot have a predecessor")
        return 0, "0" * 64
    previous = data.previous_dossier
    review = data.previous_review
    if not verify_route_c_dossier(previous):
        raise RouteCValidationError("valid previous Route C dossier is required")
    if previous.stage != data.stage - 1:
        raise RouteCValidationError("Route C stages must be sequential")
    if previous.project_id != data.project_id or previous.request_id != data.request_id:
        raise RouteCValidationError("Route C predecessor project/request mismatch")
    if not verify_route_c_review(review, previous):
        raise RouteCValidationError("accepted review of exact predecessor is required")
    if review.decision != "ACCEPTED":
        raise RouteCValidationError("predecessor requires exact SCC ACCEPTED decision; conditional acceptance does not unlock the next stage")
    return previous.stage, previous.digest_sha256


def build_route_c_dossier(data: RouteCStageInput) -> RouteCStageDossier:
    if not isinstance(data, RouteCStageInput):
        raise TypeError("data must be RouteCStageInput")
    if isinstance(data.stage, bool) or not isinstance(data.stage, int) or data.stage not in STAGE_DEFINITIONS:
        raise RouteCValidationError("stage must be an integer from 1 through 12")
    project_id = _required(data.project_id, "project_id")
    request_id = _required(data.request_id, "request_id")
    previous_stage, previous_digest = _verify_predecessor(data)
    workstreams = _normalize_workstreams(data.workstreams)
    expected = set(STAGE_DEFINITIONS[data.stage]["deliverables"])
    if not isinstance(data.deliverables, Mapping) or set(data.deliverables) != expected:
        raise RouteCValidationError("deliverables must contain exactly the required phase outputs")
    deliverables = {key: _required(data.deliverables[key], f"deliverables.{key}")
                    for key in STAGE_DEFINITIONS[data.stage]["deliverables"]}
    if not isinstance(data.evidence_refs, Mapping) or set(data.evidence_refs) != expected:
        raise RouteCValidationError("each required deliverable must have evidence references")
    evidence = {key: _strings(data.evidence_refs[key], f"evidence_refs.{key}", required=True)
                for key in STAGE_DEFINITIONS[data.stage]["deliverables"]}
    known_workstreams = {item["workstream_id"] for item in workstreams}
    if data.stage > 1 and workstreams != data.previous_dossier.workstreams:
        raise RouteCValidationError("workstream partition must remain identical across the accepted phase chain")
    decisions: dict[str, str] = {}
    if data.stage == 6:
        if not isinstance(data.workstream_decisions, Mapping) or set(data.workstream_decisions) != known_workstreams:
            raise RouteCValidationError("C6 requires one SCC decision for every workstream")
        decisions = {key: _required(value, f"workstream_decisions.{key}").upper()
                     for key, value in data.workstream_decisions.items()}
        if set(decisions.values()) - {item.value for item in WorkstreamDecision}:
            raise RouteCValidationError("C6 contains an invalid workstream decision")
    elif data.workstream_decisions:
        raise RouteCValidationError("workstream decisions are only supplied in C6")
    elif data.stage > 6:
        decisions = dict(data.previous_dossier.workstream_decisions)
    authorized_ids = _strings(data.authorized_workstream_ids, "authorized_workstream_ids")
    if data.stage == 11:
        approved_ids = sorted(key for key, value in decisions.items()
                              if value == WorkstreamDecision.APPROVED.value)
        if authorized_ids != approved_ids:
            raise RouteCValidationError("C11 authorized workstreams must exactly match SCC-approved workstreams")
    elif data.stage == 12:
        if authorized_ids:
            raise RouteCValidationError("C12 inherits authorized workstreams from C11")
        authorized_ids = list(data.previous_dossier.authorized_workstream_ids)
    elif authorized_ids:
        raise RouteCValidationError("authorized workstream IDs are only valid in C11")
    interfaces = _strings(data.interface_ids, "interface_ids")
    snapshot_id = data.snapshot_id.strip() if isinstance(data.snapshot_id, str) else ""
    snapshot_digest = data.snapshot_digest_sha256.strip() if isinstance(data.snapshot_digest_sha256, str) else ""
    authorization_ref = data.authorization_ref.strip() if isinstance(data.authorization_ref, str) else ""
    intent_ref = data.dispatch_intent_ref.strip() if isinstance(data.dispatch_intent_ref, str) else ""
    if data.stage == 10 and (not snapshot_id or not _valid_sha256(snapshot_digest)):
        raise RouteCValidationError("C10 requires an exact Snapshot ID and SHA-256 digest")
    if data.stage == 11:
        if data.previous_dossier.stage != 10:
            raise RouteCValidationError("C11 requires the accepted C10 baseline")
        if not snapshot_id or not _valid_sha256(snapshot_digest):
            raise RouteCValidationError("C11 requires the frozen C10 Snapshot and digest")
        if not authorization_ref or not intent_ref:
            raise RouteCValidationError("C11 requires existing SCC authorization and dispatch intent references")
        approved = {key for key, value in decisions.items()
                    if value == WorkstreamDecision.APPROVED.value}
        if not approved or not set(known_workstreams).intersection(approved):
            raise RouteCValidationError("C11 cannot execute without an SCC-approved workstream")
        if data.previous_dossier.snapshot_id != snapshot_id or data.previous_dossier.snapshot_digest_sha256 != snapshot_digest:
            raise RouteCValidationError("C11 Snapshot must match the accepted C10 baseline exactly")
    if data.stage == 12:
        if not data.previous_dossier or data.previous_dossier.stage != 11:
            raise RouteCValidationError("C12 requires the accepted C11 execution dossier")
        if data.previous_dossier.snapshot_digest_sha256 != snapshot_digest:
            raise RouteCValidationError("C12 Snapshot digest must match C11")
        if snapshot_id != data.previous_dossier.snapshot_id:
            raise RouteCValidationError("C12 Snapshot ID must match C11")
        if authorization_ref and authorization_ref != data.previous_dossier.authorization_ref:
            raise RouteCValidationError("C12 authorization must remain bound to C11")
        if intent_ref and intent_ref != data.previous_dossier.dispatch_intent_ref:
            raise RouteCValidationError("C12 dispatch intent must remain bound to C11")
        authorization_ref = data.previous_dossier.authorization_ref
        intent_ref = data.previous_dossier.dispatch_intent_ref
    body = {
        "contract": CONTRACT, "project_id": project_id, "request_id": request_id,
        "stage": data.stage, "stage_name": STAGE_DEFINITIONS[data.stage]["name"],
        "status": "READY_FOR_SCC_REVIEW", "workstreams": workstreams,
        "deliverables": deliverables, "evidence_refs": evidence,
        "workstream_decisions": decisions, "authorized_workstream_ids": authorized_ids,
        "interface_ids": interfaces,
        "snapshot_id": snapshot_id, "snapshot_digest_sha256": snapshot_digest,
        "authorization_ref": authorization_ref, "dispatch_intent_ref": intent_ref,
        "previous_stage": previous_stage,
        "previous_dossier_digest_sha256": previous_digest,
        "created_at": datetime.now(UTC).isoformat(),
    }
    return RouteCStageDossier(**body, digest_sha256=_digest(body))


def verify_route_c_dossier(dossier: RouteCStageDossier) -> bool:
    if not isinstance(dossier, RouteCStageDossier):
        return False
    try:
        body = asdict(dossier)
        expected = body.pop("digest_sha256", None)
        if dossier.contract != CONTRACT or dossier.stage not in STAGE_DEFINITIONS:
            return False
        if dossier.stage_name != STAGE_DEFINITIONS[dossier.stage]["name"]:
            return False
        if set(dossier.deliverables) != set(STAGE_DEFINITIONS[dossier.stage]["deliverables"]):
            return False
        if set(dossier.evidence_refs) != set(STAGE_DEFINITIONS[dossier.stage]["deliverables"]):
            return False
        if any(not isinstance(value, str) or not value.strip() for value in dossier.deliverables.values()):
            return False
        if any(not _strings(value, f"evidence_refs.{key}", required=True)
               for key, value in dossier.evidence_refs.items()):
            return False
        normalized = _normalize_workstreams([
            RouteCWorkstream(**item) for item in dossier.workstreams
        ])
        if normalized != dossier.workstreams:
            return False
        known_workstream_ids = {item["workstream_id"] for item in normalized}
        if dossier.stage >= 6:
            if set(dossier.workstream_decisions) != known_workstream_ids:
                return False
            if set(dossier.workstream_decisions.values()) - {item.value for item in WorkstreamDecision}:
                return False
        elif dossier.workstream_decisions:
            return False
        if dossier.stage == 11:
            if not dossier.authorization_ref or not dossier.dispatch_intent_ref:
                return False
            approved_ids = sorted(key for key, value in dossier.workstream_decisions.items()
                                  if value == WorkstreamDecision.APPROVED.value)
            if dossier.authorized_workstream_ids != approved_ids:
                return False
        elif dossier.stage == 12:
            if (not dossier.authorized_workstream_ids or not dossier.authorization_ref
                    or not dossier.dispatch_intent_ref):
                return False
        elif dossier.authorized_workstream_ids:
            return False
        if dossier.stage == 10 and (not dossier.snapshot_id or not _valid_sha256(dossier.snapshot_digest_sha256)):
            return False
        if dossier.stage >= 11 and (not dossier.snapshot_id or not _valid_sha256(dossier.snapshot_digest_sha256)):
            return False
        return isinstance(expected, str) and expected == _digest(body)
    except (AttributeError, KeyError, TypeError, ValueError):
        return False


def record_route_c_review(
    dossier: RouteCStageDossier, *, review_id: str, decision: str,
    reviewer_ref: str, reviewed_digest_sha256: str,
    comments: tuple[str, ...] = (), conditions: tuple[str, ...] = (),
) -> RouteCStageReview:
    if not verify_route_c_dossier(dossier):
        raise RouteCValidationError("valid Route C dossier is required")
    if reviewed_digest_sha256 != dossier.digest_sha256:
        raise RouteCValidationError("review must bind to the exact dossier digest")
    decision_value = _required(decision, "decision").upper()
    if decision_value not in {"ACCEPTED", "ACCEPTED_WITH_CONDITIONS", "CHANGES_REQUESTED", "REJECTED"}:
        raise RouteCValidationError("invalid Route C review decision")
    condition_list = _strings(conditions, "conditions")
    if decision_value == "ACCEPTED_WITH_CONDITIONS" and not condition_list:
        raise RouteCValidationError("conditional acceptance requires explicit conditions")
    if decision_value != "ACCEPTED_WITH_CONDITIONS" and condition_list:
        raise RouteCValidationError("conditions are only valid with ACCEPTED_WITH_CONDITIONS")
    body = {
        "contract": REVIEW_CONTRACT, "review_id": _required(review_id, "review_id"),
        "project_id": dossier.project_id, "request_id": dossier.request_id,
        "stage": dossier.stage, "dossier_digest_sha256": dossier.digest_sha256,
        "decision": decision_value, "reviewer_ref": _required(reviewer_ref, "reviewer_ref"),
        "comments": _strings(comments, "comments"),
        "conditions": condition_list,
        "reviewed_at": datetime.now(UTC).isoformat(),
    }
    return RouteCStageReview(**body, digest_sha256=_digest(body))


def verify_route_c_review(review: RouteCStageReview, dossier: RouteCStageDossier) -> bool:
    if not isinstance(review, RouteCStageReview) or not verify_route_c_dossier(dossier):
        return False
    try:
        body = asdict(review)
        expected = body.pop("digest_sha256", None)
        return (
            review.contract == REVIEW_CONTRACT
            and review.project_id == dossier.project_id
            and review.request_id == dossier.request_id
            and review.stage == dossier.stage
            and review.dossier_digest_sha256 == dossier.digest_sha256
            and review.decision in {"ACCEPTED", "ACCEPTED_WITH_CONDITIONS", "CHANGES_REQUESTED", "REJECTED"}
            and (bool(review.conditions) if review.decision == "ACCEPTED_WITH_CONDITIONS" else not review.conditions)
            and isinstance(expected, str) and expected == _digest(body)
        )
    except (AttributeError, TypeError, ValueError):
        return False
