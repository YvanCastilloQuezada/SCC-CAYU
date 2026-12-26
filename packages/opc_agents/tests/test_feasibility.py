import pytest
from dataclasses import replace

from lifecycle_fixtures import approved_stage2
from opc_agents.product_blueprint import (
    ArchitectureComponent, BlueprintInput, GateStatus, ProductRequirement, ProductUser,
    ViabilityAssessment, ReviewDecision, build_product_blueprint, record_blueprint_review,
)
from opc_agents.feasibility import (
    DimensionAssessment, FeasibilityAlternative, FeasibilityFinding,
    FeasibilityGate, FeasibilityInput, FeasibilityStatus, SensitivityCase,
    FinancialIndicator, FeasibilityValidationError, build_feasibility_dossier,
    verify_feasibility_dossier, FeasibilityReviewDecision, record_feasibility_review,
    verify_feasibility_review,
)


def approved_blueprint():
    stage2_dossier, stage2_review = approved_stage2()
    blueprint = build_product_blueprint(BlueprintInput(
        project_id="PRJ-001", request_id="REQ-001", product_name="Product",
        problem_statement="Defined problem", value_proposition="Defined value",
        target_users=(ProductUser("SME", "Problem", "Outcome"),),
        in_scope=("Core workflow",), out_of_scope=("Native engine",),
        requirements=(ProductRequirement("REQ-1", "Core", "MUST", "Essential", ("Works",)),),
        architecture=(ArchitectureComponent("app", "Application", (), ()),),
        key_user_journeys=("User completes core workflow",), constraints=(),
        assumptions=(), risks=(), open_questions=(),
        preinvestment_dossier=stage2_dossier, preinvestment_review=stage2_review,
        viability=ViabilityAssessment(
            GateStatus.VALIDATED, GateStatus.VALIDATED, GateStatus.VALIDATED,
            GateStatus.VALIDATED, "GO", stage2_dossier.digest_sha256,
        ),
    ))
    review = record_blueprint_review(
        blueprint, review_id="REV-STAGE3", decision=ReviewDecision.ACCEPTED,
        reviewer_ref="scc-reviewer:stage3", reviewed_digest_sha256=blueprint.digest_sha256,
    )
    return blueprint, review


def sample_input(**overrides):
    blueprint, stage3_review = approved_blueprint()
    assessment = DimensionAssessment(
        FeasibilityGate.VALIDATED, "Document review and prototype test",
        (FeasibilityFinding("F-001", "Prototype supports core workflow", "LOW", ("test:001",)),),
        assumptions=("Pilot users are available",), risks=("Adoption uncertainty",),
        mitigations=("Run a controlled pilot",), evidence_refs=("report:001",),
    )
    values = dict(
        project_id="PRJ-001", request_id="REQ-001",
        blueprint=blueprint, stage3_review=stage3_review, selected_alternative_id="ALT-A",
        alternatives=(
            FeasibilityAlternative("ALT-A", "Build modular web platform", 50000, "USD", 120,
                ("Extensible",), ("Higher initial cost",)),
            FeasibilityAlternative("ALT-B", "Use managed platform", 30000, "USD", 75,
                ("Faster delivery",), ("Vendor lock-in",)),
        ),
        assessments={name: assessment for name in
            ("commercial", "technical", "legal", "financial", "operational")},
        sensitivities=(SensitivityCase("monthly_active_users", 1000, 500, 1500, "users",
            "Lower adoption delays break-even"),),
        financial_indicators=(FinancialIndicator("NPV", 12000, "USD", "Positive under baseline assumptions"),),
        implementation_constraints=("Must comply with applicable data protection rules",),
        unresolved_questions=(), evidence_refs=("market-study:001", "prototype-test:001"),
    )
    values.update(overrides)
    return FeasibilityInput(**values)


def test_all_validated_dimensions_produce_reviewable_feasibility():
    dossier = build_feasibility_dossier(sample_input())
    assert dossier.stage == 4
    assert dossier.status == FeasibilityStatus.FEASIBLE_FOR_SCC_REVIEW.value
    assert dossier.human_decision_required is True
    assert dossier.funding_authorized is False
    assert verify_feasibility_dossier(dossier)


def test_failed_dimension_blocks_feasibility():
    assessments = dict(sample_input().assessments)
    assessments["legal"] = replace(assessments["legal"], status=FeasibilityGate.FAILED)
    dossier = build_feasibility_dossier(sample_input(assessments=assessments))
    assert dossier.status == FeasibilityStatus.NOT_FEASIBLE.value


def test_critical_finding_blocks_feasibility_even_if_gate_claims_validated():
    assessments = dict(sample_input().assessments)
    assessments["technical"] = replace(
        assessments["technical"],
        findings=(FeasibilityFinding("F-CRIT", "Unresolved security flaw", "CRITICAL"),),
    )
    dossier = build_feasibility_dossier(sample_input(assessments=assessments))
    assert dossier.status == FeasibilityStatus.NOT_FEASIBLE.value


def test_conditional_or_unassessed_dimension_prevents_feasible_status():
    assessments = dict(sample_input().assessments)
    assessments["financial"] = replace(assessments["financial"], status=FeasibilityGate.CONDITIONAL)
    dossier = build_feasibility_dossier(sample_input(assessments=assessments))
    assert dossier.status == FeasibilityStatus.CONDITIONAL.value


def test_exact_five_assessment_dimensions_are_required():
    assessments = dict(sample_input().assessments)
    del assessments["operational"]
    with pytest.raises(FeasibilityValidationError, match="exactly"):
        build_feasibility_dossier(sample_input(assessments=assessments))


def test_selected_alternative_must_exist():
    with pytest.raises(FeasibilityValidationError, match="does not exist"):
        build_feasibility_dossier(sample_input(selected_alternative_id="ALT-X"))


def test_duplicate_alternative_ids_are_rejected():
    alternatives = sample_input().alternatives + (sample_input().alternatives[0],)
    with pytest.raises(FeasibilityValidationError, match="duplicate alternative"):
        build_feasibility_dossier(sample_input(alternatives=alternatives))


def test_negative_cost_is_rejected():
    bad = (FeasibilityAlternative("ALT-A", "Bad", -1, "USD", 10, (), ()),)
    with pytest.raises(FeasibilityValidationError, match="cannot be negative"):
        build_feasibility_dossier(sample_input(alternatives=bad, selected_alternative_id="ALT-A"))


def test_sensitivity_order_must_be_downside_baseline_upside():
    bad = (SensitivityCase("demand", 100, 120, 150, "users", "Invalid ordering"),)
    with pytest.raises(FeasibilityValidationError, match="downside <= baseline"):
        build_feasibility_dossier(sample_input(sensitivities=bad))


def test_non_finite_financial_values_are_rejected():
    bad = (FinancialIndicator("NPV", float("nan"), "USD", "Invalid"),)
    with pytest.raises(FeasibilityValidationError, match="finite number"):
        build_feasibility_dossier(sample_input(financial_indicators=bad))


def test_digest_detects_dossier_tampering():
    dossier = build_feasibility_dossier(sample_input())
    assert verify_feasibility_dossier(dossier)
    assert not verify_feasibility_dossier(replace(dossier, selected_alternative_id="ALT-B"))


def test_stage4_requires_scc_accepted_stage3_blueprint():
    blueprint, review = approved_blueprint()
    alternate_blueprint, _ = approved_blueprint()
    with pytest.raises(FeasibilityValidationError, match="valid SCC review"):
        build_feasibility_dossier(sample_input(
            blueprint=alternate_blueprint, stage3_review=review
        ))


def test_stage4_rejects_conditional_stage3_acceptance():
    blueprint = approved_blueprint()[0]
    conditional_review = record_blueprint_review(
        blueprint, review_id="REV-COND", decision=ReviewDecision.ACCEPTED_WITH_CONDITIONS,
        reviewer_ref="scc-reviewer:stage3", reviewed_digest_sha256=blueprint.digest_sha256,
        conditions=("Resolve security review",),
    )
    with pytest.raises(FeasibilityValidationError, match="explicitly accepted"):
        build_feasibility_dossier(sample_input(
            blueprint=blueprint, stage3_review=conditional_review
        ))


def test_malformed_collection_shape_is_rejected():
    with pytest.raises(FeasibilityValidationError, match="list or tuple"):
        build_feasibility_dossier(sample_input(alternatives="not-an-array"))


def test_assessment_record_type_is_checked():
    assessments = dict(sample_input().assessments)
    assessments["legal"] = {"status": "VALIDATED"}
    with pytest.raises(FeasibilityValidationError, match="DimensionAssessment"):
        build_feasibility_dossier(sample_input(assessments=assessments))



def test_scc_feasibility_review_is_bound_to_exact_dossier():
    dossier = build_feasibility_dossier(sample_input())
    review = record_feasibility_review(
        dossier, review_id="REV-F-001", decision=FeasibilityReviewDecision.ACCEPTED,
        reviewer_ref="scc-reviewer:stage4", reviewed_digest_sha256=dossier.digest_sha256,
    )
    assert review.funding_authorized is False
    assert verify_feasibility_review(review, dossier)


def test_scc_cannot_accept_conditional_feasibility():
    assessments = dict(sample_input().assessments)
    assessments["financial"] = replace(assessments["financial"], status=FeasibilityGate.CONDITIONAL)
    dossier = build_feasibility_dossier(sample_input(assessments=assessments))
    with pytest.raises(FeasibilityValidationError, match="only FEASIBLE"):
        record_feasibility_review(
            dossier, review_id="REV-F-002", decision=FeasibilityReviewDecision.ACCEPTED,
            reviewer_ref="scc-reviewer:stage4", reviewed_digest_sha256=dossier.digest_sha256,
        )


def test_conditional_feasibility_acceptance_requires_conditions():
    dossier = build_feasibility_dossier(sample_input())
    with pytest.raises(FeasibilityValidationError, match="requires conditions"):
        record_feasibility_review(
            dossier, review_id="REV-F-003",
            decision=FeasibilityReviewDecision.ACCEPTED_WITH_CONDITIONS,
            reviewer_ref="scc-reviewer:stage4", reviewed_digest_sha256=dossier.digest_sha256,
        )
