import hashlib
import json

from opc_agents.committee import CommitteeResult
from opc_agents.preinvestment import (
    AssessmentStatus, DimensionAssessment, EvidenceRecord, PreinvestmentInput,
    ReviewDecision, build_preinvestment_dossier, record_preinvestment_review,
)


def approved_stage2():
    body = dict(
        contract="scc.cayu.committee_result.v1", request_id="REQ-001", project_id="PRJ-001",
        recommendation="GO", executive_summary="Evidence-based committee synthesis",
        opinions=[{"agent_id":"sdlc.cto","position":"SUPPORT","summary":"Reviewed"}],
        round_summaries=[{"round":1,"summary":"Red Team completed"}],
        evidence=[{"claim":"Problem confirmed","source_ref":"interview:001"}],
        assumptions=[], risks=[], unresolved_questions=[],
        human_decision_required=True, created_at="2026-12-18T00:00:00+00:00",
    )
    digest=hashlib.sha256(json.dumps(body,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    committee=CommitteeResult(**body,digest_sha256=digest)
    evidence=(
        EvidenceRecord("E-COM","Customer problem confirmed","PRIMARY","interview:001","2026-12-01","VERIFIED"),
        EvidenceRecord("E-TEC","Technical proof of concept","PRIMARY","poc:001","2026-12-02","VERIFIED"),
        EvidenceRecord("E-LEG","Legal review","SECONDARY","legal:001","2026-12-03","VERIFIED"),
        EvidenceRecord("E-FIN","Cost estimate","ESTIMATE","cost:001","2026-12-04","VERIFIED"),
    )
    assessments={
        "commercial":DimensionAssessment(AssessmentStatus.VALIDATED,"Customer interviews",("Problem confirmed",),(),(),("E-COM",)),
        "technical":DimensionAssessment(AssessmentStatus.VALIDATED,"Proof of concept",("Core workflow works",),(),(),("E-TEC",)),
        "legal":DimensionAssessment(AssessmentStatus.VALIDATED,"Legal review",("No blocking issue identified",),(),(),("E-LEG",)),
        "financial":DimensionAssessment(AssessmentStatus.VALIDATED,"Cost model review",("Baseline cost estimated",),(),(),("E-FIN",)),
    }
    dossier=build_preinvestment_dossier(PreinvestmentInput(
        project_id="PRJ-001",request_id="REQ-001",idea="Build SaaS BIM",
        problem_definition="Small practices lack coordinated workflows",
        target_customer="Small architecture firms",proposed_value="Reduce coordination effort",
        committee_result=committee,assessments=assessments,evidence=evidence,
        alternatives=("Build product","Use existing platform"),critical_unknowns=(),
    ))
    review=record_preinvestment_review(
        dossier,review_id="REV-STAGE2",decision=ReviewDecision.APPROVED,
        reviewer_ref="scc-reviewer:stage2",reviewed_digest_sha256=dossier.digest_sha256,
    )
    return dossier, review
