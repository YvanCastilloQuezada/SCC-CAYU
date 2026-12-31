from dataclasses import replace

import pytest

from opc_agents.specification_contribution import (
    SpecificationContribution,
    SpecificationContributionError,
    SpecificationRequirement,
    assemble_specification_bundle,
)


def requirement(requirement_id="FR-001", *, depends_on=()):
    return SpecificationRequirement(
        requirement_id=requirement_id,
        statement="The system shall expose a verifiable capability.",
        requirement_type="FUNCTIONAL",
        priority="P1",
        source_refs=("evidence:need-1",),
        acceptance_criteria=("A test demonstrates the expected behavior.",),
        verification_method="Automated integration test",
        component_refs=("component:api",),
        depends_on=depends_on,
    )


def contribution(*, route="A", contribution_id="contrib-1", requirements=None,
                 workstream_id="", workstream_kind="", existing_asset_id=""):
    return SpecificationContribution(
        contract=SpecificationContribution.CONTRACT,
        project_id="project-1",
        request_id="request-1",
        route=route,
        contributor_agent_id="opc.specialist.architecture",
        contribution_id=contribution_id,
        scope="Project-scoped specification contribution.",
        requirements=tuple(requirements or (requirement(),)),
        evidence_refs=("evidence:need-1",),
        workstream_id=workstream_id,
        workstream_kind=workstream_kind,
        existing_asset_id=existing_asset_id,
    )


def test_route_a_bundle_assembles_and_is_order_independent():
    first = contribution(contribution_id="a", requirements=(requirement("FR-001"),))
    second = contribution(contribution_id="b", requirements=(requirement("FR-002"),))
    one = assemble_specification_bundle((first, second))
    two = assemble_specification_bundle((second, first))
    assert one.digest_sha256 == two.digest_sha256
    assert one.requirement_ids == ("FR-001", "FR-002")


def test_route_b_requires_existing_asset_identity():
    with pytest.raises(SpecificationContributionError, match="existing_asset_id"):
        contribution(route="B")
    dossier = contribution(route="B", existing_asset_id="asset:existing-1")
    assert dossier.route == "B"


def test_route_c_requires_new_existing_and_shared_workstreams():
    new = contribution(route="C", contribution_id="new",
                       requirements=(requirement("FR-001"),),
                       workstream_id="WS-NEW", workstream_kind="NEW")
    existing = contribution(route="C", contribution_id="existing",
                            requirements=(requirement("FR-002"),),
                            workstream_id="WS-EXISTING", workstream_kind="EXISTING",
                            existing_asset_id="asset:1")
    shared = contribution(route="C", contribution_id="shared",
                          requirements=(requirement("FR-003"),),
                          workstream_id="WS-SHARED", workstream_kind="SHARED",
                          existing_asset_id="asset:shared")
    bundle = assemble_specification_bundle((new, existing, shared))
    assert bundle.route == "C"
    with pytest.raises(SpecificationContributionError, match="NEW, EXISTING and SHARED"):
        assemble_specification_bundle((new, existing))


def test_route_c_rejects_workstream_kind_drift():
    new = contribution(route="C", contribution_id="new",
                       requirements=(requirement("FR-001"),),
                       workstream_id="WS-1", workstream_kind="NEW")
    drift = contribution(route="C", contribution_id="drift",
                         requirements=(requirement("FR-002"),),
                         workstream_id="WS-1", workstream_kind="EXISTING",
                         existing_asset_id="asset:1")
    with pytest.raises(SpecificationContributionError, match="kind drift"):
        assemble_specification_bundle((new, drift))


def test_bundle_rejects_cross_project_or_route_mixing():
    first = contribution()
    other = replace(first, project_id="project-2", contribution_id="other")
    with pytest.raises(SpecificationContributionError, match="share project"):
        assemble_specification_bundle((first, other))


def test_bundle_rejects_duplicate_requirement_ids_across_agents():
    first = contribution(contribution_id="a")
    second = contribution(contribution_id="b")
    with pytest.raises(SpecificationContributionError, match="globally unique"):
        assemble_specification_bundle((first, second))


def test_requirement_dependencies_can_cross_contributions_but_must_resolve():
    upstream = contribution(contribution_id="a", requirements=(requirement("FR-001"),))
    downstream = contribution(
        contribution_id="b",
        requirements=(requirement("FR-002", depends_on=("FR-001",)),),
    )
    assert len(assemble_specification_bundle((upstream, downstream)).requirement_ids) == 2
    invalid = contribution(
        contribution_id="c",
        requirements=(requirement("FR-003", depends_on=("FR-404",)),),
    )
    with pytest.raises(SpecificationContributionError, match="unknown requirement dependency"):
        assemble_specification_bundle((upstream, invalid))


def test_requirement_source_must_be_in_contribution_evidence_register():
    item = replace(requirement(), source_refs=("evidence:missing",))
    with pytest.raises(SpecificationContributionError, match="source_ref"):
        contribution(requirements=(item,))


def test_version_must_be_semver():
    with pytest.raises(SpecificationContributionError, match="semantic version"):
        replace(contribution(), version="v1")


def test_requirement_section_identity_is_typed_and_legacy_digest_is_preserved():
    legacy = requirement("FR-001")
    assert "section_id" not in legacy.__dict__ or legacy.section_id == ""
    legacy_payload = contribution(requirements=(legacy,)).canonical_payload()
    assert "section_id" not in legacy_payload["requirements"][0]

    functional = replace(legacy, section_id="functional")
    technical = replace(requirement("FR-002"), section_id="technical")
    multi_section = contribution(
        contribution_id="two-sections",
        requirements=(functional, technical),
    )
    payload = multi_section.canonical_payload()
    assert payload["requirements"][0]["section_id"] == "functional"
    assert payload["requirements"][1]["section_id"] == "technical"
    assert multi_section.digest_sha256 != contribution(
        contribution_id="two-sections",
        requirements=(legacy, requirement("FR-002")),
    ).digest_sha256


def test_requirement_section_identity_rejects_non_string_values():
    with pytest.raises(SpecificationContributionError, match="section_id must be a string"):
        replace(requirement(), section_id=42)
