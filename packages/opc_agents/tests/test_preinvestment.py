import hashlib
import json
from dataclasses import replace
import pytest

from opc_agents.committee import CommitteeResult
from opc_agents.preliminary_study import (
    FindingStatus, PreliminaryEvidence, PreliminaryFinding, PreliminaryStudyInput,
    Stage1Decision, build_preliminary_study, record_preliminary_study_review,
)
from opc_agents.preinvestment import (
    AssessmentStatus, DimensionAssessment, EvidenceRecord, PreinvestmentInput,
    PreinvestmentValidationError, ReviewDecision, build_preinvestment_dossier,
    record_preinvestment_review, verify_preinvestment_dossier,
    verify_preinvestment_review,
)


def committee_result(recommendation="GO", questions=None, evidence=None):
    body = dict(
        contract="scc.cayu.committee_result.v1", request_id="REQ-2", project_id="PRJ-2",
        recommendation=recommendation, executive_summary="Committee synthesis",
        opinions=[{"agent_id":"sdlc.cto","position":"SUPPORT","summary":"Feasible"}],
        round_summaries=[{"round":1,"summary":"Red team review"}],
        evidence=evidence if evidence is not None else [{"claim":"Pilot interviews support demand","source_ref":"interview:01"}],
        assumptions=[], risks=[], unresolved_questions=questions or [],
        human_decision_required=True, created_at="2026-12-18T00:00:00+00:00",
    )
    digest=hashlib.sha256(json.dumps(body,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return CommitteeResult(**body,digest_sha256=digest)


def approved_stage1(project_id="PRJ-2", request_id="REQ-2"):
    evidence = (
        PreliminaryEvidence("EV-1", "User interviews", "file://interviews.csv", "2026-12-10",
            "PRIMARY", "VERIFIED", (), "scc-evidence:EV-1", "scc-reviewer:research", "source inspection"),
        PreliminaryEvidence("EV-2", "Alternatives review", "https://example.org/alternatives", "2026-12-11",
            "SECONDARY", "VERIFIED", (), "scc-evidence:EV-2", "scc-reviewer:research", "source review"),
    )
    findings = (
        PreliminaryFinding("F-1", "Problem exists", FindingStatus.SUPPORTED,
            "Interviews document recurring friction.", ("EV-1",)),
        PreliminaryFinding("F-2", "Alternatives exist", FindingStatus.SUPPORTED,
            "Substitute solutions were identified.", ("EV-2",)),
    )
    dossier = build_preliminary_study(PreliminaryStudyInput(
        project_id=project_id, request_id=request_id, originating_idea="Build a project collaboration product",
        problem_statement="Teams lose time coordinating project information.",
        context_summary="Exploratory study.", target_users=("Small practices",),
        current_alternatives=("Spreadsheets", "Existing platforms"), hypotheses=("Problem is recurring",),
        findings=findings, evidence=evidence, constraints=(), preliminary_risks=(),
        critical_unknowns=(), recommended_next_steps=("Quantify demand",),
    ))
    review = record_preliminary_study_review(
        dossier, review_id="REV-STAGE1", decision=Stage1Decision.APPROVED,
        reviewer_ref="scc-reviewer:stage1", reviewed_digest_sha256=dossier.digest_sha256,
    )
    return dossier, review


def sample_input(**overrides):
    evidence=(
        EvidenceRecord("E-COM","Customer interviews indicate a problem","PRIMARY","interview:01","2026-12-01","VERIFIED"),
        EvidenceRecord("E-TEC","Prototype validates core workflow","PRIMARY","prototype:01","2026-12-02","VERIFIED"),
        EvidenceRecord("E-LEG","Initial legal review completed","SECONDARY","legal-memo:01","2026-12-03","VERIFIED"),
        EvidenceRecord("E-FIN","Cost model reviewed","ESTIMATE","cost-model:01","2026-12-04","VERIFIED"),
    )
    assessments={name:DimensionAssessment(
        AssessmentStatus.VALIDATED,"Documented review",(f"{name} finding",),(),(),(f"E-{name[:3].upper()}",)
    ) for name in ("commercial","technical","legal","financial")}
    stage1, stage1_review = approved_stage1()
    values=dict(
        project_id="PRJ-2",request_id="REQ-2",idea="Build a project collaboration product",
        problem_definition="Teams lose time coordinating project information",
        target_customer="Small architecture practices",proposed_value="Reduce coordination overhead",
        committee_result=committee_result(),assessments=assessments,evidence=evidence,
        alternatives=("Build product","Use existing platform"),critical_unknowns=(),proposed_pivot="",
        preliminary_study_dossier=stage1, preliminary_study_review=stage1_review,
    )
    values.update(overrides)
    return PreinvestmentInput(**values)


def test_valid_preinvestment_dossier_is_ready_for_scc_decision():
    dossier=build_preinvestment_dossier(sample_input())
    assert dossier.stage==2
    assert dossier.status=="READY_FOR_SCC_DECISION"
    assert dossier.gate_recommendation=="GO"
    assert dossier.funding_authorized is False
    assert verify_preinvestment_dossier(dossier)


def test_committee_digest_tampering_is_rejected():
    bad=replace(committee_result(),executive_summary="tampered")
    with pytest.raises(PreinvestmentValidationError,match="valid committee"):
        build_preinvestment_dossier(sample_input(committee_result=bad))


def test_committee_project_request_mismatch_is_rejected():
    with pytest.raises(PreinvestmentValidationError,match="valid committee"):
        build_preinvestment_dossier(sample_input(committee_result=replace(committee_result(),project_id="OTHER")))


def test_exact_four_assessment_dimensions_required():
    assessments=dict(sample_input().assessments)
    del assessments["legal"]
    with pytest.raises(PreinvestmentValidationError,match="exactly"):
        build_preinvestment_dossier(sample_input(assessments=assessments))


def test_validated_dimension_requires_evidence():
    assessments=dict(sample_input().assessments)
    assessments["commercial"]=replace(assessments["commercial"],evidence_ids=())
    with pytest.raises(PreinvestmentValidationError,match="requires evidence"):
        build_preinvestment_dossier(sample_input(assessments=assessments))


def test_unknown_evidence_reference_rejected():
    assessments=dict(sample_input().assessments)
    assessments["commercial"]=replace(assessments["commercial"],evidence_ids=("MISSING",))
    with pytest.raises(PreinvestmentValidationError,match="unknown evidence"):
        build_preinvestment_dossier(sample_input(assessments=assessments))


def test_unverified_evidence_forces_conditional_gate():
    evidence=list(sample_input().evidence)
    evidence[0]=replace(evidence[0],verification_status="DECLARED_UNVERIFIED")
    dossier=build_preinvestment_dossier(sample_input(evidence=tuple(evidence)))
    assert dossier.status=="CONDITIONAL"
    assert dossier.gate_recommendation=="PIVOT"


def test_assumption_cannot_be_marked_verified():
    evidence=list(sample_input().evidence)
    evidence[0]=replace(evidence[0],evidence_type="ASSUMPTION")
    with pytest.raises(PreinvestmentValidationError,match="assumption cannot"):
        build_preinvestment_dossier(sample_input(evidence=tuple(evidence)))


def test_critical_unknowns_force_pivot():
    dossier=build_preinvestment_dossier(sample_input(critical_unknowns=("Willingness to pay is untested",)))
    assert dossier.gate_recommendation=="PIVOT"


def test_committee_pivot_cannot_be_upgraded_to_go():
    dossier=build_preinvestment_dossier(sample_input(committee_result=committee_result("PIVOT")))
    assert dossier.gate_recommendation=="PIVOT"


def test_committee_no_go_blocks_stage():
    dossier=build_preinvestment_dossier(sample_input(committee_result=committee_result("NO_GO")))
    assert dossier.status=="NOT_VIABLE"
    assert dossier.gate_recommendation=="NO_GO"


def test_committee_go_with_unresolved_questions_forces_pivot():
    dossier=build_preinvestment_dossier(sample_input(committee_result=committee_result("GO",["Need validate pricing"])))
    assert dossier.gate_recommendation=="PIVOT"


def test_scc_approval_bound_to_exact_stage2_digest():
    dossier=build_preinvestment_dossier(sample_input())
    review=record_preinvestment_review(
        dossier,review_id="REV-2",decision=ReviewDecision.APPROVED,
        reviewer_ref="scc-reviewer:01",reviewed_digest_sha256=dossier.digest_sha256,
    )
    assert verify_preinvestment_review(review,dossier)
    assert review.funding_authorized is False
    assert not verify_preinvestment_review(review,replace(dossier,idea="Changed"))


def test_scc_cannot_approve_pivot_dossier():
    dossier=build_preinvestment_dossier(sample_input(critical_unknowns=("Unresolved market risk",)))
    with pytest.raises(PreinvestmentValidationError,match="only READY"):
        record_preinvestment_review(
            dossier,review_id="REV-3",decision=ReviewDecision.APPROVED,
            reviewer_ref="scc-reviewer:01",reviewed_digest_sha256=dossier.digest_sha256,
        )


def test_conditional_approval_requires_conditions():
    dossier=build_preinvestment_dossier(sample_input())
    with pytest.raises(PreinvestmentValidationError,match="requires conditions"):
        record_preinvestment_review(
            dossier,review_id="REV-4",decision=ReviewDecision.APPROVED_WITH_CONDITIONS,
            reviewer_ref="scc-reviewer:01",reviewed_digest_sha256=dossier.digest_sha256,
        )


def test_rejection_requires_reason():
    dossier=build_preinvestment_dossier(sample_input())
    with pytest.raises(PreinvestmentValidationError,match="requires a reason"):
        record_preinvestment_review(
            dossier,review_id="REV-5",decision=ReviewDecision.REJECTED,
            reviewer_ref="scc-reviewer:01",reviewed_digest_sha256=dossier.digest_sha256,
        )



def test_stage2_requires_stage1_dossier_and_scc_approval():
    values = sample_input()
    with pytest.raises(PreinvestmentValidationError, match="Stage 1 preliminary-study dossier"):
        build_preinvestment_dossier(replace(values, preliminary_study_dossier=None))
    with pytest.raises(PreinvestmentValidationError, match="exact SCC APPROVED"):
        build_preinvestment_dossier(replace(
            values,
            preliminary_study_review=record_preliminary_study_review(
                values.preliminary_study_dossier, review_id="REV-CHANGES",
                decision=Stage1Decision.CHANGES_REQUESTED,
                reviewer_ref="scc-reviewer:stage1",
                reviewed_digest_sha256=values.preliminary_study_dossier.digest_sha256,
            ),
        ))


def test_stage2_rejects_stage1_from_another_project():
    wrong_dossier, wrong_review = approved_stage1("OTHER-PROJECT", "REQ-2")
    with pytest.raises(PreinvestmentValidationError, match="Stage 1 project/request mismatch"):
        build_preinvestment_dossier(sample_input(
            preliminary_study_dossier=wrong_dossier,
            preliminary_study_review=wrong_review,
        ))


def test_stage2_dossier_and_review_survive_sqlite_reopen(tmp_path):
    from opc_agents.preinvestment_store import SQLitePreinvestmentStore

    dossier = build_preinvestment_dossier(sample_input())
    review = record_preinvestment_review(
        dossier, review_id="REV-STAGE2-STORE",
        decision=ReviewDecision.APPROVED,
        reviewer_ref="scc-reviewer:stage2",
        reviewed_digest_sha256=dossier.digest_sha256,
    )
    database = tmp_path / "canonical-scc.sqlite3"
    first = SQLitePreinvestmentStore(database)
    first.put_dossier("DOSSIER-STAGE2-STORE", dossier)
    first.put_review("DOSSIER-STAGE2-STORE", review)

    reopened = SQLitePreinvestmentStore(database)
    assert reopened.get_dossier("DOSSIER-STAGE2-STORE") == dossier
    assert reopened.get_review(review.review_id) == review
    assert reopened.get_dossier_for_review(review.review_id) == dossier
    assert reopened.get_dossier_by_scope(
        project_id=dossier.project_id,
        request_id=dossier.request_id,
        digest_sha256=dossier.digest_sha256,
    ) == dossier


def test_stage2_store_rejects_changed_content_and_review_scope(tmp_path):
    from opc_agents.preinvestment_store import (
        PreinvestmentStoreError, SQLitePreinvestmentStore,
    )

    dossier = build_preinvestment_dossier(sample_input())
    review = record_preinvestment_review(
        dossier, review_id="REV-STAGE2-STORE-NEG",
        decision=ReviewDecision.APPROVED,
        reviewer_ref="scc-reviewer:stage2",
        reviewed_digest_sha256=dossier.digest_sha256,
    )
    store = SQLitePreinvestmentStore(tmp_path / "canonical-scc.sqlite3")
    store.put_dossier("DOSSIER-STAGE2-STORE-NEG", dossier)

    with pytest.raises(PreinvestmentStoreError, match="integrity verification"):
        store.put_dossier(
            "DOSSIER-STAGE2-STORE-NEG",
            replace(dossier, idea="changed after approval"),
        )
    with pytest.raises(PreinvestmentStoreError, match="does not match"):
        store.put_review(
            "DOSSIER-STAGE2-STORE-NEG",
            replace(review, decision=ReviewDecision.REJECTED.value),
        )


def test_stage2_review_decision_binding_is_immutable(tmp_path):
    from opc_agents.preinvestment_store import (
        PreinvestmentStoreError, SQLitePreinvestmentStore,
    )

    dossier = build_preinvestment_dossier(sample_input())
    review = record_preinvestment_review(
        dossier, review_id="REV-STAGE2-BIND",
        decision=ReviewDecision.APPROVED,
        reviewer_ref="scc-reviewer:stage2",
        reviewed_digest_sha256=dossier.digest_sha256,
    )
    store = SQLitePreinvestmentStore(tmp_path / "canonical-scc.sqlite3")
    store.put_dossier("DOSSIER-STAGE2-BIND", dossier)
    store.put_review("DOSSIER-STAGE2-BIND", review)
    binding = {
        "review_id": review.review_id,
        "decision_id": "SCC-DECISION-STAGE2-1",
        "decision_record_digest_sha256": "a" * 64,
        "created_at": "2026-12-28T00:00:00+00:00",
    }
    store.bind_review_decision(**binding)
    assert store.get_review_decision_binding(review.review_id) == binding
    store.bind_review_decision(**binding)
    with pytest.raises(PreinvestmentStoreError, match="already bound"):
        store.bind_review_decision(
            review_id=review.review_id,
            decision_id="SCC-DECISION-STAGE2-2",
            decision_record_digest_sha256="b" * 64,
            created_at="2026-12-28T00:01:00+00:00",
        )
