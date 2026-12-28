import pytest

from opc_agents.specification_contribution import (
    SpecificationContribution, SpecificationRequirement, assemble_specification_bundle,
)
from opc_agents.specification_route_adapters import (
    SpecificationRouteAdapterError, adapt_route_a_blueprint,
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
        # Route C bundle assembly requires NEW and EXISTING partitions.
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
        return assemble_specification_bundle((contribution, existing))
    return assemble_specification_bundle((contribution,))


def test_route_a_adapter_rejects_non_a_bundle():
    with pytest.raises(SpecificationRouteAdapterError, match="Route A"):
        adapt_route_a_blueprint(_bundle("B"), None)


def test_route_a_adapter_requires_native_blueprint_input():
    with pytest.raises(SpecificationRouteAdapterError, match="native_input"):
        adapt_route_a_blueprint(_bundle(), None)


def test_route_a_adapter_rejects_project_or_request_identity_drift():
    from opc_agents.product_blueprint import BlueprintInput

    # A typed but incomplete placeholder is not accepted as a valid route input;
    # identity mismatch is checked before native dossier construction.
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
