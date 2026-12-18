import pytest
from dataclasses import replace

from opc_agents.route_b import (
    STAGES, RouteBInput, RouteBEvidence, RouteBMilestone, RouteBStatus,
    RouteBDecision, RouteBValidationError, InterventionStrategy,
    build_route_b_dossier, record_route_b_review,
    verify_route_b_dossier, verify_route_b_review,
)

def stage_input(stage, previous=None, previous_review=None, **overrides):
    deliverables = {
        key: f"Verified output for {key} with scope, owner and acceptance evidence"
        for key in STAGES[stage]["required"]
    }
    values = dict(
        stage=stage, project_id="PRJ-EXISTING", request_id="REQ-B-001",
        product_id="PROD-LEGACY-01",
        previous_dossier=previous, previous_review=previous_review,
        deliverables=deliverables,
        deliverable_evidence_refs={
            key: (f"evidence:{stage}:{key}",)
            for key in STAGES[stage]["required"]
        },
        milestones=(RouteBMilestone(
            f"RB{stage}-M1", f"Milestone {stage}", "scc:owner",
            "2027-04-30", ("Acceptance criteria verified",),
            (f"evidence:milestone:{stage}",)),),
        risks=("Risk register reviewed",), dependencies=("Predecessor accepted",),
        unresolved_questions=(),
        evidence=(RouteBEvidence(
            f"EV-{stage}-1", "Observed product state", f"repo://product/{stage}",
            "CODE_INSPECTION", "VERIFIED", "2026-12-18", ()),),
        strategy=InterventionStrategy.RECOVER.value if stage >= 3 else "",
    )
    values.update(overrides)
    return RouteBInput(**values)

def test_route_b_seven_stages_are_sequential_and_digest_bound():
    previous = previous_review = None
    for stage in range(1, 8):
        dossier = build_route_b_dossier(stage_input(stage, previous, previous_review))
        assert dossier.route == "B_EXISTING_PRODUCT"
        assert dossier.stage == stage
        assert dossier.status == RouteBStatus.READY_FOR_SCC_REVIEW.value
        assert verify_route_b_dossier(dossier)
        review = record_route_b_review(
            dossier, review_id=f"REV-B{stage}", decision=RouteBDecision.ACCEPTED,
            reviewer_ref=f"scc:reviewer-{stage}", reviewed_digest_sha256=dossier.digest_sha256)
        assert verify_route_b_review(review, dossier)
        previous, previous_review = dossier, review

def test_route_b_cannot_skip_a_stage():
    dossier = build_route_b_dossier(stage_input(1))
    review = record_route_b_review(
        dossier, review_id="REV-B1", decision=RouteBDecision.ACCEPTED,
        reviewer_ref="scc:reviewer", reviewed_digest_sha256=dossier.digest_sha256)
    with pytest.raises(RouteBValidationError, match="Stage 2"):
        build_route_b_dossier(stage_input(3, dossier, review))

def test_route_b_conditional_approval_does_not_unlock_next_stage():
    dossier = build_route_b_dossier(stage_input(1))
    review = record_route_b_review(
        dossier, review_id="REV-B1-C", decision=RouteBDecision.ACCEPTED_WITH_CONDITIONS,
        reviewer_ref="scc:reviewer", reviewed_digest_sha256=dossier.digest_sha256,
        conditions=("Confirm data retention obligations",))
    with pytest.raises(RouteBValidationError, match="explicitly ACCEPTED"):
        build_route_b_dossier(stage_input(2, dossier, review))

def test_route_b_every_deliverable_requires_its_evidence():
    data = stage_input(1)
    evidence = dict(data.deliverable_evidence_refs)
    evidence["architecture_as_is"] = ()
    with pytest.raises(RouteBValidationError, match="every Route B deliverable"):
        build_route_b_dossier(replace(data, deliverable_evidence_refs=evidence))

def test_route_b_unknown_strategy_is_rejected():
    data = stage_input(3, strategy="DO_EVERYTHING")
    with pytest.raises(RouteBValidationError, match="strategy must be one"):
        build_route_b_dossier(data)

def test_route_b_strategy_cannot_silently_change_after_stage3():
    d1 = build_route_b_dossier(stage_input(1))
    r1 = record_route_b_review(d1, review_id="R1", decision=RouteBDecision.ACCEPTED,
        reviewer_ref="scc:r", reviewed_digest_sha256=d1.digest_sha256)
    d2 = build_route_b_dossier(stage_input(2, d1, r1))
    r2 = record_route_b_review(d2, review_id="R2", decision=RouteBDecision.ACCEPTED,
        reviewer_ref="scc:r", reviewed_digest_sha256=d2.digest_sha256)
    d3 = build_route_b_dossier(stage_input(3, d2, r2, strategy=InterventionStrategy.RECOVER.value))
    r3 = record_route_b_review(d3, review_id="R3", decision=RouteBDecision.ACCEPTED,
        reviewer_ref="scc:r", reviewed_digest_sha256=d3.digest_sha256)
    with pytest.raises(RouteBValidationError, match="cannot change"):
        build_route_b_dossier(stage_input(4, d3, r3, strategy=InterventionStrategy.REPLACE.value))

def test_unverified_diagnostic_evidence_keeps_route_b_conditional():
    data = stage_input(1, evidence=(RouteBEvidence(
        "EV-1", "Claim", "repo://unknown", "CODE_INSPECTION",
        "DECLARED_UNVERIFIED", "2026-12-18"),))
    dossier = build_route_b_dossier(data)
    assert dossier.status == RouteBStatus.CONDITIONAL.value
    with pytest.raises(RouteBValidationError, match="only READY_FOR_SCC_REVIEW"):
        record_route_b_review(dossier, review_id="R", decision=RouteBDecision.ACCEPTED,
            reviewer_ref="scc:r", reviewed_digest_sha256=dossier.digest_sha256)

def test_route_b_dossier_tampering_is_detected():
    dossier = build_route_b_dossier(stage_input(1))
    assert not verify_route_b_dossier(replace(dossier, product_id="OTHER"))

def test_route_b_does_not_authorize_funds_or_external_actions():
    dossier = build_route_b_dossier(stage_input(1))
    assert dossier.funding_authorized is False
    assert dossier.external_actions_authorized is False


def test_close_strategy_is_terminal_after_stage3():
    d1 = build_route_b_dossier(stage_input(1))
    r1 = record_route_b_review(d1, review_id="C1", decision=RouteBDecision.ACCEPTED,
        reviewer_ref="scc:r", reviewed_digest_sha256=d1.digest_sha256)
    d2 = build_route_b_dossier(stage_input(2, d1, r1))
    r2 = record_route_b_review(d2, review_id="C2", decision=RouteBDecision.ACCEPTED,
        reviewer_ref="scc:r", reviewed_digest_sha256=d2.digest_sha256)
    d3 = build_route_b_dossier(stage_input(3, d2, r2, strategy=InterventionStrategy.CLOSE.value))
    r3 = record_route_b_review(d3, review_id="C3", decision=RouteBDecision.ACCEPTED,
        reviewer_ref="scc:r", reviewed_digest_sha256=d3.digest_sha256)
    with pytest.raises(RouteBValidationError, match="CLOSE is terminal"):
        build_route_b_dossier(stage_input(4, d3, r3))


def test_deliverable_evidence_references_must_exist_in_typed_register():
    data = stage_input(1)
    refs = dict(data.deliverable_evidence_refs)
    refs["architecture_as_is"] = ("EV-DOES-NOT-EXIST",)
    with pytest.raises(RouteBValidationError, match="unknown evidence IDs"):
        build_route_b_dossier(replace(data, deliverable_evidence_refs=refs))


def test_close_strategy_requires_unconditional_scc_acceptance():
    d1 = build_route_b_dossier(stage_input(1))
    r1 = record_route_b_review(d1, review_id="CC1", decision=RouteBDecision.ACCEPTED,
        reviewer_ref="scc:r", reviewed_digest_sha256=d1.digest_sha256)
    d2 = build_route_b_dossier(stage_input(2, d1, r1))
    r2 = record_route_b_review(d2, review_id="CC2", decision=RouteBDecision.ACCEPTED,
        reviewer_ref="scc:r", reviewed_digest_sha256=d2.digest_sha256)
    d3 = build_route_b_dossier(stage_input(3, d2, r2, strategy=InterventionStrategy.CLOSE.value))
    with pytest.raises(RouteBValidationError, match="unconditional SCC acceptance"):
        record_route_b_review(
            d3, review_id="CC3", decision=RouteBDecision.ACCEPTED_WITH_CONDITIONS,
            reviewer_ref="scc:r", reviewed_digest_sha256=d3.digest_sha256,
            conditions=("Archive records",))


def test_stage_b5_cannot_execute_without_approved_intervention_strategy():
    d1 = build_route_b_dossier(stage_input(1))
    r1 = record_route_b_review(d1, review_id="S1", decision=RouteBDecision.ACCEPTED,
        reviewer_ref="scc:r", reviewed_digest_sha256=d1.digest_sha256)
    d2 = build_route_b_dossier(stage_input(2, d1, r1))
    r2 = record_route_b_review(d2, review_id="S2", decision=RouteBDecision.ACCEPTED,
        reviewer_ref="scc:r", reviewed_digest_sha256=d2.digest_sha256)
    with pytest.raises(RouteBValidationError, match="Stage 3"):
        build_route_b_dossier(stage_input(5, d2, r2))


def test_stage_b6_requires_typed_test_and_user_acceptance_evidence():
    previous, review = None, None
    for stage in range(1, 6):
        d = build_route_b_dossier(stage_input(
            stage, previous, review,
            strategy=InterventionStrategy.RECOVER.value if stage == 3 else ""))
        review = record_route_b_review(
            d, review_id=f"V{stage}", decision=RouteBDecision.ACCEPTED,
            reviewer_ref="scc:r", reviewed_digest_sha256=d.digest_sha256)
        previous = d
    data = stage_input(6, previous, review)
    with pytest.raises(RouteBValidationError, match="requires evidence of type"):
        build_route_b_dossier(data)
    typed = (
        RouteBEvidence("TEST-REG", "Regression executed", "test://regression",
            "TEST_RESULT", "VERIFIED", "2026-12-18"),
        RouteBEvidence("TEST-SEC", "Security checks executed", "test://security",
            "TEST_RESULT", "VERIFIED", "2026-12-18"),
        RouteBEvidence("TEST-DATA", "Data integrity checked", "test://data",
            "TEST_RESULT", "VERIFIED", "2026-12-18"),
        RouteBEvidence("TEST-PERF", "Performance tested", "test://performance",
            "TEST_RESULT", "VERIFIED", "2026-12-18"),
        RouteBEvidence("UAT-1", "User acceptance recorded", "uat://session",
            "USER_INTERVIEW", "VERIFIED", "2026-12-18"),
    )
    evidence_map = dict(data.deliverable_evidence_refs)
    evidence_map.update({
        "regression_results": ("TEST-REG",),
        "security_validation": ("TEST-SEC",),
        "data_integrity_validation": ("TEST-DATA",),
        "performance_validation": ("TEST-PERF",),
        "user_acceptance_results": ("UAT-1",),
    })
    accepted = build_route_b_dossier(replace(
        data, evidence=typed, deliverable_evidence_refs=evidence_map))
    assert accepted.status == RouteBStatus.READY_FOR_SCC_REVIEW.value
