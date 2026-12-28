from opc_agents.specification_analysis import analyze_specification_bundle
from opc_agents.specification_contribution import (
    SpecificationContribution, SpecificationRequirement, assemble_specification_bundle,
    verify_specification_bundle,
)


def req(requirement_id, statement, depends_on=()):
    return SpecificationRequirement(
        requirement_id=requirement_id,
        statement=statement,
        requirement_type="FUNCTIONAL",
        priority="P1",
        source_refs=("evidence:source",),
        acceptance_criteria=("The behavior is demonstrated.",),
        verification_method="Automated integration test",
        depends_on=depends_on,
    )


def contribution(requirements, contribution_id="contrib"):
    return SpecificationContribution(
        contract=SpecificationContribution.CONTRACT,
        project_id="project-1",
        request_id="request-1",
        route="A",
        contributor_agent_id="opc.specialist.architecture",
        contribution_id=contribution_id,
        scope="Product specification scope.",
        requirements=tuple(requirements),
        evidence_refs=("evidence:source",),
    )


def test_clean_bundle_is_consistent_and_digest_bound():
    bundle = assemble_specification_bundle((
        contribution((req("FR-101", "The service returns a valid response."),)),
    ))
    analysis = analyze_specification_bundle(bundle)
    assert analysis.status == "CONSISTENT"
    assert analysis.can_converge is True
    assert analysis.bundle_digest_sha256 == bundle.digest_sha256


def test_duplicate_normalized_statements_require_independent_review():
    bundle = assemble_specification_bundle((
        contribution((req("FR-101", "The service returns a valid response."),), "a"),
        contribution((req("FR-102", " the service   returns a valid response "),), "b"),
    ))
    analysis = analyze_specification_bundle(bundle)
    assert analysis.status == "REVIEW_REQUIRED"
    assert analysis.can_converge is False
    assert analysis.findings[0].code == "POSSIBLE_DUPLICATE_REQUIREMENT"
    assert analysis.findings[0].requirement_ids == ("FR-101", "FR-102")


def test_dependency_cycle_blocks_convergence():
    bundle = assemble_specification_bundle((
        contribution((req("FR-101", "Capability A.", ("FR-102",)),), "a"),
        contribution((req("FR-102", "Capability B.", ("FR-101",)),), "b"),
    ))
    analysis = analyze_specification_bundle(bundle)
    assert analysis.status == "BLOCKED"
    assert analysis.can_converge is False
    assert any(item.code == "REQUIREMENT_DEPENDENCY_CYCLE" for item in analysis.findings)


def test_analysis_digest_and_finding_ids_are_deterministic():
    bundle = assemble_specification_bundle((
        contribution((req("FR-101", "The service returns a valid response."),), "a"),
        contribution((req("FR-102", "The service returns a valid response."),), "b"),
    ))
    first = analyze_specification_bundle(bundle)
    second = analyze_specification_bundle(bundle)
    assert first.digest_sha256 == second.digest_sha256
    assert [item.finding_id for item in first.findings] == [
        item.finding_id for item in second.findings
    ]


def test_bundle_digest_verification_rejects_tampered_content_and_metadata():
    from dataclasses import replace
    import pytest
    from opc_agents.specification_analysis import SpecificationAnalysisError

    bundle = assemble_specification_bundle((
        contribution((req("FR-101", "The service returns a valid response."),)),
    ))
    assert verify_specification_bundle(bundle)

    changed_requirement = req("FR-101", "The service returns a different response.")
    changed_contribution = replace(
        bundle.contributions[0], requirements=(changed_requirement,)
    )
    tampered = replace(bundle, contributions=(changed_contribution,))
    assert not verify_specification_bundle(tampered)
    with pytest.raises(SpecificationAnalysisError, match="canonical digest"):
        analyze_specification_bundle(tampered)

    bad_metadata = replace(bundle, requirement_ids=("FR-999",))
    assert not verify_specification_bundle(bad_metadata)
    with pytest.raises(SpecificationAnalysisError, match="canonical digest"):
        analyze_specification_bundle(bad_metadata)


def test_declared_assumptions_and_unknowns_require_review():
    from dataclasses import replace

    base = contribution((req("FR-101", "The service returns a valid response."),))
    item = replace(
        base,
        assumptions=("The upstream identity provider is available.",),
        unknowns=("Peak request volume is not established.",),
    )
    bundle = assemble_specification_bundle((item,))
    analysis = analyze_specification_bundle(bundle)

    assert analysis.status == "REVIEW_REQUIRED"
    assert analysis.can_converge is False
    assert {finding.code for finding in analysis.findings} == {
        "ASSUMPTIONS_REQUIRE_VALIDATION",
        "UNRESOLVED_SPECIFICATION_UNKNOWNS",
    }
    assert all(finding.severity == "REVIEW" for finding in analysis.findings)
    assert all(finding.requirement_ids == ("FR-101",) for finding in analysis.findings)


def test_resolved_contribution_does_not_emit_assumption_or_unknown_findings():
    bundle = assemble_specification_bundle((
        contribution((req("FR-101", "The service returns a valid response."),)),
    ))
    analysis = analyze_specification_bundle(bundle)
    assert not any(finding.code in {
        "ASSUMPTIONS_REQUIRE_VALIDATION",
        "UNRESOLVED_SPECIFICATION_UNKNOWNS",
    } for finding in analysis.findings)
