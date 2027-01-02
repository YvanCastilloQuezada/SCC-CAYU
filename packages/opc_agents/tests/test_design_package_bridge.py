from dataclasses import replace

import pytest

from opc_agents.design_package_bridge import (
    DesignPackageBridgeError, build_requirements_artifact_payload,
)
from opc_agents.specification_analysis import analyze_specification_bundle
from opc_agents.specification_contribution import (
    SpecificationContribution, SpecificationRequirement, assemble_specification_bundle,
)
from opc_agents.specification_test_cases import derive_specification_test_cases

PLAN_DIGEST = "a" * 64


def make_contribution(route="A", contribution_id="c1"):
    requirement = SpecificationRequirement(
        requirement_id="FR-101",
        statement="The system exposes the required capability.",
        requirement_type="FUNCTIONAL",
        priority="P1",
        source_refs=("discovery:source-1",),
        acceptance_criteria=("A valid request receives a valid response.",
                             "An invalid request is rejected."),
        verification_method="Automated integration test",
    )
    values = dict(
        contract=SpecificationContribution.CONTRACT,
        project_id="project-1",
        request_id="request-1",
        route=route,
        contributor_agent_id="opc.specialist.api",
        contribution_id=contribution_id,
        scope="API capability scope.",
        requirements=(requirement,),
        evidence_refs=("discovery:source-1",),
    )
    if route == "B":
        values["existing_asset_id"] = "asset-1"
    if route == "C":
        values.update(workstream_id="workstream-new", workstream_kind="NEW")
    return SpecificationContribution(**values)


def build(route="A"):
    bundle = assemble_specification_bundle((make_contribution(route),))
    analysis = analyze_specification_bundle(bundle)
    contribution = bundle.contributions[0]
    cases = derive_specification_test_cases(
        contribution.requirements,
        project_id=bundle.project_id,
        request_id=bundle.request_id,
        route=bundle.route,
        contribution_digest_sha256=contribution.digest_sha256,
    )
    return bundle, analysis, cases


@pytest.mark.parametrize("route", ["A", "B"])
def test_bridge_builds_existing_requirements_artifact_payload(route):
    bundle, analysis, cases = build(route)
    payload = build_requirements_artifact_payload(
        bundle, analysis, cases, specification_plan_digest_sha256=PLAN_DIGEST
    )
    assert payload.artifact_type == "REQUIREMENTS_SPECIFICATION"
    assert payload.evidence_refs == ("discovery:source-1",)
    assert set(payload.api_body(bundle.project_id)) == {
        "project_id", "artifact_type", "content", "evidence_refs"
    }
    assert payload.content["source_bundle_digest_sha256"] == bundle.digest_sha256
    assert payload.content["specification_plan_digest_sha256"] == PLAN_DIGEST
    assert payload.content["verification_status"] == "PLANNED_NOT_EXECUTED"
    assert len(payload.content["planned_verification_cases"]) == 2


def test_bridge_rejects_analysis_from_another_bundle():
    bundle, analysis, cases = build()
    other_bundle, _, _ = build("B")
    with pytest.raises(DesignPackageBridgeError, match="does not match"):
        build_requirements_artifact_payload(
            bundle, analyze_specification_bundle(other_bundle), cases, specification_plan_digest_sha256=PLAN_DIGEST,
        )


def test_bridge_rejects_missing_or_tampered_verification_case():
    bundle, analysis, cases = build()
    with pytest.raises(DesignPackageBridgeError, match="every acceptance criterion"):
        build_requirements_artifact_payload(
            bundle, analysis, cases[:1], specification_plan_digest_sha256=PLAN_DIGEST
        )
    changed = replace(cases[0], contribution_digest_sha256="0" * 64)
    with pytest.raises(DesignPackageBridgeError, match="digest mismatch"):
        build_requirements_artifact_payload(
            bundle, analysis, (changed, cases[1]), specification_plan_digest_sha256=PLAN_DIGEST
        )


def test_bridge_rejects_blocked_bundle():
    base = make_contribution()
    first = base.requirements[0]
    second = SpecificationRequirement(
        requirement_id="FR-102",
        statement="The dependent capability is available.",
        requirement_type="FUNCTIONAL",
        priority="P1",
        source_refs=("discovery:source-1",),
        acceptance_criteria=("The dependent capability is verified.",),
        verification_method="Automated integration test",
        depends_on=("FR-101",),
    )
    first = replace(first, depends_on=("FR-102",))
    cyclic = replace(base, requirements=(first, second))
    bundle = assemble_specification_bundle((cyclic,))
    analysis = analyze_specification_bundle(bundle)
    contribution = bundle.contributions[0]
    cases = derive_specification_test_cases(
        contribution.requirements, project_id=bundle.project_id,
        request_id=bundle.request_id, route=bundle.route,
        contribution_digest_sha256=contribution.digest_sha256,
    )
    with pytest.raises(DesignPackageBridgeError, match="blocked"):
        build_requirements_artifact_payload(
            bundle, analysis, cases, specification_plan_digest_sha256=PLAN_DIGEST
        )
