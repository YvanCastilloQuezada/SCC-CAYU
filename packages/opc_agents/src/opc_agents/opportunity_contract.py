"""Deterministic dossier contract for the five-phase opportunity review with six model-backed contributions.

The durable dossier records all six model-backed contributions: three independent
opinions, Red Team, integrator, and the independent SCC reviewer. Deterministic
verification remains code, not an agent.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping
import hashlib
import json

CONTRACT_ID = "scc.opportunity.evaluation.v1"
RECOMMENDATIONS = {"GO", "NO_GO", "PIVOT"}
OPINION_STATUSES = {"SUPPORT", "CONDITIONAL", "OPPOSE", "INSUFFICIENT_EVIDENCE"}
REQUIRED_OPINIONS = {
    "strategic": "opc.strategy",
    "technical": "sdlc.technical_feasibility",
    "financial": "sdlc.financial_feasibility",
}


class OpportunityContractError(ValueError):
    """Raised when the five-phase dossier is incomplete or inconsistent."""


def canonical_digest(value: Mapping[str, Any]) -> str:
    try:
        encoded = json.dumps(
            value, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise OpportunityContractError("digest input must be finite JSON data") from exc
    return hashlib.sha256(encoded).hexdigest()


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OpportunityContractError(f"{field} must be a non-empty string")
    return value.strip()


def _strings(value: Any, field: str) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(x, str) or not x.strip() for x in value):
        raise OpportunityContractError(f"{field} must be a list of non-empty strings")
    return [x.strip() for x in value]


def _evidence(value: Any, field: str) -> list[dict[str, Any]]:
    if not isinstance(value, list) or any(not isinstance(x, Mapping) for x in value):
        raise OpportunityContractError(f"{field} must be a list of evidence objects")
    rows = [dict(x) for x in value]
    for index, row in enumerate(rows):
        _text(row.get("claim"), f"{field}[{index}].claim")
        _text(row.get("source_ref"), f"{field}[{index}].source_ref")
    return rows


def _validate_opinion(role: str, raw: Mapping[str, Any]) -> dict[str, Any]:
    expected_agent = REQUIRED_OPINIONS[role]
    if not isinstance(raw, Mapping) or raw.get("agent_id") != expected_agent:
        raise OpportunityContractError(f"{role} opinion agent attribution mismatch")
    position = _text(raw.get("position"), f"{role}.position").upper()
    if position not in OPINION_STATUSES:
        raise OpportunityContractError(f"{role}.position is invalid")
    confidence = raw.get("confidence")
    if confidence is not None:
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            raise OpportunityContractError(f"{role}.confidence must be between 0 and 1")
        confidence = float(confidence)
    return {
        "role": role,
        "agent_id": expected_agent,
        "position": position,
        "summary": _text(raw.get("summary"), f"{role}.summary"),
        "evidence": _evidence(raw.get("evidence"), f"{role}.evidence"),
        "assumptions": _strings(raw.get("assumptions"), f"{role}.assumptions"),
        "risks": _strings(raw.get("risks"), f"{role}.risks"),
        "questions": _strings(raw.get("questions"), f"{role}.questions"),
        "confidence": confidence,
    }


def build_opportunity_dossier(
    *, project_id: str, plan_id: str, scc_task_id: str, request_id: str,
    authorization_ref: str, idea: str,
    opinions_raw: Mapping[str, Mapping[str, Any]],
    red_team_raw: Mapping[str, Any], integrator_raw: Mapping[str, Any],
    reviewer_raw: Mapping[str, Any], session_refs: Mapping[str, str],
) -> dict[str, Any]:
    """Build the five-phase dossier after all six model-backed contributions have completed."""
    project_id = _text(project_id, "project_id")
    plan_id = _text(plan_id, "plan_id")
    scc_task_id = _text(scc_task_id, "scc_task_id")
    request_id = _text(request_id, "request_id")
    authorization_ref = _text(authorization_ref, "authorization_ref")
    idea = _text(idea, "idea")
    if not isinstance(opinions_raw, Mapping) or set(opinions_raw) != set(REQUIRED_OPINIONS):
        raise OpportunityContractError("exactly three independent opinions are required")
    if not isinstance(session_refs, Mapping):
        raise OpportunityContractError("session_refs must be an object")

    opinions: dict[str, dict[str, Any]] = {}
    for role in REQUIRED_OPINIONS:
        opinion = _validate_opinion(role, {"agent_id": REQUIRED_OPINIONS[role], **dict(opinions_raw[role])})
        opinion["session_ref"] = _text(session_refs.get(role), f"{role}.session_ref")
        opinion["digest_sha256"] = canonical_digest(opinion)
        opinions[role] = opinion

    if not isinstance(red_team_raw, Mapping) or red_team_raw.get("agent_id") != "sdlc.red_team":
        raise OpportunityContractError("Red Team identity is missing or invalid")
    red_team = {
        "agent_id": "sdlc.red_team",
        "session_ref": _text(session_refs.get("red_team"), "red_team.session_ref"),
        "summary": _text(red_team_raw.get("summary"), "red_team.summary"),
        "objections": _strings(red_team_raw.get("objections"), "red_team.objections"),
        "unresolved_questions": _strings(red_team_raw.get("unresolved_questions"), "red_team.unresolved_questions"),
        "risks": _strings(red_team_raw.get("risks"), "red_team.risks"),
        "affected_opinions": _strings(red_team_raw.get("affected_opinions"), "red_team.affected_opinions"),
    }
    if any(role not in REQUIRED_OPINIONS for role in red_team["affected_opinions"]):
        raise OpportunityContractError("Red Team references an unknown opinion role")
    red_team["digest_sha256"] = canonical_digest(red_team)

    if not isinstance(integrator_raw, Mapping) or integrator_raw.get("agent_id") != "sdlc.committee_moderator":
        raise OpportunityContractError("integrator identity is missing or invalid")
    recommendation = _text(integrator_raw.get("recommendation"), "integrator.recommendation").upper()
    if recommendation not in RECOMMENDATIONS:
        raise OpportunityContractError("integrator recommendation is invalid")
    integrator = {
        "agent_id": "sdlc.committee_moderator",
        "session_ref": _text(session_refs.get("integrator"), "integrator.session_ref"),
        "recommendation": recommendation,
        "executive_summary": _text(integrator_raw.get("executive_summary"), "integrator.executive_summary"),
        "evidence": _evidence(integrator_raw.get("evidence"), "integrator.evidence"),
        "assumptions": _strings(integrator_raw.get("assumptions"), "integrator.assumptions"),
        "risks": _strings(integrator_raw.get("risks"), "integrator.risks"),
        "unresolved_questions": _strings(integrator_raw.get("unresolved_questions"), "integrator.unresolved_questions"),
        "opinion_digests": {role: opinions[role]["digest_sha256"] for role in REQUIRED_OPINIONS},
        "red_team_digest": red_team["digest_sha256"],
    }
    # The integrator cannot erase adversarial findings.
    integrator["risks"] = list(dict.fromkeys(integrator["risks"] + red_team["risks"]))
    integrator["unresolved_questions"] = list(dict.fromkeys(
        integrator["unresolved_questions"] + red_team["unresolved_questions"]
    ))
    if recommendation == "GO" and (
        not integrator["evidence"] or integrator["unresolved_questions"]
        or any(op["position"] != "SUPPORT" for op in opinions.values())
    ):
        integrator["recommendation"] = "PIVOT"
    integrator["digest_sha256"] = canonical_digest(integrator)

    if not isinstance(reviewer_raw, Mapping) or reviewer_raw.get("agent_id") != "scc.reviewer":
        raise OpportunityContractError("reviewer identity is missing or invalid")
    reviewer_approved = reviewer_raw.get("approved")
    if not isinstance(reviewer_approved, bool):
        raise OpportunityContractError("reviewer.approved must be a boolean")
    reviewer_issues_raw = reviewer_raw.get("issues")
    if not isinstance(reviewer_issues_raw, list):
        raise OpportunityContractError("reviewer.issues must be a list")
    reviewer_issues = []
    for index, issue in enumerate(reviewer_issues_raw):
        if not isinstance(issue, Mapping):
            raise OpportunityContractError(f"reviewer.issues[{index}] must be an object")
        severity = _text(issue.get("severity"), f"reviewer.issues[{index}].severity").lower()
        if severity not in {"critical", "important", "minor"}:
            raise OpportunityContractError(f"reviewer.issues[{index}].severity is invalid")
        reviewer_issues.append({
            "severity": severity,
            "description": _text(issue.get("description"), f"reviewer.issues[{index}].description"),
        })
    reviewer = {
        "agent_id": "scc.reviewer",
        "session_ref": _text(session_refs.get("reviewer"), "reviewer.session_ref"),
        "approved": reviewer_approved,
        "issues": reviewer_issues,
        "suggestions": _strings(reviewer_raw.get("suggestions"), "reviewer.suggestions"),
    }
    if not reviewer_approved or any(issue["severity"] in {"critical", "important"} for issue in reviewer_issues):
        raise OpportunityContractError("reviewer rejected the dossier or reported a blocking issue")
    reviewer["digest_sha256"] = canonical_digest(reviewer)

    body = {
        "contract": CONTRACT_ID, "project_id": project_id, "plan_id": plan_id,
        "scc_task_id": scc_task_id, "request_id": request_id,
        "authorization_ref": authorization_ref, "idea": idea, "opinions": opinions,
        "red_team": red_team, "integrator": integrator, "reviewer": reviewer,
        "phase_status": {
            "1_independent_assessments": "COMPLETED",
            "2_adversarial_review": "COMPLETED",
            "3_integrator_synthesis": "COMPLETED",
            "4_contract_verification": "VERIFIED",
            "5_scc_governance_handoff": "PENDING_SCC_DECISION",
        },
        "verification_status": "VERIFIED", "human_decision_required": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    dossier = {**body, "digest_sha256": canonical_digest(body)}
    verify_opportunity_dossier(dossier)
    return dossier


def verify_opportunity_dossier(dossier: Mapping[str, Any]) -> bool:
    """Recompute every digest and enforce the dossier's structural invariants."""
    if not isinstance(dossier, Mapping):
        raise OpportunityContractError("dossier must be an object")
    body = dict(dossier)
    digest = body.pop("digest_sha256", None)
    if not isinstance(digest, str) or canonical_digest(body) != digest:
        raise OpportunityContractError("dossier digest mismatch")
    if body.get("contract") != CONTRACT_ID or body.get("verification_status") != "VERIFIED":
        raise OpportunityContractError("contract or verification status invalid")
    if body.get("human_decision_required") is not True:
        raise OpportunityContractError("human SCC decision must remain mandatory")
    for key in ("project_id", "plan_id", "scc_task_id", "request_id", "authorization_ref", "idea"):
        _text(body.get(key), key)
    opinions = body.get("opinions")
    if not isinstance(opinions, Mapping) or set(opinions) != set(REQUIRED_OPINIONS):
        raise OpportunityContractError("exactly three independent opinions are required")
    for role in REQUIRED_OPINIONS:
        record = dict(opinions[role])
        record_digest = record.pop("digest_sha256", None)
        if not isinstance(record_digest, str) or canonical_digest(record) != record_digest:
            raise OpportunityContractError(f"{role} opinion digest mismatch")
        _validate_opinion(role, record)
        _text(record.get("session_ref"), f"{role}.session_ref")
    for name, agent_id, required in (
        ("red_team", "sdlc.red_team", ("summary",)),
        ("integrator", "sdlc.committee_moderator", ("executive_summary",)),
    ):
        record = dict(body.get(name) or {})
        record_digest = record.pop("digest_sha256", None)
        if record.get("agent_id") != agent_id or not isinstance(record_digest, str) or canonical_digest(record) != record_digest:
            raise OpportunityContractError(f"{name} digest or attribution mismatch")
        _text(record.get("session_ref"), f"{name}.session_ref")
        for key in required:
            _text(record.get(key), f"{name}.{key}")
    reviewer = dict(body.get("reviewer") or {})
    reviewer_digest = reviewer.pop("digest_sha256", None)
    if reviewer.get("agent_id") != "scc.reviewer" or not isinstance(reviewer_digest, str) or canonical_digest(reviewer) != reviewer_digest:
        raise OpportunityContractError("reviewer digest or attribution mismatch")
    _text(reviewer.get("session_ref"), "reviewer.session_ref")
    if reviewer.get("approved") is not True:
        raise OpportunityContractError("reviewer approval is not affirmative")
    reviewer_issues = reviewer.get("issues")
    if not isinstance(reviewer_issues, list):
        raise OpportunityContractError("reviewer issues must be a list")
    for index, issue in enumerate(reviewer_issues):
        if not isinstance(issue, Mapping) or issue.get("severity") not in {"critical", "important", "minor"}:
            raise OpportunityContractError(f"reviewer issue {index} is invalid")
        _text(issue.get("description"), f"reviewer.issues[{index}].description")
        if issue["severity"] in {"critical", "important"}:
            raise OpportunityContractError("reviewer contains a blocking issue")
    _strings(reviewer.get("suggestions"), "reviewer.suggestions")
    red = body["red_team"]
    _strings(red.get("objections"), "red_team.objections")
    _strings(red.get("unresolved_questions"), "red_team.unresolved_questions")
    _strings(red.get("risks"), "red_team.risks")
    integrator = body["integrator"]
    if integrator.get("recommendation") not in RECOMMENDATIONS:
        raise OpportunityContractError("integrator recommendation invalid")
    _evidence(integrator.get("evidence"), "integrator.evidence")
    _strings(integrator.get("assumptions"), "integrator.assumptions")
    _strings(integrator.get("risks"), "integrator.risks")
    _strings(integrator.get("unresolved_questions"), "integrator.unresolved_questions")
    expected_opinion_digests = {
        role: opinions[role]["digest_sha256"] for role in REQUIRED_OPINIONS
    }
    if integrator.get("opinion_digests") != expected_opinion_digests:
        raise OpportunityContractError("integrator opinion references do not match originals")
    if integrator.get("red_team_digest") != red["digest_sha256"]:
        raise OpportunityContractError("integrator Red Team reference does not match")
    if not set(red.get("unresolved_questions", [])).issubset(set(integrator["unresolved_questions"])):
        raise OpportunityContractError("integrator omitted Red Team unresolved questions")
    if not set(red.get("risks", [])).issubset(set(integrator["risks"])):
        raise OpportunityContractError("integrator omitted Red Team risks")
    if integrator["recommendation"] == "GO" and (
        not integrator["evidence"] or integrator["unresolved_questions"]
        or any(opinions[role]["position"] != "SUPPORT" for role in REQUIRED_OPINIONS)
    ):
        raise OpportunityContractError("GO violates the deterministic acceptance gate")
    phases = body.get("phase_status")
    expected_phases = {
        "1_independent_assessments": "COMPLETED",
        "2_adversarial_review": "COMPLETED",
        "3_integrator_synthesis": "COMPLETED",
        "4_contract_verification": "VERIFIED",
        "5_scc_governance_handoff": "PENDING_SCC_DECISION",
    }
    if phases != expected_phases:
        raise OpportunityContractError("five-phase completion state is invalid")
    return True
