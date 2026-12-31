from __future__ import annotations

from lifecycle_fixtures import approved_stage2

from opc_agents.design_package_bridge import (
    DesignPackageArtifactPayload,
    build_requirements_artifact_payload,
)
from opc_agents.product_blueprint import (
    ArchitectureComponent,
    BlueprintInput,
    GateStatus,
    ProductUser,
    ViabilityAssessment,
    verify_product_blueprint,
)
from opc_agents.specification_analysis import (
    SpecificationAnalysis,
    analyze_specification_bundle,
)
from opc_agents.specification_contribution import (
    SpecificationContribution,
    SpecificationRequirement,
    assemble_specification_bundle,
    verify_specification_bundle,
)
from opc_agents.specification_route_adapters import adapt_route_a_blueprint
from opc_agents.specification_test_cases import derive_specification_test_cases


def _contribution() -> SpecificationContribution:
    requirement = SpecificationRequirement(
        requirement_id="FR-101",
        statement="The calculator evaluates arithmetic expressions.",
        requirement_type="FUNCTIONAL",
        priority="P1",
        source_refs=("evidence:source",),
        acceptance_criteria=("Arithmetic results are correct.",),
        verification_method="Automated integration test",
        component_refs=("core",),
        depends_on=(),
    )
    return SpecificationContribution(
        contract=SpecificationContribution.CONTRACT,
        project_id="PRJ-001",
        request_id="REQ-001",
        route="A",
        contributor_agent_id="opc.specialist.api",
        contribution_id="c1",
        scope="Scientific calculator scope.",
        requirements=(requirement,),
        evidence_refs=("evidence:source",),
    )


def test_bundle_analysis_route_adapter_and_design_package_bridge_compose():
    contribution = _contribution()
    bundle = assemble_specification_bundle((contribution,))
    assert verify_specification_bundle(bundle)

    analysis = analyze_specification_bundle(bundle)
    assert isinstance(analysis, SpecificationAnalysis)
    assert analysis.project_id == bundle.project_id
    assert analysis.request_id == bundle.request_id
    assert analysis.route == bundle.route
    assert analysis.bundle_digest_sha256 == bundle.digest_sha256

    dossier, review = approved_stage2()
    native_input = BlueprintInput(
        project_id="PRJ-001",
        request_id="REQ-001",
        product_name="Validated product",
        problem_statement="A documented user problem with measurable impact.",
        value_proposition="A bounded product capability with measurable benefit.",
        target_users=(ProductUser("Operators", "Fragmented workflow", "Consistent workflow"),),
        in_scope=("Core workflow",),
        out_of_scope=("External integrations",),
        requirements=(),
        architecture=(ArchitectureComponent("core", "Core product capability"),),
        key_user_journeys=("Complete the core workflow",),
        constraints=("Existing delivery environment",),
        assumptions=("Users have authenticated access",),
        risks=("Adoption risk is tracked",),
        open_questions=(),
        preinvestment_dossier=dossier,
        preinvestment_review=review,
        viability=ViabilityAssessment(
            GateStatus.VALIDATED,
            GateStatus.VALIDATED,
            GateStatus.VALIDATED,
            GateStatus.VALIDATED,
            dossier.committee_recommendation,
            dossier.digest_sha256,
        ),
    )
    blueprint = adapt_route_a_blueprint(bundle, native_input)
    assert blueprint is not None
    assert blueprint.stage == 3
    assert verify_product_blueprint(blueprint)

    cases = derive_specification_test_cases(
        contribution.requirements,
        project_id=bundle.project_id,
        request_id=bundle.request_id,
        route=bundle.route,
        contribution_digest_sha256=contribution.digest_sha256,
    )
    payload = build_requirements_artifact_payload(
        bundle, analysis, cases, specification_plan_digest_sha256="a" * 64
    )
    assert isinstance(payload, DesignPackageArtifactPayload)
    assert payload.artifact_type == "REQUIREMENTS_SPECIFICATION"
    assert payload.content["source_bundle_digest_sha256"] == bundle.digest_sha256
    assert payload.content["project_id"] == bundle.project_id
    assert payload.content["request_id"] == bundle.request_id
    assert payload.content["route"] == bundle.route
    assert payload.content["verification_status"] == "PLANNED_NOT_EXECUTED"
