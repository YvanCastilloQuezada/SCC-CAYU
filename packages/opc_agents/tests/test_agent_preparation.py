from __future__ import annotations

import pytest

from opc_agents.agent_director import AgentDirector, ContextOverlay, ProjectContext
from opc_agents.agent_lifecycle import AgentIntake
from opc_agents.agent_preparation import (
    AgentPreparationError,
    GovernedAgentPreparation,
)
from opc_agents.agent_need_assessment import AgentNeedAssessment


class ReuseExistingNeedAnalyzer:
    def assess(self, intake, *, project_definitions=()):
        return AgentNeedAssessment(
            intake.intake_id, intake.project_id, "REUSE_EXISTING",
            ("Existing role is suitable for this integration test.",),
            (), (), (), (), "test-digest",
        )


def inputs():
    intake = AgentIntake(
        intake_id="REQ-001", project_id="PROJECT-001", requested_by="owner",
        request_origin="OWNER",
        problem_statement="Need software engineering for a web application",
        expected_outcome="Produce software engineering implementation plan",
        required_knowledge=("software engineering",),
        required_integrations=("web application",),
        data_domains=("project data",),
        constraints=("no production changes",),
        out_of_scope=("no deployment",),
        success_metrics=("all requirements trace to tests",),
    )
    context = ProjectContext(
        project_id="PROJECT-001", request_id="REQ-001", domain="software",
        software_kind="software engineering", product_typology="web application",
        industry="technology", jurisdiction="PE", project_phase="DESIGN",
        objectives=("deliver maintainable software",),
        constraints=("no production changes",),
        risks=("regression risk",),
        unknowns=("deployment target",),
        authoritative_sources=("scc:project-record",),
    )
    overlay = ContextOverlay(
        agent_id="sdlc.software_engineer",
        priorities=("traceable implementation",),
        mandatory_requirements=("tests for acceptance criteria",),
        exclusions=("no deployment",),
        deliverables=("implementation plan",),
        acceptance_criteria=("all requirements have tests",),
    )
    return intake, context, overlay


def test_preparation_joins_selector_and_prompt_director_without_dispatch():
    intake, context, overlay = inputs()
    task = "Prepare the software engineering implementation plan"
    requested = ("sdlc.software_engineer",)
    decision = AgentDirector().recommend_agents(
        context, task, requested_agents=requested
    )
    overlays = {
        agent_id: ContextOverlay(
            agent_id=agent_id, priorities=("traceable implementation",),
            mandatory_requirements=("tests for acceptance criteria",),
            exclusions=("no deployment",), deliverables=("implementation plan",),
            acceptance_criteria=("all requirements have tests",),
        )
        for agent_id in decision.selected_agents
    }
    result = GovernedAgentPreparation(
        need_analyzer=ReuseExistingNeedAnalyzer()
    ).prepare(
        intake=intake, context=context, task_description=task,
        overlays=overlays, model_profile_ref="scc-model-profile:local-coder",
        policy_ref="scc-policy:PROJECT-001", tools_ref="cayu-toolset:restricted",
        requested_agents=requested,
    )
    assert result.readiness == "PREPARED_PENDING_SCC_APPROVAL"
    assert result.requires_scc_approval is True
    assert len(result.manifests) == len(result.assignments) >= 1
    assert all(item.status == "COMPILED_NOT_APPROVED" for item in result.manifests)
    assert all(item.passed for item in result.prompt_tests)
    assert all(
        assignment.prompt_manifest_id == manifest.manifest_id
        for assignment, manifest in zip(result.assignments, result.manifests)
    )


def test_preparation_rejects_cross_project_intake_context():
    intake, context, overlay = inputs()
    foreign = ProjectContext(
        project_id="OTHER-PROJECT", request_id="REQ-001", domain="software",
        software_kind="software engineering", product_typology="web application",
        industry="technology", jurisdiction="PE", project_phase="DESIGN",
        objectives=("deliver maintainable software",),
    )
    with pytest.raises(AgentPreparationError, match="project_id"):
        GovernedAgentPreparation().prepare(
            intake=intake, context=foreign, task_description="Prepare plan",
            overlays={"sdlc.software_engineer": overlay},
            model_profile_ref="model", policy_ref="policy", tools_ref="tools",
        )


def test_preparation_requires_overlay_for_every_selected_agent():
    intake, context, _ = inputs()
    with pytest.raises(AgentPreparationError, match="overlays"):
        GovernedAgentPreparation().prepare(
            intake=intake, context=context,
            task_description="Prepare the software engineering implementation plan",
            overlays={}, model_profile_ref="model", policy_ref="policy",
            tools_ref="tools", requested_agents=("sdlc.software_engineer",),
        )
