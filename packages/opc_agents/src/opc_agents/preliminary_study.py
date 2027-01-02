"""Stage 1 preliminary study contract.

This module structures early discovery. It does not certify market facts,
legal compliance, technical feasibility, investment readiness or funding.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, UTC
from enum import Enum
from typing import Any
from collections.abc import Mapping, Sequence
import hashlib
import json
import re

CONTRACT = "scc.preliminary_study.stage1.v1"
REVIEW_CONTRACT = "scc.preliminary_study.review.v1"


class FindingStatus(str, Enum):
    SUPPORTED = "SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"
    UNSUPPORTED = "UNSUPPORTED"
    UNKNOWN = "UNKNOWN"


class StudyStatus(str, Enum):
    READY_FOR_SCC_REVIEW = "READY_FOR_SCC_REVIEW"
    CONDITIONAL = "CONDITIONAL"
    BLOCKED = "BLOCKED"


class Stage1Decision(str, Enum):
    APPROVED = "APPROVED"
    APPROVED_WITH_CONDITIONS = "APPROVED_WITH_CONDITIONS"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class PreliminaryEvidence:
    evidence_id: str
    claim: str
    source_ref: str
    source_date: str
    evidence_type: str
    verification_status: str
    limitations: tuple[str, ...] = ()
    verification_record_ref: str = ""
    verified_by: str = ""
    verification_method: str = ""


@dataclass(frozen=True)
class PreliminaryFinding:
    finding_id: str
    question: str
    status: FindingStatus
    analysis: str
    evidence_ids: tuple[str, ...]
    implications: tuple[str, ...] = ()


@dataclass(frozen=True)
class PreliminaryStudyInput:
    project_id: str
    request_id: str
    originating_idea: str
    problem_statement: str
    context_summary: str
    target_users: tuple[str, ...]
    current_alternatives: tuple[str, ...]
    hypotheses: tuple[str, ...]
    findings: tuple[PreliminaryFinding, ...]
    evidence: tuple[PreliminaryEvidence, ...]
    constraints: tuple[str, ...]
    preliminary_risks: tuple[str, ...]
    critical_unknowns: tuple[str, ...]
    recommended_next_steps: tuple[str, ...]


@dataclass(frozen=True)
class PreliminaryStudyDossier:
    contract: str
    project_id: str
    request_id: str
    stage: int
    stage_name: str
    status: str
    originating_idea: str
    problem_statement: str
    context_summary: str
    target_users: list[str]
    current_alternatives: list[str]
    hypotheses: list[str]
    findings: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    constraints: list[str]
    preliminary_risks: list[str]
    critical_unknowns: list[str]
    recommended_next_steps: list[str]
    gate_recommendation: str
    decision_conditions: list[str]
    human_decision_required: bool
    funding_authorized: bool
    created_at: str
    digest_sha256: str


@dataclass(frozen=True)
class PreliminaryStudyReview:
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


class PreliminaryStudyValidationError(ValueError):
    pass


def _required(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PreliminaryStudyValidationError(f"{name} is required")
    return value.strip()


def _strings(value: Any, name: str, *, required: bool = False) -> list[str]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, (tuple, list)):
        raise PreliminaryStudyValidationError(f"{name} must be a list or tuple")
    result = [_required(x, f"{name}[{i}]") for i, x in enumerate(value)]
    if len(result) != len(set(result)):
        raise PreliminaryStudyValidationError(f"{name} contains duplicates")
    if required and not result:
        raise PreliminaryStudyValidationError(f"{name} cannot be empty")
    return result


def _digest(payload: Mapping[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def build_preliminary_study(data: PreliminaryStudyInput) -> PreliminaryStudyDossier:
    if not isinstance(data, PreliminaryStudyInput):
        raise TypeError("data must be PreliminaryStudyInput")
    project_id = _required(data.project_id, "project_id")
    request_id = _required(data.request_id, "request_id")
    idea = _required(data.originating_idea, "originating_idea")
    problem = _required(data.problem_statement, "problem_statement")
    context = _required(data.context_summary, "context_summary")
    users = _strings(data.target_users, "target_users", required=True)
    alternatives = _strings(data.current_alternatives, "current_alternatives", required=True)
    hypotheses = _strings(data.hypotheses, "hypotheses", required=True)
    constraints = _strings(data.constraints, "constraints")
    risks = _strings(data.preliminary_risks, "preliminary_risks")
    unknowns = _strings(data.critical_unknowns, "critical_unknowns")
    next_steps = _strings(data.recommended_next_steps, "recommended_next_steps", required=True)

    if isinstance(data.evidence, (str, bytes, bytearray)) or not isinstance(data.evidence, (tuple, list)):
        raise PreliminaryStudyValidationError("evidence must be a list or tuple")
    if isinstance(data.findings, (str, bytes, bytearray)) or not isinstance(data.findings, (tuple, list)):
        raise PreliminaryStudyValidationError("findings must be a list or tuple")
    evidence: list[dict[str, Any]] = []
    evidence_ids: set[str] = set()
    for i, item in enumerate(data.evidence):
        if not isinstance(item, PreliminaryEvidence):
            raise PreliminaryStudyValidationError(f"evidence[{i}] must be PreliminaryEvidence")
        eid = _required(item.evidence_id, f"evidence[{i}].evidence_id")
        if eid in evidence_ids:
            raise PreliminaryStudyValidationError(f"duplicate evidence_id: {eid}")
        evidence_ids.add(eid)
        kind = _required(item.evidence_type, f"{eid}.evidence_type").upper()
        verification = _required(item.verification_status, f"{eid}.verification_status").upper()
        if kind not in {"PRIMARY", "SECONDARY", "ESTIMATE", "ASSUMPTION"}:
            raise PreliminaryStudyValidationError(f"{eid}.evidence_type is invalid")
        if verification not in {"VERIFIED", "DECLARED_UNVERIFIED", "NOT_VERIFIABLE"}:
            raise PreliminaryStudyValidationError(f"{eid}.verification_status is invalid")
        if kind == "ASSUMPTION" and verification == "VERIFIED":
            raise PreliminaryStudyValidationError("an assumption cannot be VERIFIED")
        source_date = _required(item.source_date, f"{eid}.source_date")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", source_date):
            raise PreliminaryStudyValidationError(f"{eid}.source_date must be ISO YYYY-MM-DD")
        try:
            date.fromisoformat(source_date)
        except ValueError as exc:
            raise PreliminaryStudyValidationError(f"{eid}.source_date must be a real calendar date") from exc
        verification_record_ref = item.verification_record_ref.strip() if isinstance(item.verification_record_ref, str) else ""
        verified_by = item.verified_by.strip() if isinstance(item.verified_by, str) else ""
        verification_method = item.verification_method.strip() if isinstance(item.verification_method, str) else ""
        if verification == "VERIFIED" and not all((verification_record_ref, verified_by, verification_method)):
            raise PreliminaryStudyValidationError(
                f"{eid} VERIFIED evidence requires verification_record_ref, verified_by and verification_method"
            )
        evidence.append({
            "evidence_id": eid, "claim": _required(item.claim, f"{eid}.claim"),
            "source_ref": _required(item.source_ref, f"{eid}.source_ref"),
            "source_date": source_date, "evidence_type": kind,
            "verification_status": verification,
            "verification_record_ref": verification_record_ref,
            "verified_by": verified_by,
            "verification_method": verification_method,
            "limitations": _strings(item.limitations, f"{eid}.limitations"),
        })

    findings: list[dict[str, Any]] = []
    finding_ids: set[str] = set()
    conditions: list[str] = []
    blocked = False
    for i, item in enumerate(data.findings):
        if not isinstance(item, PreliminaryFinding):
            raise PreliminaryStudyValidationError(f"findings[{i}] must be PreliminaryFinding")
        fid = _required(item.finding_id, f"findings[{i}].finding_id")
        if fid in finding_ids:
            raise PreliminaryStudyValidationError(f"duplicate finding_id: {fid}")
        finding_ids.add(fid)
        if not isinstance(item.status, FindingStatus):
            raise PreliminaryStudyValidationError(f"{fid}.status must use FindingStatus")
        refs = _strings(item.evidence_ids, f"{fid}.evidence_ids")
        if set(refs) - evidence_ids:
            raise PreliminaryStudyValidationError(f"{fid} references unknown evidence")
        if item.status in {FindingStatus.SUPPORTED, FindingStatus.PARTIALLY_SUPPORTED} and not refs:
            raise PreliminaryStudyValidationError(f"{fid} supported or partially supported finding requires evidence references")
        if item.status in {FindingStatus.PARTIALLY_SUPPORTED, FindingStatus.UNKNOWN}:
            conditions.append(f"{fid} remains partially supported or unknown")
        if item.status == FindingStatus.UNSUPPORTED:
            blocked = True
        findings.append({
            "finding_id": fid, "question": _required(item.question, f"{fid}.question"),
            "status": item.status.value, "analysis": _required(item.analysis, f"{fid}.analysis"),
            "evidence_ids": refs,
            "implications": _strings(item.implications, f"{fid}.implications"),
        })

    if not findings:
        conditions.append("No preliminary findings were supplied")
    if not evidence:
        conditions.append("No evidence register was supplied")
    unverified = [e["evidence_id"] for e in evidence if e["verification_status"] != "VERIFIED"]
    if unverified:
        conditions.append("Evidence remains unverified: " + ", ".join(unverified))
    if unknowns:
        conditions.append("Critical unknowns remain: " + "; ".join(unknowns))
    if blocked:
        status, gate = StudyStatus.BLOCKED, "REVISE_OR_STOP"
    elif conditions:
        status, gate = StudyStatus.CONDITIONAL, "PIVOT_OR_COMPLETE_STUDY"
    else:
        status, gate = StudyStatus.READY_FOR_SCC_REVIEW, "RECOMMEND_STAGE_2"

    body = {
        "contract": CONTRACT, "project_id": project_id, "request_id": request_id,
        "stage": 1, "stage_name": "preliminary_study", "status": status.value,
        "originating_idea": idea, "problem_statement": problem, "context_summary": context,
        "target_users": users, "current_alternatives": alternatives, "hypotheses": hypotheses,
        "findings": findings, "evidence": evidence, "constraints": constraints,
        "preliminary_risks": risks, "critical_unknowns": unknowns,
        "recommended_next_steps": next_steps, "gate_recommendation": gate,
        "decision_conditions": conditions, "human_decision_required": True,
        "funding_authorized": False, "created_at": datetime.now(UTC).isoformat(),
    }
    return PreliminaryStudyDossier(**body, digest_sha256=_digest(body))


def verify_preliminary_study(dossier: PreliminaryStudyDossier) -> bool:
    if not isinstance(dossier, PreliminaryStudyDossier):
        return False
    try:
        body = asdict(dossier)
        expected = body.pop("digest_sha256", None)
        valid_status_gate = {
            StudyStatus.READY_FOR_SCC_REVIEW.value: "RECOMMEND_STAGE_2",
            StudyStatus.CONDITIONAL.value: "PIVOT_OR_COMPLETE_STUDY",
            StudyStatus.BLOCKED.value: "REVISE_OR_STOP",
        }
        return (
            dossier.contract == CONTRACT
            and dossier.stage == 1
            and dossier.stage_name == "preliminary_study"
            and dossier.status in valid_status_gate
            and dossier.gate_recommendation == valid_status_gate[dossier.status]
            and dossier.human_decision_required is True
            and dossier.funding_authorized is False
            and expected == _digest(body)
        )
    except (TypeError, ValueError):
        return False


def record_preliminary_study_review(
    dossier: PreliminaryStudyDossier, *, review_id: str, decision: Stage1Decision,
    reviewer_ref: str, reviewed_digest_sha256: str,
    comments: Sequence[str] = (), conditions: Sequence[str] = (),
) -> PreliminaryStudyReview:
    if not verify_preliminary_study(dossier):
        raise PreliminaryStudyValidationError("preliminary study digest is invalid")
    if not isinstance(decision, Stage1Decision):
        raise PreliminaryStudyValidationError("decision must use Stage1Decision")
    if _required(reviewed_digest_sha256, "reviewed_digest_sha256") != dossier.digest_sha256:
        raise PreliminaryStudyValidationError("review is not bound to current dossier")
    normalized_comments = _strings(comments, "comments")
    normalized_conditions = _strings(conditions, "conditions")
    if decision in {Stage1Decision.APPROVED, Stage1Decision.APPROVED_WITH_CONDITIONS}:
        if dossier.status != StudyStatus.READY_FOR_SCC_REVIEW.value:
            raise PreliminaryStudyValidationError("only READY_FOR_SCC_REVIEW can be approved")
    if decision == Stage1Decision.APPROVED_WITH_CONDITIONS and not normalized_conditions:
        raise PreliminaryStudyValidationError("conditional approval requires conditions")
    if decision != Stage1Decision.APPROVED_WITH_CONDITIONS and normalized_conditions:
        raise PreliminaryStudyValidationError("conditions require APPROVED_WITH_CONDITIONS")
    if decision == Stage1Decision.REJECTED and not normalized_comments:
        raise PreliminaryStudyValidationError("rejection requires a reason")
    body = {
        "contract": REVIEW_CONTRACT, "review_id": _required(review_id, "review_id"),
        "project_id": dossier.project_id, "request_id": dossier.request_id,
        "dossier_digest_sha256": dossier.digest_sha256, "decision": decision.value,
        "reviewer_ref": _required(reviewer_ref, "reviewer_ref"),
        "comments": normalized_comments, "conditions": normalized_conditions,
        "reviewed_at": datetime.now(UTC).isoformat(), "funding_authorized": False,
    }
    return PreliminaryStudyReview(**body, digest_sha256=_digest(body))


def verify_preliminary_study_review(
    review: PreliminaryStudyReview, dossier: PreliminaryStudyDossier
) -> bool:
    if not isinstance(review, PreliminaryStudyReview) or not verify_preliminary_study(dossier):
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
            and review.decision in {item.value for item in Stage1Decision}
            and bool(review.reviewer_ref.strip())
            and expected == _digest(body)
        )
    except (TypeError, ValueError):
        return False
