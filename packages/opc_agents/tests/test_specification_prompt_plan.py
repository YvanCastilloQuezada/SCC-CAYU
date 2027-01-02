import pytest

from opc_agents.agent_director import ProjectContext
from opc_agents.specification_prompt_plan import (
    SpecificationPlanningError,
    SpecificationSectionRequest,
    compile_specification_prompt_plan,
)


def context():
    return ProjectContext(
        project_id="PROJECT-01",
        request_id="REQUEST-01",
        domain="software",
        software_kind="web application",
        product_typology="service platform",
        industry="general",
        jurisdiction="PE",
        project_phase="SPECIFICATION",
        objectives=("define a verifiable product specification",),
        constraints=("no external side effects",),
        unknowns=("deployment topology not confirmed",),
        authoritative_sources=("evidence:intake-001",),
    )


def section(section_id, agent_id):
    return SpecificationSectionRequest(
        section_id=section_id,
        title=f"Section {section_id}",
        description="Define the requirements and evidence for this bounded section.",
        agent_id=agent_id,
        deliverables=("structured requirements", "evidence register"),
        acceptance_criteria=("every requirement has a source and testable criterion",),
        mandatory_requirements=("Use stable requirement IDs.",),
        source_refs=("evidence:intake-001",),
    )


@pytest.mark.parametrize("route", ["A", "B", "C"])
def test_route_prompt_plan_uses_existing_director_and_catalog(route):
    plan = compile_specification_prompt_plan(
        context(),
        route,
        (
            section("requirements", "sdlc.business_analyst"),
            section("architecture", "sdlc.solution_architect"),
        ),
        model_profile_ref="model-profile:approved-local",
        policy_ref="scc-policy:project-scoped",
        tools_ref="cayu-tools:specification-read-write",
    )
    assert plan.contract == "scc.specification.prompt_plan.v1"
    assert plan.route == route
    assert plan.project_id == "PROJECT-01"
    assert len(plan.entries) == 2
    assert all(entry.prompt_test.passed for entry in plan.entries)
    assert all(entry.assignment.project_id == "PROJECT-01" for entry in plan.entries)
    assert all(entry.manifest.digest_sha256 for entry in plan.entries)
    assert len({entry.assignment.task_id for entry in plan.entries}) == 2


def test_prompt_plan_rejects_agent_outside_existing_catalog():
    with pytest.raises(SpecificationPlanningError, match="outside the OPC catalog"):
        compile_specification_prompt_plan(
            context(), "A", (section("requirements", "agent.unknown"),),
            model_profile_ref="m", policy_ref="p", tools_ref="t",
        )


def test_prompt_plan_rejects_duplicate_section_ids():
    with pytest.raises(SpecificationPlanningError, match="section IDs must be unique"):
        compile_specification_prompt_plan(
            context(), "A",
            (section("requirements", "sdlc.business_analyst"),
             section("requirements", "sdlc.solution_architect")),
            model_profile_ref="m", policy_ref="p", tools_ref="t",
        )


def test_prompt_plan_rejects_invalid_route():
    with pytest.raises(SpecificationPlanningError, match="route must be"):
        compile_specification_prompt_plan(
            context(), "D", (section("requirements", "sdlc.business_analyst"),),
            model_profile_ref="m", policy_ref="p", tools_ref="t",
        )


def test_prompt_plan_binds_section_and_route_into_manifest():
    plan = compile_specification_prompt_plan(
        context(), "C", (section("workstream-partition", "sdlc.solution_architect"),),
        model_profile_ref="m", policy_ref="p", tools_ref="t",
    )
    prompt = plan.entries[0].manifest.prompt_text
    assert "Route C product specification section workstream-partition" in prompt
    assert "scc.specification.contribution.v1" in prompt
    assert "Do not claim SCC approval" in prompt
