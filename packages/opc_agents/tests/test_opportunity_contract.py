import copy

import pytest

from opc_agents.opportunity_contract import (
    OpportunityContractError,
    build_opportunity_dossier,
    canonical_digest,
    verify_opportunity_dossier,
)


def sample_dossier():
    opinions = {
        "strategic": {
            "position": "SUPPORT", "summary": "Alineación estratégica suficiente.",
            "evidence": [{"claim": "Demanda documentada", "source_ref": "evidence:market-1"}],
            "assumptions": [], "risks": [], "questions": [], "confidence": 0.8,
        },
        "technical": {
            "position": "SUPPORT", "summary": "La solución es técnicamente realizable.",
            "evidence": [{"claim": "Arquitectura viable", "source_ref": "evidence:tech-1"}],
            "assumptions": [], "risks": [], "questions": [], "confidence": 0.85,
        },
        "financial": {
            "position": "SUPPORT", "summary": "El escenario base es rentable.",
            "evidence": [{"claim": "Flujo de caja modelado", "source_ref": "evidence:finance-1"}],
            "assumptions": [], "risks": [], "questions": [], "confidence": 0.75,
        },
    }
    red_team = {
        "agent_id": "sdlc.red_team", "summary": "No se detectan contradicciones críticas.",
        "objections": [], "unresolved_questions": [], "risks": [], "affected_opinions": [],
    }
    integrator = {
        "agent_id": "sdlc.committee_moderator", "recommendation": "GO",
        "executive_summary": "Los tres dictámenes respaldan avanzar.",
        "evidence": [{"claim": "Expediente documentado", "source_ref": "evidence:dossier"}],
        "assumptions": [], "risks": [], "unresolved_questions": [],
    }
    reviewer = {
        "agent_id": "scc.reviewer", "approved": True,
        "issues": [], "suggestions": [],
    }
    return build_opportunity_dossier(
        project_id="P-1", plan_id="PLAN-1", scc_task_id="SCC-TASK-1",
        request_id="R-1", authorization_ref="SCC-AUTH-1",
        snapshot_id="pcs-1", snapshot_digest="sha256:" + "a" * 64,
        idea="Plataforma de gestión", opinions_raw=opinions, red_team_raw=red_team,
        integrator_raw=integrator, reviewer_raw=reviewer,
        session_refs={
            "strategic": "session-s", "technical": "session-t",
            "financial": "session-f", "red_team": "session-r",
            "integrator": "session-i", "reviewer": "session-v",
        },
    )


def test_builds_verified_five_phase_dossier():
    dossier = sample_dossier()
    assert verify_opportunity_dossier(dossier)
    assert set(dossier["opinions"]) == {"strategic", "technical", "financial"}
    assert dossier["red_team"]["agent_id"] == "sdlc.red_team"
    assert dossier["integrator"]["agent_id"] == "sdlc.committee_moderator"
    assert dossier["reviewer"]["agent_id"] == "scc.reviewer"
    assert dossier["reviewer"]["approved"] is True
    assert dossier["phase_status"]["5_scc_governance_handoff"] == "PENDING_SCC_DECISION"
    assert dossier["human_decision_required"] is True
    assert dossier["plan_id"] == "PLAN-1"
    assert dossier["scc_task_id"] == "SCC-TASK-1"


def test_snapshot_digest_must_be_canonical_sha256():
    dossier = sample_dossier()
    dossier["snapshot_digest"] = "not-a-digest"
    body = dict(dossier)
    body.pop("digest_sha256")
    dossier["digest_sha256"] = canonical_digest(body)
    with pytest.raises(OpportunityContractError, match="snapshot_digest"):
        verify_opportunity_dossier(dossier)


def test_red_team_questions_and_risks_cannot_be_erased_by_integrator():
    opinions = {
        role: {
            "position": "SUPPORT", "summary": f"{role} opinion",
            "evidence": [{"claim": "claim", "source_ref": f"evidence:{role}"}],
            "assumptions": [], "risks": [], "questions": [],
        }
        for role in ("strategic", "technical", "financial")
    }
    red_team = {
        "agent_id": "sdlc.red_team", "summary": "Critical demand gap.",
        "objections": ["No validated customer interviews."],
        "unresolved_questions": ["Is there paying demand?"],
        "risks": ["Demand is unverified."], "affected_opinions": ["strategic"],
    }
    integrator = {
        "agent_id": "sdlc.committee_moderator", "recommendation": "GO",
        "executive_summary": "Go",
        "evidence": [{"claim": "claim", "source_ref": "evidence:1"}],
        "assumptions": [], "risks": [], "unresolved_questions": [],
    }
    dossier = build_opportunity_dossier(
        project_id="P-2", plan_id="PLAN-2", scc_task_id="SCC-TASK-2",
        request_id="R-2", authorization_ref="AUTH-2", idea="Idea",
        snapshot_id="pcs-2", snapshot_digest="sha256:" + "b" * 64,
        opinions_raw=opinions, red_team_raw=red_team, integrator_raw=integrator,
        reviewer_raw={"agent_id": "scc.reviewer", "approved": True, "issues": [], "suggestions": []},
        session_refs={key: f"session-{key}" for key in
                      ("strategic", "technical", "financial", "red_team", "integrator", "reviewer")},
    )
    assert dossier["integrator"]["recommendation"] == "PIVOT"
    assert "Is there paying demand?" in dossier["integrator"]["unresolved_questions"]
    assert "Demand is unverified." in dossier["integrator"]["risks"]


def test_non_supporting_opinion_prevents_go_even_after_rehash():
    dossier = copy.deepcopy(sample_dossier())
    dossier["opinions"]["technical"]["position"] = "CONDITIONAL"
    opinion = dict(dossier["opinions"]["technical"])
    opinion.pop("digest_sha256")
    dossier["opinions"]["technical"]["digest_sha256"] = canonical_digest(opinion)
    body = dict(dossier)
    body.pop("digest_sha256")
    dossier["digest_sha256"] = canonical_digest(body)
    with pytest.raises(OpportunityContractError):
        verify_opportunity_dossier(dossier)


def test_tampered_original_opinion_is_rejected():
    dossier = sample_dossier()
    dossier["opinions"]["strategic"]["summary"] = "Tampered"
    with pytest.raises(OpportunityContractError):
        verify_opportunity_dossier(dossier)


def test_integrator_cannot_substitute_another_original_opinion_digest():
    dossier = sample_dossier()
    dossier["integrator"]["opinion_digests"]["strategic"] = "0" * 64
    integrator = dict(dossier["integrator"])
    integrator.pop("digest_sha256")
    dossier["integrator"]["digest_sha256"] = canonical_digest(integrator)
    body = dict(dossier)
    body.pop("digest_sha256")
    dossier["digest_sha256"] = canonical_digest(body)
    with pytest.raises(OpportunityContractError):
        verify_opportunity_dossier(dossier)


def test_wrong_red_team_agent_identity_is_rejected():
    opinions = {
        role: {"position": "SUPPORT", "summary": "OK", "evidence": [],
               "assumptions": [], "risks": [], "questions": []}
        for role in ("strategic", "technical", "financial")
    }
    with pytest.raises(OpportunityContractError):
        build_opportunity_dossier(
            project_id="P", plan_id="PLAN", scc_task_id="SCC-TASK",
            request_id="R", authorization_ref="AUTH", idea="Idea",
            snapshot_id="pcs-3", snapshot_digest="sha256:" + "c" * 64,
            opinions_raw=opinions,
            red_team_raw={"agent_id": "opc.audit", "summary": "No", "objections": [],
                          "unresolved_questions": [], "risks": [], "affected_opinions": []},
            integrator_raw={"agent_id": "sdlc.committee_moderator", "recommendation": "PIVOT",
                            "executive_summary": "Review", "evidence": [], "assumptions": [],
                            "risks": [], "unresolved_questions": []},
            reviewer_raw={"agent_id": "scc.reviewer", "approved": True, "issues": [], "suggestions": []},
            session_refs={key: f"session-{key}" for key in
                          ("strategic", "technical", "financial", "red_team", "integrator", "reviewer")},
        )


def test_canonical_digest_rejects_non_finite_json_numbers():
    with pytest.raises(OpportunityContractError, match="finite JSON"):
        canonical_digest({"invalid": float("nan")})


def test_independent_reviewer_blocks_critical_or_important_findings():
    dossier = sample_dossier()
    dossier["reviewer"]["issues"] = [
        {"severity": "critical", "description": "Authorization scope is inconsistent."}
    ]
    reviewer = dict(dossier["reviewer"])
    reviewer.pop("digest_sha256")
    dossier["reviewer"]["digest_sha256"] = canonical_digest(reviewer)
    body = dict(dossier)
    body.pop("digest_sha256")
    dossier["digest_sha256"] = canonical_digest(body)
    with pytest.raises(OpportunityContractError, match="blocking issue"):
        verify_opportunity_dossier(dossier)


def test_independent_reviewer_digest_tampering_is_rejected():
    dossier = sample_dossier()
    dossier["reviewer"]["suggestions"] = ["Tampered suggestion"]
    body = dict(dossier)
    body.pop("digest_sha256")
    dossier["digest_sha256"] = canonical_digest(body)
    with pytest.raises(OpportunityContractError, match="reviewer digest"):
        verify_opportunity_dossier(dossier)


def test_independent_reviewer_must_be_approved():
    dossier = sample_dossier()
    dossier["reviewer"]["approved"] = False
    reviewer = dict(dossier["reviewer"])
    reviewer.pop("digest_sha256")
    dossier["reviewer"]["digest_sha256"] = canonical_digest(reviewer)
    body = dict(dossier)
    body.pop("digest_sha256")
    dossier["digest_sha256"] = canonical_digest(body)
    with pytest.raises(OpportunityContractError, match="did not approve"):
        verify_opportunity_dossier(dossier)
