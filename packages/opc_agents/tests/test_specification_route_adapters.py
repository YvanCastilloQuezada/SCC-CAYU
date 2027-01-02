import pytest

from opc_agents.specification_contribution import (
    SpecificationContribution, SpecificationRequirement, assemble_specification_bundle,
)
from opc_agents.specification_route_adapters import (
    SpecificationRouteAdapterError, adapt_route_a_blueprint, adapt_route_b_dossier,
    adapt_route_c_stage7,
)


def _bundle(route="A", project_id="project-1", request_id="request-1"):
    requirement = SpecificationRequirement(
        requirement_id="FR-101",
        statement="The product shall provide a validated capability.",
        requirement_type="FUNCTIONAL",
        priority="P1",
        source_refs=("evidence:source",),
        acceptance_criteria=("An automated test verifies the capability.",),
        verification_method="Automated integration test",
        component_refs=("core",),
        depends_on=(),
    )
    contribution = SpecificationContribution(
        contract=SpecificationContribution.CONTRACT,
        project_id=project_id,
        request_id=request_id,
        route=route,
        contributor_agent_id="opc.specialist.product",
        contribution_id="contribution-1",
        scope="Product requirements.",
        requirements=(requirement,),
        evidence_refs=("evidence:source",),
        existing_asset_id="asset-1" if route == "B" else "",
        workstream_id="workstream-new" if route == "C" else "",
        workstream_kind="NEW" if route == "C" else "",
    )
    if route == "C":
        existing_req = SpecificationRequirement(
            requirement_id="NFR-101",
            statement="The existing integration shall remain compatible.",
            requirement_type="NON_FUNCTIONAL",
            priority="P1",
            source_refs=("evidence:source",),
            acceptance_criteria=("Compatibility tests pass.",),
            verification_method="Automated regression test",
        )
        existing = SpecificationContribution(
            contract=SpecificationContribution.CONTRACT,
            project_id=project_id,
            request_id=request_id,
            route="C",
            contributor_agent_id="opc.specialist.integration",
            contribution_id="contribution-2",
            scope="Existing integration requirements.",
            requirements=(existing_req,),
            evidence_refs=("evidence:source",),
            workstream_id="workstream-existing",
            workstream_kind="EXISTING",
            existing_asset_id="asset-1",
        )
        shared_req = SpecificationRequirement(
            requirement_id="NFR-102",
            statement="The shared interface shall preserve provider-consumer ownership.",
            requirement_type="NON_FUNCTIONAL",
            priority="P1",
            source_refs=("evidence:source",),
            acceptance_criteria=("Both owners verify the shared contract.",),
            verification_method="Automated contract test",
        )
        shared = SpecificationContribution(
            contract=SpecificationContribution.CONTRACT,
            project_id=project_id,
            request_id=request_id,
            route="C",
            contributor_agent_id="opc.specialist.integration",
            contribution_id="contribution-3",
            scope="Shared interface requirements.",
            requirements=(shared_req,),
            evidence_refs=("evidence:source",),
            workstream_id="workstream-shared",
            workstream_kind="SHARED",
            existing_asset_id="asset-shared",
        )
        return assemble_specification_bundle((contribution, existing, shared))
    return assemble_specification_bundle((contribution,))


def test_route_a_adapter_rejects_non_a_bundle():
    with pytest.raises(SpecificationRouteAdapterError, match="Route A"):
        adapt_route_a_blueprint(_bundle("B"), None)


def test_route_a_adapter_requires_native_blueprint_input():
    with pytest.raises(SpecificationRouteAdapterError, match="native_input"):
        adapt_route_a_blueprint(_bundle(), None)


def test_route_a_adapter_rejects_project_or_request_identity_drift():
    from opc_agents.product_blueprint import BlueprintInput

    native = BlueprintInput(
        project_id="project-elsewhere",
        request_id="request-1",
        product_name="Product",
        problem_statement="A sufficiently described problem statement.",
        value_proposition="A sufficiently described value proposition.",
        target_users=(),
        in_scope=(),
        out_of_scope=(),
        requirements=(),
        architecture=(),
        key_user_journeys=(),
        constraints=(),
        assumptions=(),
        risks=(),
        open_questions=(),
        preinvestment_dossier=None,
        preinvestment_review=None,
        viability=None,
    )
    with pytest.raises(SpecificationRouteAdapterError, match="identity differ"):
        adapt_route_a_blueprint(_bundle(), native)



def _route_b_bundle():
    return _bundle("B", "PRJ-B", "REQ-B")


def _route_b_stage_input(stage, previous=None, review=None):
    from opc_agents.route_b import RouteBEvidence, RouteBInput, STAGE_DEFINITIONS
    deliverables = {
        key: f"Documented {key} with scope, owner and measurable outcome"
        for key in STAGE_DEFINITIONS[stage]["deliverables"]
    }
    evidence = tuple(
        RouteBEvidence(
            f"E-{stage}-{index}", f"Evidence for {key}",
            f"artifact://{stage}/{key}", "2026-12-27T10:00:00+00:00",
            "repository inspection", "VERIFIED",
        )
        for index, key in enumerate(STAGE_DEFINITIONS[stage]["deliverables"], 1)
    )
    refs = {key: (f"artifact://{stage}/{key}",)
            for key in STAGE_DEFINITIONS[stage]["deliverables"]}
    return RouteBInput(
        stage=stage, project_id="PRJ-B", request_id="REQ-B",
        product_id="asset-1", product_version="v2.4.1",
        previous_dossier=previous, previous_review=review,
        deliverables=deliverables, deliverable_evidence_refs=refs,
        evidence=evidence, risks=("Operational continuity risk assessed",),
        dependencies=("Existing repository and deployment inventory",),
        acceptance_criteria=("Output checked against source evidence",),
    )


def test_route_b_adapter_only_accepts_b4_and_preserves_asset_identity():
    from opc_agents.route_b import (
        RouteBDecision, build_route_b_dossier, record_route_b_review,
    )
    previous = review = None
    for stage in (1, 2, 3):
        data = _route_b_stage_input(stage, previous, review)
        if stage == 3:
            from dataclasses import replace
            from opc_agents.route_b import InterventionStrategy
            data = replace(data, selected_strategy=InterventionStrategy.MODERNIZE.value)
        previous = build_route_b_dossier(data)
        review = record_route_b_review(
            previous, review_id=f"REV-{stage}", decision=RouteBDecision.ACCEPTED,
            reviewer_ref="scc:reviewer", reviewed_digest_sha256=previous.digest_sha256,
        )
    data = _route_b_stage_input(4, previous, review)
    from dataclasses import replace
    from opc_agents.route_b import RouteBEvidence
    data = replace(data, evidence=data.evidence + (
        RouteBEvidence(
            "E-BUNDLE", "Specialist source evidence", "evidence:source",
            "2026-12-27T10:10:00+00:00", "source registry readback", "VERIFIED",
        ),
    ))
    dossier = adapt_route_b_dossier(_route_b_bundle(), data)
    assert dossier.stage == 4
    assert dossier.product_id == "asset-1"
    assert "FR-101" in dossier.deliverables["requirements_baseline"]
    assert "evidence:source" in dossier.deliverable_evidence_refs["requirements_baseline"]
    assert dossier.funding_authorized is False
    assert dossier.external_actions_authorized is False


def test_route_b_adapter_rejects_non_b4_input():
    from opc_agents.route_b import RouteBInput
    data = RouteBInput(
        stage=1, project_id="PRJ-B", request_id="REQ-B", product_id="asset-1",
        product_version="v2.4.1", previous_dossier=None, previous_review=None,
        deliverables={}, deliverable_evidence_refs={},
    )
    with pytest.raises(SpecificationRouteAdapterError, match="B4"):
        adapt_route_b_dossier(_route_b_bundle(), data)


def test_route_b_adapter_rejects_bundle_evidence_missing_from_native_register():
    from opc_agents.route_b import RouteBDecision, build_route_b_dossier, record_route_b_review
    previous = review = None
    for stage in (1, 2, 3):
        data = _route_b_stage_input(stage, previous, review)
        if stage == 3:
            from dataclasses import replace
            from opc_agents.route_b import InterventionStrategy
            data = replace(data, selected_strategy=InterventionStrategy.MODERNIZE.value)
        previous = build_route_b_dossier(data)
        review = record_route_b_review(
            previous, review_id=f"REV-M-{stage}", decision=RouteBDecision.ACCEPTED,
            reviewer_ref="scc:reviewer", reviewed_digest_sha256=previous.digest_sha256,
        )
    data = _route_b_stage_input(4, previous, review)
    with pytest.raises(SpecificationRouteAdapterError, match="absent from the native evidence register"):
        adapt_route_b_dossier(_route_b_bundle(), data)



def _route_c_c7_input(*, include_bundle_evidence=True):
    from opc_agents.route_c import (
        RouteCStageInput, RouteCWorkstream, STAGE_DEFINITIONS,
        build_route_c_dossier, record_route_c_review,
    )
    workstreams = (
        RouteCWorkstream("workstream-new", "NEW", "owner:new", "New capability scope"),
        RouteCWorkstream(
            "workstream-existing", "EXISTING", "owner:existing",
            "Existing asset scope", (), "", "", "asset-1",
        ),
        RouteCWorkstream(
            "workstream-shared", "SHARED", "owner:shared",
            "Shared interface scope", (), "owner:provider", "owner:consumer", "asset-shared",
        ),
    )
    previous = review = None
    for stage in range(1, 7):
        deliverables = {
            key: f"Substantive accepted output for {key}, including scope and evidence."
            for key in STAGE_DEFINITIONS[stage]["deliverables"]
        }
        refs = {key: (f"evidence://C{stage}/{key}",)
                for key in STAGE_DEFINITIONS[stage]["deliverables"]}
        data = RouteCStageInput(
            stage=stage, project_id="project-1", request_id="request-1",
            workstreams=workstreams, deliverables=deliverables, evidence_refs=refs,
            previous_dossier=previous, previous_review=review,
            workstream_decisions=(
                {
                    "workstream-new": "APPROVED",
                    "workstream-existing": "CONDITIONAL",
                    "workstream-shared": "CONDITIONAL",
                }
                if stage == 6 else None
            ),
        )
        previous = build_route_c_dossier(data)
        review = record_route_c_review(
            previous, review_id=f"REV-C{stage}", decision="ACCEPTED",
            reviewer_ref="scc:reviewer", reviewed_digest_sha256=previous.digest_sha256,
        )
    deliverables = {
        key: f"Substantive C7 output for {key}, including verified context."
        for key in STAGE_DEFINITIONS[7]["deliverables"]
    }
    refs = {key: (f"evidence://C7/{key}",)
            for key in STAGE_DEFINITIONS[7]["deliverables"]}
    if include_bundle_evidence:
        refs["requirements_traceability"] = ("evidence:source",)
    return RouteCStageInput(
        stage=7, project_id="project-1", request_id="request-1",
        workstreams=workstreams, deliverables=deliverables, evidence_refs=refs,
        previous_dossier=previous, previous_review=review,
    )


def test_route_c_adapter_applies_bundle_to_c7_and_preserves_workstream_provenance():
    import json
    from opc_agents.route_c import verify_route_c_dossier
    dossier = adapt_route_c_stage7(_bundle("C"), _route_c_c7_input())
    payload = json.loads(dossier.deliverables["requirements_traceability"])
    assert dossier.stage == 7
    assert verify_route_c_dossier(dossier)
    assert payload["bundle_digest_sha256"] == _bundle("C").digest_sha256
    assert {item["workstream_id"] for item in payload["requirements"]} == {
        "workstream-new", "workstream-existing", "workstream-shared"
    }
    assert dossier.workstream_decisions["workstream-new"] == "APPROVED"


def test_route_c_adapter_rejects_non_c7_input():
    from opc_agents.route_c import RouteCStageInput
    native = RouteCStageInput(
        stage=6, project_id="project-1", request_id="request-1",
        workstreams=(), deliverables={}, evidence_refs={},
    )
    with pytest.raises(SpecificationRouteAdapterError, match="C7"):
        adapt_route_c_stage7(_bundle("C"), native)


def test_route_c_adapter_rejects_bundle_evidence_missing_from_native_references():
    with pytest.raises(SpecificationRouteAdapterError, match="absent from the native C evidence"):
        adapt_route_c_stage7(_bundle("C"), _route_c_c7_input(include_bundle_evidence=False))



def test_route_c_adapter_rejects_existing_asset_identity_drift():
    from dataclasses import replace
    native = _route_c_c7_input()
    changed = tuple(
        replace(item, existing_asset_id="asset-different")
        if item.workstream_id == "workstream-existing" else item
        for item in native.workstreams
    )
    with pytest.raises(SpecificationRouteAdapterError, match="existing asset identity differs"):
        adapt_route_c_stage7(_bundle("C"), replace(native, workstreams=changed))



def test_route_a_adapter_builds_blueprint_with_approved_native_preinvestment_chain():
    from lifecycle_fixtures import approved_stage2
    from opc_agents.product_blueprint import (
        ArchitectureComponent, BlueprintInput, GateStatus, ProductUser,
        ViabilityAssessment, verify_product_blueprint,
    )
    dossier, review = approved_stage2()
    native = BlueprintInput(
        project_id="PRJ-001", request_id="REQ-001",
        product_name="Validated product",
        problem_statement="A documented user problem with measurable impact.",
        value_proposition="A bounded product capability with measurable benefit.",
        target_users=(ProductUser("Operators", "Fragmented workflow", "Consistent workflow"),),
        in_scope=("Core workflow",), out_of_scope=("External integrations",),
        requirements=(),
        architecture=(ArchitectureComponent("core", "Core product capability"),),
        key_user_journeys=("Complete the core workflow",),
        constraints=("Existing delivery environment",),
        assumptions=("Users have authenticated access",),
        risks=("Adoption risk is tracked",), open_questions=(),
        preinvestment_dossier=dossier, preinvestment_review=review,
        viability=ViabilityAssessment(
            GateStatus.VALIDATED, GateStatus.VALIDATED,
            GateStatus.VALIDATED, GateStatus.VALIDATED,
            dossier.committee_recommendation, dossier.digest_sha256,
        ),
    )
    blueprint = adapt_route_a_blueprint(_bundle("A", "PRJ-001", "REQ-001"), native)
    assert blueprint.stage == 3
    assert verify_product_blueprint(blueprint)
    assert blueprint.requirements[0]["requirement_id"] == "FR-101"
    assert blueprint.requirements[0]["priority"] == "MUST"
    assert "evidence:source" in blueprint.requirements[0]["evidence_refs"]
    assert blueprint.requirements[0]["verification_method"] == "Automated integration test"
    assert blueprint.requirements[0]["component_refs"] == ["core"]
    assert blueprint.requirements[0]["depends_on"] == []
    assert blueprint.funding_authorized is False


def test_route_adapters_reject_bundle_content_tampering_before_translation():
    from dataclasses import replace
    original = _bundle("A")
    changed_requirement = replace(
        original.contributions[0].requirements[0],
        statement="Tampered specialist requirement.",
    )
    changed_contribution = replace(
        original.contributions[0], requirements=(changed_requirement,)
    )
    tampered = replace(original, contributions=(changed_contribution,))
    with pytest.raises(SpecificationRouteAdapterError, match="intact"):
        adapt_route_a_blueprint(tampered, None)
