from __future__ import annotations

import pytest

from opc_agents.specification_analysis import (
    CompatibilityAssessment,
    Component,
    ImpactTrace,
    MigrationStep,
    RollbackStep,
    SpecificationAnalysis,
    SpecificationAnalysisError,
    analyze_specification_contribution,
    analysis_digest,
    validate_analysis,
)
from opc_agents.specification_contribution import (
    Contribution,
    Requirement,
    SourceRef,
)


def _valid_contribution() -> Contribution:
    return Contribution(
        contribution_id="contrib-1",
        project_id="p-1",
        request_id="r-1",
        route="A",
        section_id="section-1",
        specialist_agent_id="opc.strategy",
        requirements=(
            Requirement(
                "R1", "Requirement one", "docs/brief.md",
                "Criterion one", "unit test",
            ),
            Requirement(
                "R2", "Requirement two", "docs/spec.md",
                "Criterion two", "unit test",
                depends_on=("R1",),
            ),
        ),
        sources=(
            SourceRef("src-1", "docs/brief.md", "a" * 64),
            SourceRef("src-2", "docs/spec.md", "b" * 64),
        ),
    )


def test_analysis_derives_affected_components():
    contribution = _valid_contribution()
    as_is = (Component("comp-existing", "Existing component", "module", "1", "src/existing.py"),)
    analysis = analyze_specification_contribution(
        contribution=contribution,
        baseline_id="baseline-1",
        as_is_components=as_is,
    )
    assert "comp-existing" in analysis.affected_components
    assert "req:R1" in analysis.affected_components
    assert "req:R2" in analysis.affected_components


def test_analysis_requires_rollback_for_every_migration():
    contribution = _valid_contribution()
    analysis = analyze_specification_contribution(
        contribution=contribution,
        baseline_id="baseline-1",
        as_is_components=(),
    )
    broken = SpecificationAnalysis(
        analysis_id=analysis.analysis_id,
        project_id=analysis.project_id,
        request_id=analysis.request_id,
        route=analysis.route,
        baseline_id=analysis.baseline_id,
        as_is_components=analysis.as_is_components,
        to_be_components=analysis.to_be_components,
        affected_components=analysis.affected_components,
        dependencies=analysis.dependencies,
        interfaces=analysis.interfaces,
        backward_compatibility=analysis.backward_compatibility,
        migration_plan=(MigrationStep("m1", "d", "c", "roll-missing"),),
        rollback_plan=analysis.rollback_plan,
        regression_derivation=analysis.regression_derivation,
        impact_traceability=analysis.impact_traceability,
    )
    with pytest.raises(SpecificationAnalysisError, match="missing rollback"):
        validate_analysis(broken)


def test_analysis_traceability_covers_all_requirements():
    contribution = _valid_contribution()
    analysis = analyze_specification_contribution(
        contribution=contribution,
        baseline_id="baseline-1",
        as_is_components=(),
    )
    broken = SpecificationAnalysis(
        analysis_id=analysis.analysis_id,
        project_id=analysis.project_id,
        request_id=analysis.request_id,
        route=analysis.route,
        baseline_id=analysis.baseline_id,
        as_is_components=analysis.as_is_components,
        to_be_components=analysis.to_be_components,
        affected_components=analysis.affected_components,
        dependencies=analysis.dependencies,
        interfaces=analysis.interfaces,
        backward_compatibility=analysis.backward_compatibility,
        migration_plan=analysis.migration_plan,
        rollback_plan=analysis.rollback_plan,
        regression_derivation=analysis.regression_derivation,
        impact_traceability=analysis.impact_traceability[:-1],
    )
    with pytest.raises(SpecificationAnalysisError, match="not covered by impact_traceability"):
        validate_analysis(broken)


def test_analysis_backward_compatibility_consistency():
    contribution = _valid_contribution()
    analysis = analyze_specification_contribution(
        contribution=contribution,
        baseline_id="baseline-1",
        as_is_components=(),
    )
    broken = SpecificationAnalysis(
        analysis_id=analysis.analysis_id,
        project_id=analysis.project_id,
        request_id=analysis.request_id,
        route=analysis.route,
        baseline_id=analysis.baseline_id,
        as_is_components=analysis.as_is_components,
        to_be_components=analysis.to_be_components,
        affected_components=analysis.affected_components,
        dependencies=analysis.dependencies,
        interfaces=analysis.interfaces,
        backward_compatibility=CompatibilityAssessment(
            compatible=True, breaking_changes=("changed API",),
        ),
        migration_plan=analysis.migration_plan,
        rollback_plan=analysis.rollback_plan,
        regression_derivation=analysis.regression_derivation,
        impact_traceability=analysis.impact_traceability,
    )
    with pytest.raises(SpecificationAnalysisError, match="cannot be True when breaking_changes"):
        validate_analysis(broken)


def test_analysis_digest_is_deterministic():
    contribution = _valid_contribution()
    a1 = analyze_specification_contribution(
        contribution=contribution, baseline_id="baseline-1", as_is_components=(),
    )
    a2 = analyze_specification_contribution(
        contribution=contribution, baseline_id="baseline-1", as_is_components=(),
    )
    assert analysis_digest(a1) == analysis_digest(a2)
    assert a1.digest_sha256 == analysis_digest(a1)
