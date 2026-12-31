"""Stage 2 pre-investment gate: evidence-backed committee result plus SCC decision."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, UTC
from enum import Enum
from typing import Any
from collections.abc import Mapping, Sequence
import hashlib
import json

from .committee import CommitteeResult
from .preliminary_study import (
    PreliminaryStudyDossier, PreliminaryStudyReview, Stage1Decision,
    verify_preliminary_study, verify_preliminary_study_review,
)


CONTRACT = "scc.preinvestment.stage2.v1"
REVIEW_CONTRACT = "scc.preinvestment.review.v1"
DIMENSIONS = ("commercial", "technical", "legal", "financial")


class AssessmentStatus(str, Enum):
    VALIDATED = "VALIDATED"
    CONDITIONAL = "CONDITIONAL"
    FAILED = "FAILED"
    NOT_ASSESSED = "NOT_ASSESSED"


class PreinvestmentStatus(str, Enum):
    READY_FOR_SCC_DECISION = "READY_FOR_SCC_DECISION"
    CONDITIONAL = "CONDITIONAL"
    NOT_VIABLE = "NOT_VIABLE"


class SCCDecision(str, Enum):
    GO = "GO"
    PIVOT = "PIVOT"
    NO_GO = "NO_GO"


class ReviewDecision(str, Enum):
    APPROVED = "APPROVED"
    APPROVED_WITH_CONDITIONS = "APPROVED_WITH_CONDITIONS"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    claim: str
    evidence_type: str
    source_ref: str
    source_date: str
    verification_status: str
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True)
class DimensionAssessment:
    status: AssessmentStatus
    method: str
    findings: tuple[str, ...]
    risks: tuple[str, ...]
    assumptions: tuple[str, ...]
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class PreinvestmentInput:
    project_id: str
    request_id: str
    idea: str
    problem_definition: str
    target_customer: str
    proposed_value: str
    committee_result: CommitteeResult
    assessments: Mapping[str, DimensionAssessment]
    evidence: tuple[EvidenceRecord, ...]
    alternatives: tuple[str, ...]
    critical_unknowns: tuple[str, ...]
    proposed_pivot: str = ""
    preliminary_study_dossier: PreliminaryStudyDossier | None = None
    preliminary_study_review: PreliminaryStudyReview | None = None


@dataclass(frozen=True)
class PreinvestmentDossier:
    contract: str
    project_id: str
    request_id: str
    stage: int
    stage_name: str
    status: str
    committee_digest_sha256: str
    committee_recommendation: str
    preliminary_study_digest_sha256: str
    preliminary_study_review_digest_sha256: str
    idea: str
    problem_definition: str
    target_customer: str
    proposed_value: str
    assessments: dict[str, dict[str, Any]]
    evidence: list[dict[str, Any]]
    alternatives: list[str]
    critical_unknowns: list[str]
    proposed_pivot: str
    gate_recommendation: str
    decision_conditions: list[str]
    human_decision_required: bool
    funding_authorized: bool
    created_at: str
    digest_sha256: str


@dataclass(frozen=True)
class PreinvestmentReview:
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


class PreinvestmentValidationError(ValueError):
    """Invalid Stage 2 evidence, assessment, gate or review contract."""


def _required(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PreinvestmentValidationError(f"{name} is required")
    return value.strip()


def _seq(value: Any, name: str) -> Sequence[Any]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, (tuple, list)):
        raise PreinvestmentValidationError(f"{name} must be a list or tuple")
    return value


def _strings(value: Any, name: str, *, required: bool = False) -> list[str]:
    result = [_required(x, f"{name}[{i}]") for i, x in enumerate(_seq(value, name))]
    if len(result) != len(set(result)):
        raise PreinvestmentValidationError(f"{name} contains duplicates")
    if required and not result:
        raise PreinvestmentValidationError(f"{name} cannot be empty")
    return result


def _digest(value: Mapping[str, Any]) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def committee_digest_is_valid(result: CommitteeResult) -> bool:
    if not isinstance(result, CommitteeResult):
        return False
    try:
        body = asdict(result)
        expected = body.pop("digest_sha256", None)
        return (
            result.contract == "scc.cayu.committee_result.v1"
            and result.human_decision_required is True
            and isinstance(expected, str)
            and expected == _digest(body)
        )
    except (TypeError, ValueError):
        return False


def build_preinvestment_dossier(data: PreinvestmentInput) -> PreinvestmentDossier:
    if not isinstance(data, PreinvestmentInput):
        raise TypeError("data must be PreinvestmentInput")
    project_id = _required(data.project_id, "project_id")
    request_id = _required(data.request_id, "request_id")
    idea = _required(data.idea, "idea")
    problem = _required(data.problem_definition, "problem_definition")
    customer = _required(data.target_customer, "target_customer")
    value = _required(data.proposed_value, "proposed_value")

    # Stage 2 must consume the exact Stage 1 dossier accepted by SCC.
    stage1 = data.preliminary_study_dossier
    stage1_review = data.preliminary_study_review
    if not isinstance(stage1, PreliminaryStudyDossier) or not verify_preliminary_study(stage1):
        raise PreinvestmentValidationError("valid Stage 1 preliminary-study dossier is required")
    if not isinstance(stage1_review, PreliminaryStudyReview) or not verify_preliminary_study_review(stage1_review, stage1):
        raise PreinvestmentValidationError("valid SCC Stage 1 review bound to the dossier is required")
    if stage1.project_id != project_id or stage1.request_id != request_id:
        raise PreinvestmentValidationError("Stage 1 project/request mismatch")
    if stage1.status != "READY_FOR_SCC_REVIEW" or stage1.gate_recommendation != "RECOMMEND_STAGE_2":
        raise PreinvestmentValidationError("Stage 1 is not eligible to advance to Stage 2")
    if stage1_review.decision != Stage1Decision.APPROVED.value:
        raise PreinvestmentValidationError("Stage 1 requires exact SCC APPROVED decision")

    committee = data.committee_result
    if not committee_digest_is_valid(committee):
        raise PreinvestmentValidationError("valid committee result and digest are required")
    if committee.project_id != project_id or committee.request_id != request_id:
        raise PreinvestmentValidationError("committee result project/request mismatch")
    if committee.recommendation not in {"GO", "PIVOT", "NO_GO"}:
        raise PreinvestmentValidationError("committee recommendation is invalid")

    if not isinstance(data.assessments, Mapping) or set(data.assessments) != set(DIMENSIONS):
        raise PreinvestmentValidationError(f"assessments must contain exactly: {', '.join(DIMENSIONS)}")
    evidence_in = _seq(data.evidence, "evidence")
    evidence: list[dict[str, Any]] = []
    evidence_ids: set[str] = set()
    for index, item in enumerate(evidence_in):
        if not isinstance(item, EvidenceRecord):
            raise PreinvestmentValidationError(f"evidence[{index}] must be EvidenceRecord")
        eid = _required(item.evidence_id, "evidence_id")
        if eid in evidence_ids:
            raise PreinvestmentValidationError(f"duplicate evidence_id: {eid}")
        evidence_ids.add(eid)
        kind = _required(item.evidence_type, f"{eid}.evidence_type").upper()
        verification = _required(item.verification_status, f"{eid}.verification_status").upper()
        if kind not in {"PRIMARY", "SECONDARY", "ESTIMATE", "ASSUMPTION"}:
            raise PreinvestmentValidationError(f"{eid}.evidence_type is invalid")
        if verification not in {"VERIFIED", "DECLARED_UNVERIFIED", "NOT_VERIFIABLE"}:
            raise PreinvestmentValidationError(f"{eid}.verification_status is invalid")
        if kind == "ASSUMPTION" and verification == "VERIFIED":
            raise PreinvestmentValidationError("an assumption cannot be marked VERIFIED")
        evidence.append({
            "evidence_id": eid,
            "claim": _required(item.claim, f"{eid}.claim"),
            "evidence_type": kind,
            "source_ref": _required(item.source_ref, f"{eid}.source_ref"),
            "source_date": _required(item.source_date, f"{eid}.source_date"),
            "verification_status": verification,
            "limitations": _strings(item.limitations, f"{eid}.limitations"),
        })

    assessments: dict[str, dict[str, Any]] = {}
    conditions: list[str] = []
    failed = False
    for dimension in DIMENSIONS:
        item = data.assessments[dimension]
        if not isinstance(item, DimensionAssessment):
            raise PreinvestmentValidationError(f"{dimension} must be DimensionAssessment")
        if not isinstance(item.status, AssessmentStatus):
            raise PreinvestmentValidationError(f"{dimension}.status must use AssessmentStatus")
        ids = _strings(item.evidence_ids, f"{dimension}.evidence_ids")
        unknown = set(ids) - evidence_ids
        if unknown:
            raise PreinvestmentValidationError(f"{dimension} references unknown evidence: {sorted(unknown)}")
        findings = _strings(item.findings, f"{dimension}.findings")
        risks = _strings(item.risks, f"{dimension}.risks")
        assumptions = _strings(item.assumptions, f"{dimension}.assumptions")
        if item.status == AssessmentStatus.VALIDATED and not ids:
            raise PreinvestmentValidationError(f"{dimension} VALIDATED requires evidence references")
        if item.status == AssessmentStatus.FAILED:
            failed = True
        if item.status != AssessmentStatus.VALIDATED:
            conditions.append(f"{dimension.upper()} assessment is {item.status.value}")
        assessments[dimension] = {
            "status": item.status.value,
            "method": _required(item.method, f"{dimension}.method"),
            "findings": findings,
            "risks": risks,
            "assumptions": assumptions,
            "evidence_ids": ids,
        }

    alternatives = _strings(data.alternatives, "alternatives", required=True)
    unknowns = _strings(data.critical_unknowns, "critical_unknowns")
    if not evidence:
        conditions.append("No evidence records were supplied")
    unverified = [e["evidence_id"] for e in evidence if e["verification_status"] != "VERIFIED"]
    if unverified:
        conditions.append("Evidence not independently verified: " + ", ".join(unverified))
    if unknowns:
        conditions.append("Critical unknowns remain: " + "; ".join(unknowns))
    if committee.recommendation == "GO" and (committee.unresolved_questions or not committee.evidence):
        conditions.append("Committee GO lacks sufficient structured evidence or has unresolved questions")

    if failed or committee.recommendation == "NO_GO":
        status = PreinvestmentStatus.NOT_VIABLE
        gate = SCCDecision.NO_GO.value
    elif conditions or committee.recommendation == "PIVOT":
        status = PreinvestmentStatus.CONDITIONAL
        gate = SCCDecision.PIVOT.value
    else:
        status = PreinvestmentStatus.READY_FOR_SCC_DECISION
        gate = SCCDecision.GO.value

    body = {
        "contract": CONTRACT, "project_id": project_id, "request_id": request_id,
        "stage": 2, "stage_name": "preinvestment", "status": status.value,
        "committee_digest_sha256": committee.digest_sha256,
        "committee_recommendation": committee.recommendation,
        "preliminary_study_digest_sha256": stage1.digest_sha256,
        "preliminary_study_review_digest_sha256": stage1_review.digest_sha256,
        "idea": idea, "problem_definition": problem, "target_customer": customer,
        "proposed_value": value, "assessments": assessments, "evidence": evidence,
        "alternatives": alternatives, "critical_unknowns": unknowns,
        "proposed_pivot": _required(data.proposed_pivot, "proposed_pivot") if data.proposed_pivot else "",
        "gate_recommendation": gate, "decision_conditions": conditions,
        "human_decision_required": True, "funding_authorized": False,
        "created_at": datetime.now(UTC).isoformat(),
    }
    return PreinvestmentDossier(**body, digest_sha256=_digest(body))


def verify_preinvestment_dossier(dossier: PreinvestmentDossier) -> bool:
    if not isinstance(dossier, PreinvestmentDossier):
        return False
    try:
        body = asdict(dossier)
        expected = body.pop("digest_sha256", None)
        return dossier.contract == CONTRACT and isinstance(expected, str) and expected == _digest(body)
    except (TypeError, ValueError):
        return False


def record_preinvestment_review(
    dossier: PreinvestmentDossier, *, review_id: str, decision: ReviewDecision,
    reviewer_ref: str, reviewed_digest_sha256: str,
    comments: Sequence[str] = (), conditions: Sequence[str] = (),
) -> PreinvestmentReview:
    if not verify_preinvestment_dossier(dossier):
        raise PreinvestmentValidationError("pre-investment dossier digest is invalid")
    if not isinstance(decision, ReviewDecision):
        raise PreinvestmentValidationError("decision must use ReviewDecision")
    if _required(reviewed_digest_sha256, "reviewed_digest_sha256") != dossier.digest_sha256:
        raise PreinvestmentValidationError("review is not bound to current dossier")
    normalized_comments = _strings(comments, "comments")
    normalized_conditions = _strings(conditions, "conditions")
    if decision in {ReviewDecision.APPROVED, ReviewDecision.APPROVED_WITH_CONDITIONS}:
        if dossier.status != PreinvestmentStatus.READY_FOR_SCC_DECISION.value:
            raise PreinvestmentValidationError("only READY_FOR_SCC_DECISION can be approved")
        if dossier.gate_recommendation != SCCDecision.GO.value:
            raise PreinvestmentValidationError("SCC cannot approve a non-GO gate")
    if decision == ReviewDecision.APPROVED_WITH_CONDITIONS and not normalized_conditions:
        raise PreinvestmentValidationError("conditional approval requires conditions")
    if decision != ReviewDecision.APPROVED_WITH_CONDITIONS and normalized_conditions:
        raise PreinvestmentValidationError("conditions require APPROVED_WITH_CONDITIONS")
    if decision == ReviewDecision.REJECTED and not normalized_comments:
        raise PreinvestmentValidationError("rejection requires a reason")
    body = {
        "contract": REVIEW_CONTRACT, "review_id": _required(review_id, "review_id"),
        "project_id": dossier.project_id, "request_id": dossier.request_id,
        "dossier_digest_sha256": dossier.digest_sha256, "decision": decision.value,
        "reviewer_ref": _required(reviewer_ref, "reviewer_ref"),
        "comments": normalized_comments, "conditions": normalized_conditions,
        "reviewed_at": datetime.now(UTC).isoformat(),
        "funding_authorized": False,
    }
    return PreinvestmentReview(**body, digest_sha256=_digest(body))


def verify_preinvestment_review(review: PreinvestmentReview, dossier: PreinvestmentDossier) -> bool:
    if not isinstance(review, PreinvestmentReview) or not verify_preinvestment_dossier(dossier):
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
            and isinstance(expected, str) and expected == _digest(body)
        )
    except (TypeError, ValueError):
        return False
