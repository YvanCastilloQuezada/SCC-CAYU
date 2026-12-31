from dataclasses import replace

import pytest

from opc_agents.impact_analysis import (
    ImpactAsset, ImpactChange, ImpactAssessmentInput, ImpactAssessmentError,
    build_impact_assessment, verify_impact_assessment,
)


BASELINE_DIGEST = "a" * 64


def sample():
    return ImpactAssessmentInput(
        project_id="project-1",
        request_id="request-1",
        baseline_version="baseline-r7",
        baseline_digest_sha256=BASELINE_DIGEST,
        assets=(
            ImpactAsset("database", "data", "v3", "CRITICAL", (), "team-data", ("ev-db",)),
            ImpactAsset("api", "service", "v2", "HIGH", ("database",), "team-api", ("ev-api",)),
            ImpactAsset("web", "application", "v4", "MEDIUM", ("api",), "team-web", ()),
            ImpactAsset("docs", "documentation", "v1", "LOW", (), "team-docs", ()),
        ),
        changes=(ImpactChange("change-1", "Upgrade database schema", ("database",),
                              "MIGRATION", ("test-ref-1",), False),),
    )


def test_impact_assessment_includes_transitive_dependents_and_stable_digest():
    result = build_impact_assessment(sample())
    assert result.direct_asset_ids == ("database",)
    assert result.impacted_asset_ids == ("api", "database", "web")
    assert result.risk_level == "CRITICAL"
    assert "TRANSITIVE_DEPENDENCY_IMPACT" in result.risk_flags
    assert result.evidence_refs == ("ev-api", "ev-db", "test-ref-1")
    assert result.evidence_status == "REFERENCED_NOT_VERIFIED"
    assert result.human_review_required is True
    assert result.execution_authorized is False
    assert result.funding_authorized is False
    assert result.external_actions_authorized is False
    assert verify_impact_assessment(result)
    assert result.digest_sha256 == build_impact_assessment(sample()).digest_sha256


def test_external_effect_is_flagged_and_raises_minimum_risk_to_high():
    data = replace(sample(), assets=(ImpactAsset("asset", "service", "v1", "LOW"),),
                   changes=(ImpactChange("change", "External integration", ("asset",,),
                                         "INTEGRATION", (), True),))
    result = build_impact_assessment(data)
    assert result.risk_level == "HIGH"
    assert "EXTERNAL_EFFECT_PROPOSED" in result.risk_flags
    assert result.external_actions_authorized is False


def test_unknown_change_target_fails_closed():
    data = replace(sample(), changes=(ImpactChange("change", "Unknown target", ("missing",),
                                                   "MODIFY"),))
    with pytest.raises(ImpactAssessmentError, match="absent from the baseline"):
        build_impact_assessment(data)


def test_unknown_dependency_fails_closed():
    data = replace(sample(), assets=(ImpactAsset("api", "service", "v1", "HIGH",
                                                 ("missing",)),))
    with pytest.raises(ImpactAssessmentError, match="unknown dependencies"):
        build_impact_assessment(data)


def test_dependency_cycle_fails_closed():
    data = replace(sample(), assets=(
        ImpactAsset("a", "service", "v1", "LOW", ("b",)),
        ImpactAsset("b", "service", "v1", "LOW", ("a",)),
    ), changes=(ImpactChange("change", "Change A", ("a",), "MODIFY"),))
    with pytest.raises(ImpactAssessmentError, match="contains a cycle"):
        build_impact_assessment(data)


def test_snapshot_binding_requires_exact_digest_pair():
    data = replace(sample(), snapshot_id="snapshot-1")
    with pytest.raises(ImpactAssessmentError, match="Snapshot digest"):
        build_impact_assessment(data)


def test_tampered_assessment_digest_is_rejected():
    result = build_impact_assessment(sample())
    assert not verify_impact_assessment(replace(result, risk_level="LOW"))


def test_duplicate_asset_ids_are_rejected():
    data = replace(sample(), assets=sample().assets + (sample().assets[0],))
    with pytest.raises(ImpactAssessmentError, match="unique"):
        build_impact_assessment(data)
