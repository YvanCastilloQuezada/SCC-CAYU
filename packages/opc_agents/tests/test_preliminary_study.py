from dataclasses import replace

import pytest

from opc_agents.preliminary_study import (
    FindingStatus, PreliminaryEvidence, PreliminaryFinding, PreliminaryStudyInput,
    PreliminaryStudyValidationError, Stage1Decision, StudyStatus,
    build_preliminary_study, record_preliminary_study_review,
    verify_preliminary_study, verify_preliminary_study_review,
)


def valid_input():
    evidence = (
        PreliminaryEvidence("EV-1", "Encuesta exploratoria a usuarios", "file://research/interviews.csv",
                           "2026-12-10", "PRIMARY", "VERIFIED", (), "scc-evidence:EV-1", "scc-reviewer:research", "source inspection and interview record"),
        PreliminaryEvidence("EV-2", "Alternativas existentes identificadas", "https://example.org/alternatives",
                           "2026-12-11", "SECONDARY", "VERIFIED", (), "scc-evidence:EV-2", "scc-reviewer:research", "source and publication date review"),
    )
    findings = (
        PreliminaryFinding("F-1", "¿Existe un problema reconocible?", FindingStatus.SUPPORTED,
                           "Las entrevistas documentan fricciones repetidas.", ("EV-1",)),
        PreliminaryFinding("F-2", "¿Qué alternativas usan hoy?", FindingStatus.SUPPORTED,
                           "Se identificaron soluciones sustitutas.", ("EV-2",)),
    )
    return PreliminaryStudyInput(
        project_id="P-1", request_id="R-1", originating_idea="Plataforma de gestión BIM",
        problem_statement="Los equipos pierden trazabilidad entre diseño y coordinación.",
        context_summary="Estudio exploratorio inicial, no representativo.",
        target_users=("Estudios pequeños de arquitectura",),
        current_alternatives=("Hojas de cálculo", "Plataformas BIM existentes"),
        hypotheses=("El problema es frecuente", "Existe disposición a probar una solución"),
        findings=findings, evidence=evidence,
        constraints=("Presupuesto aún no definido",), preliminary_risks=("Mercado no cuantificado",),
        critical_unknowns=(), recommended_next_steps=("Entrevistar más usuarios", "Cuantificar el mercado"),
    )


def test_stage1_builds_digest_bound_preliminary_dossier():
    dossier = build_preliminary_study(valid_input())
    assert dossier.stage == 1
    assert dossier.status == StudyStatus.READY_FOR_SCC_REVIEW.value
    assert dossier.gate_recommendation == "RECOMMEND_STAGE_2"
    assert dossier.funding_authorized is False
    assert verify_preliminary_study(dossier)


def test_unverified_evidence_prevents_ready_gate():
    data = valid_input()
    evidence = tuple(replace(x, verification_status="DECLARED_UNVERIFIED") if x.evidence_id == "EV-1" else x
                     for x in data.evidence)
    dossier = build_preliminary_study(replace(data, evidence=evidence))
    assert dossier.status == StudyStatus.CONDITIONAL.value
    assert dossier.gate_recommendation != "RECOMMEND_STAGE_2"


def test_unknown_critical_issue_prevents_ready_gate():
    dossier = build_preliminary_study(replace(valid_input(), critical_unknowns=("Demanda pagadora no comprobada",)))
    assert dossier.status == StudyStatus.CONDITIONAL.value


def test_unsupported_finding_blocks_stage1():
    data = valid_input()
    findings = (replace(data.findings[0], status=FindingStatus.UNSUPPORTED), data.findings[1])
    dossier = build_preliminary_study(replace(data, findings=findings))
    assert dossier.status == StudyStatus.BLOCKED.value


def test_supported_finding_requires_evidence():
    data = valid_input()
    findings = (replace(data.findings[0], evidence_ids=()), data.findings[1])
    with pytest.raises(PreliminaryStudyValidationError, match="requires evidence"):
        build_preliminary_study(replace(data, findings=findings))


def test_unknown_evidence_reference_is_rejected():
    data = valid_input()
    findings = (replace(data.findings[0], evidence_ids=("MISSING",)), data.findings[1])
    with pytest.raises(PreliminaryStudyValidationError, match="unknown evidence"):
        build_preliminary_study(replace(data, findings=findings))


def test_duplicate_ids_are_rejected():
    data = valid_input()
    evidence = data.evidence + (replace(data.evidence[0], claim="Duplicated ID"),)
    with pytest.raises(PreliminaryStudyValidationError, match="duplicate evidence_id"):
        build_preliminary_study(replace(data, evidence=evidence))


def test_assumption_cannot_be_verified():
    data = valid_input()
    evidence = (replace(data.evidence[0], evidence_type="ASSUMPTION"), data.evidence[1])
    with pytest.raises(PreliminaryStudyValidationError, match="assumption cannot be VERIFIED"):
        build_preliminary_study(replace(data, evidence=evidence))


def test_source_date_must_be_iso_date():
    data = valid_input()
    evidence = (replace(data.evidence[0], source_date="yesterday"), data.evidence[1])
    with pytest.raises(PreliminaryStudyValidationError, match="ISO"):
        build_preliminary_study(replace(data, evidence=evidence))


def test_review_requires_exact_dossier_digest():
    dossier = build_preliminary_study(valid_input())
    with pytest.raises(PreliminaryStudyValidationError, match="not bound"):
        record_preliminary_study_review(
            dossier, review_id="REV-1", decision=Stage1Decision.APPROVED,
            reviewer_ref="scc-user:owner", reviewed_digest_sha256="0" * 64,
        )


def test_approved_review_is_bound_and_does_not_authorize_funding():
    dossier = build_preliminary_study(valid_input())
    review = record_preliminary_study_review(
        dossier, review_id="REV-1", decision=Stage1Decision.APPROVED,
        reviewer_ref="scc-user:owner", reviewed_digest_sha256=dossier.digest_sha256,
    )
    assert verify_preliminary_study_review(review, dossier)
    assert review.funding_authorized is False


def test_conditional_approval_requires_conditions():
    dossier = build_preliminary_study(valid_input())
    with pytest.raises(PreliminaryStudyValidationError, match="requires conditions"):
        record_preliminary_study_review(
            dossier, review_id="REV-2", decision=Stage1Decision.APPROVED_WITH_CONDITIONS,
            reviewer_ref="scc-user:owner", reviewed_digest_sha256=dossier.digest_sha256,
        )


def test_review_rejects_tampered_dossier():
    dossier = build_preliminary_study(valid_input())
    altered = replace(dossier, problem_statement="Altered")
    with pytest.raises(PreliminaryStudyValidationError, match="digest is invalid"):
        record_preliminary_study_review(
            altered, review_id="REV-3", decision=Stage1Decision.APPROVED,
            reviewer_ref="scc-user:owner", reviewed_digest_sha256=altered.digest_sha256,
        )



def test_verified_evidence_requires_scc_verification_attestation():
    data = valid_input()
    evidence = (replace(data.evidence[0], verification_record_ref="", verified_by="", verification_method=""),
                data.evidence[1])
    with pytest.raises(PreliminaryStudyValidationError, match="requires verification_record_ref"):
        build_preliminary_study(replace(data, evidence=evidence))


def test_partially_supported_finding_requires_evidence_reference():
    data = valid_input()
    findings = (replace(data.findings[0], status=FindingStatus.PARTIALLY_SUPPORTED, evidence_ids=()),
                data.findings[1])
    with pytest.raises(PreliminaryStudyValidationError, match="partially supported finding requires evidence"):
        build_preliminary_study(replace(data, findings=findings))


def test_dossier_gate_invariants_are_checked_even_with_recomputed_digest():
    from opc_agents.preliminary_study import _digest
    dossier = build_preliminary_study(valid_input())
    altered = replace(dossier, funding_authorized=True, digest_sha256="")
    body = altered.__dict__.copy()
    body.pop("digest_sha256")
    altered = replace(altered, digest_sha256=_digest(body))
    assert verify_preliminary_study(altered) is False
