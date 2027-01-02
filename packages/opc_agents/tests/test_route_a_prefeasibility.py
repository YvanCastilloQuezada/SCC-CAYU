from dataclasses import replace

import pytest

from opc_agents.route_a_prefeasibility import (
    PrefeasibilityDimension,
    PrefeasibilityDimensionStatus,
    PrefeasibilityEvidence,
    PrefeasibilityEvidenceStatus,
    PrefeasibilityRecommendation,
    PrefeasibilityReviewDecision,
    RouteAPrefeasibilityError,
    RouteAPrefeasibilityInput,
    build_route_a_prefeasibility_dossier,
    record_route_a_prefeasibility_review,
    verify_route_a_prefeasibility_dossier,
    verify_route_a_prefeasibility_review,
)


def sample_input(**overrides):
    evidence = (
        PrefeasibilityEvidence(
            "EV-MARKET", "Interviews identify a recurring problem", "interviews:01",
            "2026-12-20", PrefeasibilityEvidenceStatus.VERIFIED,
        ),
        PrefeasibilityEvidence(
            "EV-TECH", "Existing technology can support a prototype", "tech-review:01",
            "2026-12-21", PrefeasibilityEvidenceStatus.VERIFIED,
        ),
        PrefeasibilityEvidence(
            "EV-REG", "No blocking regulation identified in initial screening", "legal-scan:01",
            "2026-12-22", PrefeasibilityEvidenceStatus.VERIFIED,
        ),
        PrefeasibilityEvidence(
            "EV-OPS", "Operating model has an identified owner", "ops-note:01",
            "2026-12-22", PrefeasibilityEvidenceStatus.VERIFIED,
        ),
        PrefeasibilityEvidence(
            "EV-ECON", "Order-of-magnitude cost estimate", "cost-model:01",
            "2026-12-23", PrefeasibilityEvidenceStatus.VERIFIED,
        ),
    )
    dimensions = {
        "problem_market": PrefeasibilityDimension(
            PrefeasibilityDimensionStatus.PLAUSIBLE, "Problem and target segment have initial support.", ("EV-MARKET",)
        ),
        "technical": PrefeasibilityDimension(
            PrefeasibilityDimensionStatus.PLAUSIBLE, "A credible technical path exists.", ("EV-TECH",)
        ),
        "regulatory": PrefeasibilityDimension(
            PrefeasibilityDimensionStatus.PLAUSIBLE, "No initial blocking issue was found.", ("EV-REG",)
        ),
        "operational": PrefeasibilityDimension(
            PrefeasibilityDimensionStatus.PLAUSIBLE, "An initial operating owner is identified.", ("EV-OPS",)
        ),
        "economic": PrefeasibilityDimension(
            PrefeasibilityDimensionStatus.PLAUSIBLE, "Initial cost order of magnitude is available.", ("EV-ECON",)
        ),
    }
    values = dict(
        project_id="PRJ-PF-1",
        request_id="REQ-PF-1",
        originating_idea="Create a project coordination product",
        problem_definition="Small teams lose time coordinating project information.",
        target_users_or_customers=("Small project teams",),
        proposed_solution="A shared project coordination workspace",
        dimensions=dimensions,
        evidence=evidence,
        alternatives=("Use an existing platform", "Maintain current process"),
        critical_unknowns=(),
        reformulation="",
        preliminary_study_digest_sha256="",
    )
    values.update(overrides)
    return RouteAPrefeasibilityInput(**values)


def test_valid_prefeasibility_contract_is_enterprise_stage4_not_historical_stage4():
    dossier = build_route_a_prefeasibility_dossier(sample_input())
    assert dossier.route_phase_id == "A3_PREFACTIBILIDAD"
    assert dossier.enterprise_stage == 4
    assert dossier.recommendation == PrefeasibilityRecommendation.PROCEED_TO_FEASIBILITY.value
    assert dossier.human_decision_required is True
    assert dossier.funding_authorized is False
    assert verify_route_a_prefeasibility_dossier(dossier)


def test_unverified_evidence_and_unknowns_force_conditional_recommendation():
    data = sample_input(
        evidence=sample_input().evidence + (
            PrefeasibilityEvidence(
                "EV-ASSUME", "Demand may grow", "assumption:01", "2026-12-24",
                PrefeasibilityEvidenceStatus.ASSUMPTION,
            ),
        ),
        critical_unknowns=("Willingness to pay is not established",),
    )
    dossier = build_route_a_prefeasibility_dossier(data)
    assert dossier.recommendation == PrefeasibilityRecommendation.PROCEED_WITH_CONDITIONS.value
    assert any("Critical unknowns" in condition for condition in dossier.decision_conditions)


def test_adverse_dimension_blocks_proceed_recommendation():
    data = sample_input(dimensions={
        **sample_input().dimensions,
        "regulatory": PrefeasibilityDimension(
            PrefeasibilityDimensionStatus.ADVERSE, "A material regulatory barrier was identified.", ("EV-REG",)
        ),
    })
    dossier = build_route_a_prefeasibility_dossier(data)
    assert dossier.recommendation == PrefeasibilityRecommendation.STOP.value


def test_plausible_dimension_requires_evidence_reference():
    dimensions = {
        **sample_input().dimensions,
        "technical": PrefeasibilityDimension(
            PrefeasibilityDimensionStatus.PLAUSIBLE, "No supporting evidence.", ()
        ),
    }
    with pytest.raises(RouteAPrefeasibilityError, match="requires evidence"):
        build_route_a_prefeasibility_dossier(sample_input(dimensions=dimensions))


def test_unknown_evidence_reference_is_rejected():
    dimensions = {
        **sample_input().dimensions,
        "technical": PrefeasibilityDimension(
            PrefeasibilityDimensionStatus.PLAUSIBLE, "Evidence mismatch.", ("EV-MISSING",)
        ),
    }
    with pytest.raises(RouteAPrefeasibilityError, match="unknown evidence"):
        build_route_a_prefeasibility_dossier(sample_input(dimensions=dimensions))


def test_review_is_digest_bound_and_does_not_authorize_funding():
    dossier = build_route_a_prefeasibility_dossier(sample_input())
    review = record_route_a_prefeasibility_review(
        dossier,
        review_id="REV-PF-1",
        decision=PrefeasibilityReviewDecision.APPROVED,
        reviewer_ref="scc-reviewer:prefeasibility",
        reviewed_digest_sha256=dossier.digest_sha256,
    )
    assert verify_route_a_prefeasibility_review(review, dossier)
    assert review.funding_authorized is False
    assert not verify_route_a_prefeasibility_review(
        replace(review, dossier_digest_sha256="0" * 64), dossier
    )


def test_approval_of_stop_recommendation_is_rejected():
    dossier = build_route_a_prefeasibility_dossier(sample_input(dimensions={
        **sample_input().dimensions,
        "regulatory": PrefeasibilityDimension(
            PrefeasibilityDimensionStatus.ADVERSE, "Blocking issue.", ("EV-REG",)
        ),
    }))
    with pytest.raises(RouteAPrefeasibilityError, match="only a proceed recommendation"):
        record_route_a_prefeasibility_review(
            dossier,
            review_id="REV-PF-STOP",
            decision=PrefeasibilityReviewDecision.APPROVED,
            reviewer_ref="scc-reviewer:prefeasibility",
            reviewed_digest_sha256=dossier.digest_sha256,
        )


def test_review_requires_explicit_conditions_for_conditional_approval():
    dossier = build_route_a_prefeasibility_dossier(sample_input(critical_unknowns=("Pricing untested",)))
    with pytest.raises(RouteAPrefeasibilityError, match="requires explicit conditions"):
        record_route_a_prefeasibility_review(
            dossier,
            review_id="REV-PF-COND",
            decision=PrefeasibilityReviewDecision.APPROVED_WITH_CONDITIONS,
            reviewer_ref="scc-reviewer:prefeasibility",
            reviewed_digest_sha256=dossier.digest_sha256,
        )


def test_dossier_digest_detects_mutation():
    dossier = build_route_a_prefeasibility_dossier(sample_input())
    assert not verify_route_a_prefeasibility_dossier(replace(dossier, proposed_solution="tampered"))
