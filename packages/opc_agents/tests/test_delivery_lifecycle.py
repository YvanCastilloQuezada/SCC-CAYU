import pytest
from dataclasses import replace

from lifecycle_fixtures import approved_stage2
from opc_agents.product_blueprint import (
    ArchitectureComponent, BlueprintInput, GateStatus, ProductRequirement,
    ProductUser, ViabilityAssessment, ReviewDecision as BlueprintDecision,
    build_product_blueprint, record_blueprint_review,
)
from opc_agents.feasibility import (
    DimensionAssessment as FeasibilityDimension, FeasibilityAlternative,
    FeasibilityFinding, FeasibilityGate, FeasibilityInput, SensitivityCase,
    FinancialIndicator, build_feasibility_dossier,
    FeasibilityReviewDecision, record_feasibility_review,
)
from opc_agents.delivery_lifecycle import (
    STAGE_DEFINITIONS, DeliveryMilestone, StageDeliveryInput,
    StageDeliveryValidationError, DeliveryReviewDecision,
    build_stage_delivery_dossier, record_stage_delivery_review,
    verify_stage_delivery_dossier, verify_stage_delivery_review,
)

def approved_stage4():
    stage2, review2 = approved_stage2()
    blueprint = build_product_blueprint(BlueprintInput(
        project_id="PRJ-001", request_id="REQ-001", product_name="Product",
        problem_statement="Defined problem", value_proposition="Defined value",
        target_users=(ProductUser("SME", "Problem", "Outcome"),),
        in_scope=("Core",), out_of_scope=("Excluded",),
        requirements=(ProductRequirement("REQ-1", "Core", "MUST", "Reason", ("Works",)),),
        architecture=(ArchitectureComponent("app", "Application", (), ()),),
        key_user_journeys=("Complete core workflow",), constraints=(),
        assumptions=(), risks=(), open_questions=(),
        preinvestment_dossier=stage2, preinvestment_review=review2,
        viability=ViabilityAssessment(
            GateStatus.VALIDATED, GateStatus.VALIDATED, GateStatus.VALIDATED,
            GateStatus.VALIDATED, "GO", stage2.digest_sha256),
    ))
    review3 = record_blueprint_review(
        blueprint, review_id="REV-3", decision=BlueprintDecision.ACCEPTED,
        reviewer_ref="scc:reviewer-3", reviewed_digest_sha256=blueprint.digest_sha256)
    assessment = FeasibilityDimension(
        FeasibilityGate.VALIDATED, "Documented assessment",
        (FeasibilityFinding("F-1", "No blocking issue", "LOW"),))
    feasibility = build_feasibility_dossier(FeasibilityInput(
        project_id="PRJ-001", request_id="REQ-001", blueprint=blueprint,
        stage3_review=review3, selected_alternative_id="ALT-1",
        alternatives=(FeasibilityAlternative("ALT-1", "Build", 10000, "PEN", 60, ("Control",), ("Cost",)),),
        assessments={key: assessment for key in
            ("commercial", "technical", "legal", "financial", "operational")},
        sensitivities=(SensitivityCase("demand", 100, 50, 150, "users", "Demand range"),),
        financial_indicators=(FinancialIndicator("NPV", 1000, "PEN", "Positive baseline"),),
        implementation_constraints=(), unresolved_questions=(), evidence_refs=("study:1",)))
    review4 = record_feasibility_review(
        feasibility, review_id="REV-4", decision=FeasibilityReviewDecision.ACCEPTED,
        reviewer_ref="scc:reviewer-4", reviewed_digest_sha256=feasibility.digest_sha256)
    return feasibility, review4

def stage_input(stage, previous, previous_review, **overrides):
    deliverables = {key: f"Defined {key.replace('_', ' ')} with owner, scope and measurable output"
                    for key in STAGE_DEFINITIONS[stage]["required_deliverables"]}
    values = dict(
        stage=stage, project_id="PRJ-001", request_id="REQ-001",
        previous_dossier=previous, previous_review=previous_review,
        deliverables=deliverables,
        deliverable_evidence_refs={
            key: (f"evidence:{key}:stage-{stage}",)
            for key in STAGE_DEFINITIONS[stage]["required_deliverables"]
        },
        milestones=(DeliveryMilestone(
            f"M-{stage}-1", f"Milestone stage {stage}", "scc:owner",
            "2027-03-31", ("Deliverable reviewed",), (f"evidence:stage-{stage}",)),),
        risks=("Schedule risk monitored",), dependencies=("Approved predecessor",),
        acceptance_criteria=("All mandatory outputs reviewed against evidence",),
        evidence_refs=tuple(
            [f"evidence:{key}:stage-{stage}"
             for key in STAGE_DEFINITIONS[stage]["required_deliverables"]]
            + [f"evidence:stage-{stage}"]
        ), unresolved_questions=(),
    )
    values.update(overrides)
    return StageDeliveryInput(**values)

def test_stage5_to_stage10_are_sequential_and_digest_bound():
    previous, previous_review = approved_stage4()
    for stage in range(5, 11):
        dossier = build_stage_delivery_dossier(stage_input(stage, previous, previous_review))
        assert dossier.stage == stage
        assert dossier.previous_stage == stage - 1
        assert dossier.status == "READY_FOR_SCC_REVIEW"
        assert dossier.funding_authorized is False
        assert dossier.external_actions_authorized is False
        assert verify_stage_delivery_dossier(dossier)
        review = record_stage_delivery_review(
            dossier, review_id=f"REV-{stage}", decision=DeliveryReviewDecision.ACCEPTED,
            reviewer_ref=f"scc:reviewer-{stage}", reviewed_digest_sha256=dossier.digest_sha256)
        assert verify_stage_delivery_review(review, dossier)
        previous, previous_review = dossier, review

def test_each_stage_requires_its_exact_deliverable_set():
    previous, review = approved_stage4()
    data = stage_input(5, previous, review)
    incomplete = dict(data.deliverables)
    incomplete.pop("revenue_model")
    with pytest.raises(StageDeliveryValidationError, match="missing"):
        build_stage_delivery_dossier(replace(data, deliverables=incomplete))

def test_stage5_rejects_unapproved_stage4():
    previous, review = approved_stage4()
    conditional = replace(review, decision="ACCEPTED_WITH_CONDITIONS")
    with pytest.raises(StageDeliveryValidationError, match="explicitly ACCEPTED"):
        build_stage_delivery_dossier(stage_input(5, previous, conditional))

def test_stage6_cannot_skip_stage5():
    previous, review = approved_stage4()
    with pytest.raises(StageDeliveryValidationError, match="Stage 5"):
        build_stage_delivery_dossier(stage_input(6, previous, review))

def test_unresolved_questions_make_dossier_conditional_and_unacceptable():
    previous, review = approved_stage4()
    dossier = build_stage_delivery_dossier(
        stage_input(5, previous, review, unresolved_questions=("Pricing remains unvalidated",)))
    assert dossier.status == "CONDITIONAL"
    with pytest.raises(StageDeliveryValidationError, match="only READY_FOR_SCC_REVIEW"):
        record_stage_delivery_review(
            dossier, review_id="REV-COND", decision=DeliveryReviewDecision.ACCEPTED,
            reviewer_ref="scc:reviewer", reviewed_digest_sha256=dossier.digest_sha256)

def test_milestone_requires_valid_date_and_acceptance_criteria():
    previous, review = approved_stage4()
    bad = DeliveryMilestone("M-5-X", "Milestone", "owner", "2027-02-30", ("Done",))
    with pytest.raises(StageDeliveryValidationError, match="valid ISO date"):
        build_stage_delivery_dossier(stage_input(5, previous, review, milestones=(bad,)))

def test_review_is_bound_to_exact_dossier_and_rejection_requires_reason():
    previous, review = approved_stage4()
    dossier = build_stage_delivery_dossier(stage_input(5, previous, review))
    with pytest.raises(StageDeliveryValidationError, match="not bound"):
        record_stage_delivery_review(
            dossier, review_id="REV-STALE", decision=DeliveryReviewDecision.ACCEPTED,
            reviewer_ref="scc:reviewer", reviewed_digest_sha256="stale")
    with pytest.raises(StageDeliveryValidationError, match="requires a reason"):
        record_stage_delivery_review(
            dossier, review_id="REV-REJECT", decision=DeliveryReviewDecision.REJECTED,
            reviewer_ref="scc:reviewer", reviewed_digest_sha256=dossier.digest_sha256)

def test_tampering_is_detected():
    previous, review = approved_stage4()
    dossier = build_stage_delivery_dossier(stage_input(5, previous, review))
    assert not verify_stage_delivery_dossier(replace(dossier, title="Tampered"))

def test_milestone_requires_evidence_reference():
    previous, review = approved_stage4()
    milestone = DeliveryMilestone(
        "M-5-NO-EVIDENCE", "Unsubstantiated milestone", "scc:owner",
        "2027-03-31", ("Acceptance criterion",), ())
    with pytest.raises(StageDeliveryValidationError, match="requires at least one evidence reference"):
        build_stage_delivery_dossier(
            stage_input(5, previous, review, milestones=(milestone,)))


def test_conditional_acceptance_does_not_unlock_next_stage():
    previous, previous_review = approved_stage4()
    stage5 = build_stage_delivery_dossier(stage_input(5, previous, previous_review))
    conditional_review = record_stage_delivery_review(
        stage5, review_id="REV-5-CONDITIONAL",
        decision=DeliveryReviewDecision.ACCEPTED_WITH_CONDITIONS,
        reviewer_ref="scc:reviewer-5",
        reviewed_digest_sha256=stage5.digest_sha256,
        conditions=("Validate unit economics before development",))
    assert verify_stage_delivery_review(conditional_review, stage5)
    with pytest.raises(StageDeliveryValidationError, match="explicitly ACCEPTED"):
        build_stage_delivery_dossier(stage_input(6, stage5, conditional_review))


def test_stage6_rejects_previous_stage_from_another_project():
    previous, previous_review = approved_stage4()
    stage5 = build_stage_delivery_dossier(stage_input(5, previous, previous_review))
    review5 = record_stage_delivery_review(
        stage5, review_id="REV-5", decision=DeliveryReviewDecision.ACCEPTED,
        reviewer_ref="scc:reviewer-5", reviewed_digest_sha256=stage5.digest_sha256)
    with pytest.raises(StageDeliveryValidationError, match="different project or request"):
        build_stage_delivery_dossier(
            stage_input(6, stage5, review5, project_id="PRJ-OTHER"))


def test_every_required_deliverable_requires_its_own_evidence_reference():
    previous, review = approved_stage4()
    data = stage_input(5, previous, review)
    evidence = dict(data.deliverable_evidence_refs)
    evidence["financial_projection"] = ()
    with pytest.raises(StageDeliveryValidationError, match="every deliverable requires"):
        build_stage_delivery_dossier(replace(data, deliverable_evidence_refs=evidence))


def test_deliverable_evidence_map_must_match_exact_required_outputs():
    previous, review = approved_stage4()
    data = stage_input(5, previous, review)
    evidence = dict(data.deliverable_evidence_refs)
    evidence.pop("financial_projection")
    with pytest.raises(StageDeliveryValidationError, match="exactly one entry per required deliverable"):
        build_stage_delivery_dossier(replace(data, deliverable_evidence_refs=evidence))

def test_missing_stage_level_evidence_keeps_dossier_conditional():
    previous, review = approved_stage4()
    dossier = build_stage_delivery_dossier(
        stage_input(5, previous, review, evidence_refs=()))
    assert dossier.status == "CONDITIONAL"
    assert verify_stage_delivery_dossier(dossier)
    with pytest.raises(StageDeliveryValidationError, match="only READY_FOR_SCC_REVIEW"):
        record_stage_delivery_review(
            dossier, review_id="REV-NO-STAGE-EVIDENCE",
            decision=DeliveryReviewDecision.ACCEPTED,
            reviewer_ref="scc:reviewer",
            reviewed_digest_sha256=dossier.digest_sha256)


def test_deliverable_evidence_must_resolve_in_stage_evidence_register():
    previous, review = approved_stage4()
    data = stage_input(5, previous, review)
    with pytest.raises(StageDeliveryValidationError, match="absent from the stage evidence register"):
        build_stage_delivery_dossier(replace(data, evidence_refs=("evidence:stage-5",)))


def test_placeholder_deliverable_is_rejected():
    previous, review = approved_stage4()
    data = stage_input(5, previous, review)
    deliverables = dict(data.deliverables)
    deliverables["financial_projection"] = "TBD"
    with pytest.raises(StageDeliveryValidationError, match="substantive content"):
        build_stage_delivery_dossier(replace(data, deliverables=deliverables))
