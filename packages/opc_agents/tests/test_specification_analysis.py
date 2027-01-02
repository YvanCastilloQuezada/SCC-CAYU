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


def req_b(*, intent_fields=None):
    return SpecificationRequirement(
        requirement_id="FR-201",
        statement="Update the existing API capability.",
        requirement_type="FUNCTIONAL",
        priority="P1",
        source_refs=("evidence:source",),
        acceptance_criteria=("The API contract is verified.",),
        verification_method="Automated integration test",
        component_refs=("component:api",),
        interface_refs=("interface:auth",),
        component_dependency_refs=("component:db",),
        **(intent_fields or {}),
    )


def route_b_bundle(*, intent_fields=None):
    item = SpecificationContribution(
        contract=SpecificationContribution.CONTRACT,
        project_id="project-1",
        request_id="request-1",
        route="B",
        contributor_agent_id="opc.specialist.architecture",
        contribution_id="contrib-b",
        scope="Existing API update.",
        requirements=(req_b(intent_fields=intent_fields),),
        evidence_refs=("evidence:source",),
        existing_asset_id="asset:api",
    )
    return assemble_specification_bundle((item,))


def route_b_baseline():
    from opc_agents.specification_analysis import SpecificationBaseline
    return SpecificationBaseline(
        project_id="project-1",
        request_id="request-1",
        route="B",
        source_type="ROUTE_B_DOSSIER",
        source_status="ACCEPTED",
        source_ref="route-b:dossier-1",
        source_digest_sha256="a" * 64,
        context_digest_sha256="b" * 64,
        approval_ref="scc:decision-1",
        approval_digest_sha256="c" * 64,
        components=(
            {
                "component_ref": "component:api", "version": "1.0.0",
                "source_ref": "design:api", "source_digest_sha256": "d" * 64,
                "asset_refs": ("asset:api",), "dependency_refs": ("component:db",),
                "interface_refs": ("interface:auth",),
            },
            {
                "component_ref": "component:db", "version": "1.0.0",
                "source_ref": "design:db", "source_digest_sha256": "e" * 64,
                "asset_refs": (), "dependency_refs": (), "interface_refs": (),
            },
            {
                "component_ref": "component:web", "version": "1.0.0",
                "source_ref": "design:web", "source_digest_sha256": "f" * 64,
                "asset_refs": (), "dependency_refs": (), "interface_refs": (),
            },
        ),
        interfaces=(
            {
                "interface_ref": "interface:auth",
                "provider_component_ref": "component:api",
                "consumer_component_refs": ("component:web",),
                "contract_format": "JSON_SCHEMA",
                "source_ref": "design:interface-auth",
                "source_digest_sha256": "1" * 64,
            },
        ),
        tests=(
            {
                "test_ref": "test:auth-contract",
                "component_refs": ("component:api", "component:web"),
                "interface_refs": ("interface:auth",),
                "source_ref": "test-artifact:auth",
                "source_digest_sha256": "2" * 64,
                "status": "PASS",
            },
        ),
    )


def test_clean_bundle_is_consistent_and_digest_bound():
    from opc_agents.specification_analysis import SpecificationBaseline
    bundle = assemble_specification_bundle((
        contribution((req("FR-101", "The service returns a valid response."),)),
    ))
    baseline = SpecificationBaseline(
        project_id="project-1", request_id="request-1", route="A",
        source_type="PROJECT_PROFILE", source_status="APPROVED",
        source_ref="project-profile:revision-1", source_digest_sha256="3" * 64,
        context_digest_sha256="4" * 64, approval_ref="scc:project-profile-decision",
        approval_digest_sha256="5" * 64,
    )
    analysis = analyze_specification_bundle(bundle, baseline=baseline, change_intent="FEATURE")
    assert analysis.status == "CONSISTENT"
    assert analysis.impact_status == "READY_FOR_SCC_REVIEW"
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


def test_impact_analysis_fails_closed_without_authorized_baseline():
    analysis = analyze_specification_bundle(
        route_b_bundle(), change_intent="BUGFIX",
    )
    assert analysis.impact_status == "BLOCKED_BASELINE_MISSING"
    assert analysis.impact_findings[0].code == "BASELINE_MISSING"
    assert analysis.can_converge is False


def test_route_b_impact_maps_existing_components_and_regression_tests():
    analysis = analyze_specification_bundle(
        route_b_bundle(), baseline=route_b_baseline(), change_intent="BUGFIX",
    )
    assert analysis.impact_status == "REVIEW_REQUIRED"
    assert analysis.impact_items[0]["component_ref"] == "component:api"
    assert analysis.impact_items[0]["impact_type"] == "MODIFY"
    assert analysis.compatibility_findings[0]["status"] == "UNKNOWN"
    assert analysis.regression_cases[0]["test_ref"] == "test:auth-contract"
    assert analysis.can_converge is False


def test_refactor_is_blocked_when_backward_compatibility_is_unproven():
    analysis = analyze_specification_bundle(
        route_b_bundle(), baseline=route_b_baseline(), change_intent="REFACTOR",
    )
    assert analysis.impact_status == "BLOCKED"
    assert any(item.code == "REFACTOR_COMPATIBILITY_UNPROVEN" for item in analysis.impact_findings)


def test_hotfix_requires_explicit_rollback_steps():
    analysis = analyze_specification_bundle(
        route_b_bundle(), baseline=route_b_baseline(), change_intent="HOTFIX",
    )
    assert analysis.impact_status == "BLOCKED"
    assert any(item.code == "HOTFIX_ROLLBACK_MISSING" for item in analysis.impact_findings)


def test_deprecation_requires_explicit_migration_steps():
    analysis = analyze_specification_bundle(
        route_b_bundle(), baseline=route_b_baseline(), change_intent="DEPRECATE",
    )
    assert analysis.impact_status == "BLOCKED"
    assert any(item.code == "DEPRECATION_MIGRATION_MISSING" for item in analysis.impact_findings)


def test_route_c_baseline_and_bundle_require_all_three_workstreams():
    from opc_agents.specification_analysis import SpecificationBaseline
    from opc_agents.specification_contribution import SpecificationContributionError
    import pytest

    workstreams = (
        {"workstream_id": "WS-NEW", "kind": "NEW", "owner": "owner:new", "scope": "new scope"},
        {
            "workstream_id": "WS-EXISTING", "kind": "EXISTING", "owner": "owner:existing",
            "scope": "existing scope", "existing_asset_id": "asset:existing",
        },
        {
            "workstream_id": "WS-SHARED", "kind": "SHARED", "owner": "owner:shared",
            "scope": "shared scope", "existing_asset_id": "asset:shared",
            "provider_owner": "owner:provider", "consumer_owner": "owner:consumer",
        },
    )
    baseline = SpecificationBaseline(
        project_id="project-1", request_id="request-1", route="C",
        source_type="ROUTE_C_DOSSIER", source_status="ACCEPTED",
        source_ref="route-c:dossier-1", source_digest_sha256="6" * 64,
        context_digest_sha256="7" * 64, approval_ref="scc:decision-c1",
        approval_digest_sha256="8" * 64,
        components=(
            {
                "component_ref": "component:existing", "version": "1.0.0",
                "source_ref": "design:existing", "source_digest_sha256": "9" * 64,
                "asset_refs": ("asset:existing",), "dependency_refs": (), "interface_refs": (),
            },
            {
                "component_ref": "component:shared", "version": "1.0.0",
                "source_ref": "design:shared", "source_digest_sha256": "a" * 64,
                "asset_refs": ("asset:shared",), "dependency_refs": (), "interface_refs": (),
            },
        ),
        workstreams=workstreams,
        tests=(
            {
                "test_ref": "test:existing-regression",
                "component_refs": ("component:existing",), "interface_refs": (),
                "source_ref": "test-artifact:existing", "source_digest_sha256": "b" * 64,
                "status": "PASS",
            },
            {
                "test_ref": "test:shared-regression",
                "component_refs": ("component:shared",), "interface_refs": (),
                "source_ref": "test-artifact:shared", "source_digest_sha256": "c" * 64,
                "status": "PASS",
            },
        ),
    )
    assert len(baseline.digest_sha256) == 64
    new = SpecificationContribution(
        contract=SpecificationContribution.CONTRACT, project_id="project-1",
        request_id="request-1", route="C", contributor_agent_id="agent:new",
        contribution_id="c-new", scope="new", requirements=(req("FR-301", "New capability."),),
        evidence_refs=("evidence:source",), workstream_id="WS-NEW", workstream_kind="NEW",
    )
    existing = SpecificationContribution(
        contract=SpecificationContribution.CONTRACT, project_id="project-1",
        request_id="request-1", route="C", contributor_agent_id="agent:existing",
        contribution_id="c-existing", scope="existing", requirements=(req("FR-302", "Existing capability."),),
        evidence_refs=("evidence:source",), workstream_id="WS-EXISTING",
        workstream_kind="EXISTING", existing_asset_id="asset:existing",
    )
    shared = SpecificationContribution(
        contract=SpecificationContribution.CONTRACT, project_id="project-1",
        request_id="request-1", route="C", contributor_agent_id="agent:shared",
        contribution_id="c-shared", scope="shared", requirements=(req("FR-303", "Shared capability."),),
        evidence_refs=("evidence:source",), workstream_id="WS-SHARED",
        workstream_kind="SHARED", existing_asset_id="asset:shared",
    )
    full_bundle = assemble_specification_bundle((new, existing, shared))
    assert analyze_specification_bundle(
        full_bundle, baseline=baseline, change_intent="FEATURE",
    ).impact_status == "READY_FOR_SCC_REVIEW"
    with pytest.raises(SpecificationContributionError, match="NEW, EXISTING and SHARED"):
        assemble_specification_bundle((new, existing))



def test_feature_change_to_existing_component_requires_passing_regression():
    from dataclasses import replace

    baseline = replace(route_b_baseline(), tests=())
    analysis = analyze_specification_bundle(
        route_b_bundle(), baseline=baseline, change_intent="FEATURE",
    )
    assert analysis.impact_status == "BLOCKED"
    assert any(item.code == "REGRESSION_COVERAGE_MISSING" for item in analysis.impact_findings)


def test_impact_report_exposes_explicit_as_is_and_to_be_component_state():
    analysis = analyze_specification_bundle(
        route_b_bundle(), baseline=route_b_baseline(), change_intent="BUGFIX",
    )
    change = next(item for item in analysis.impact_items if item.get("impact_type") == "MODIFY")
    assert change["as_is"] == {
        "version": "1.0.0",
        "dependency_refs": ["component:db"],
        "interface_refs": ["interface:auth"],
    }
    assert change["to_be"]["component_dependency_refs"] == ["component:db"]


def test_target_dependency_must_resolve_to_baseline_or_target_component():
    from dataclasses import replace

    original_bundle = route_b_bundle()
    original = original_bundle.contributions[0]
    requirement = replace(
        original.requirements[0], component_dependency_refs=("component:missing",),
    )
    contribution_item = replace(original, requirements=(requirement,))
    bundle = assemble_specification_bundle((contribution_item,))
    analysis = analyze_specification_bundle(
        bundle, baseline=route_b_baseline(), change_intent="FEATURE",
    )
    assert analysis.impact_status == "BLOCKED"
    assert any(item.code == "TARGET_DEPENDENCY_NOT_DECLARED" for item in analysis.impact_findings)


def test_explicit_dependency_removal_requires_migration_steps():
    from dataclasses import replace

    original_bundle = route_b_bundle()
    original = original_bundle.contributions[0]
    requirement = replace(
        original.requirements[0], component_dependency_refs=(),
        component_dependency_set_declared=True, migration_steps=(),
    )
    contribution_item = replace(original, requirements=(requirement,))
    bundle = assemble_specification_bundle((contribution_item,))
    analysis = analyze_specification_bundle(
        bundle, baseline=route_b_baseline(), change_intent="REFACTOR",
    )
    assert analysis.impact_status == "BLOCKED"
    assert any(item.code == "DEPENDENCY_REMOVAL_MIGRATION_MISSING" for item in analysis.impact_findings)

    migrated_requirement = replace(requirement, migration_steps=("Migrate consumers before removal.",))
    migrated_bundle = assemble_specification_bundle((replace(original, requirements=(migrated_requirement,)),))
    migrated_analysis = analyze_specification_bundle(
        migrated_bundle, baseline=route_b_baseline(), change_intent="REFACTOR",
    )
    assert not any(
        item.code == "DEPENDENCY_REMOVAL_MIGRATION_MISSING"
        for item in migrated_analysis.impact_findings
    )


def test_legacy_contribution_digest_omits_default_dependency_declaration_flag():
    bundle = route_b_bundle()
    requirement_payload = bundle.contributions[0].canonical_payload()["requirements"][0]
    assert "component_dependency_set_declared" not in requirement_payload
    assert verify_specification_bundle(bundle)



def test_regression_coverage_must_include_every_affected_component_and_interface():
    from dataclasses import replace

    baseline = replace(
        route_b_baseline(),
        tests=(
            {
                "test_ref": "test:component-only",
                "component_refs": ("component:api",),
                "interface_refs": (),
                "source_ref": "test-artifact:component-only",
                "source_digest_sha256": "3" * 64,
                "status": "PASS",
            },
        ),
    )
    analysis = analyze_specification_bundle(
        route_b_bundle(), baseline=baseline, change_intent="FEATURE",
    )
    assert analysis.impact_status == "BLOCKED"
    assert any(item.code == "REGRESSION_COVERAGE_INCOMPLETE" for item in analysis.impact_findings)
