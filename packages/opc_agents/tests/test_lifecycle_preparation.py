from __future__ import annotations

from dataclasses import asdict
import hashlib
import json

import pytest

from opc_agents.agent_director import (
    AgentDirector, ContextOverlay, ProjectContext,
)
from opc_agents.agent_lifecycle import AgentIntake
from opc_agents.agent_need_assessment import AgentNeedAssessment
from opc_agents.agent_preparation import GovernedAgentPreparation
from opc_agents.lifecycle_preparation import (
    LifecyclePreparationError, LifecyclePreparationInputs,
    build_lifecycle_preparation_adapter, prepare_lifecycle_work,
)


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def approved_prompt_policy(project_id):
    checks = (
        "identity_layer_present", "project_context_present",
        "specialized_directives_present", "task_and_acceptance_present",
        "authority_boundary_present", "untrusted_input_boundary_present",
        "no_permission_escalation", "project_scope_bound", "manifest_digest_valid",
    )
    content = {
        "schema_version": "1.0.0", "policy_id": "prompt-policy-test",
        "project_id": project_id,
        "evaluator_id": "opc.prompt_manifest_validator", "evaluator_version": "1.0.0",
        "checks": [{"check_id": item, "required": True, "parameters": {}} for item in checks],
        "effective_from": "2026-01-01T00:00:00Z", "effective_until": None,
        "provenance": {
            "source_type": "SCC_PROJECT_RECORD", "source_ref": "scc:policy-test",
            "source_version": "1", "author_principal": "human:reviewer",
            "recorded_at": "2026-01-01T00:00:00Z",
        },
    }
    return {
        "resolution": "APPROVED_CURRENT_REVISION_READ_ONLY",
        "project_id": project_id, "resource_type": "prompt_validation_policy_revision",
        "resource_id": "prompt-policy-test", "revision": 1,
        "content_digest": digest(content), "content": content,
        "approval": {"decision_id": "decision-prompt-policy", "decision": "APPROVE",\n                    "project_id": project_id,\n                    "resource_type": "prompt_validation_policy_revision",\n                    "resource_id": "prompt-policy-test", "revision": 1,\n                    "content_digest": digest(content), "expires_at": None},
    }


class AssembledContextFixture:
    def __init__(self, payload):
        self.payload = dict(payload)

    def to_dict(self):
        return dict(self.payload)


class ReuseExistingNeedAnalyzer:
    def assess(self, intake, *, project_definitions=()):
        return AgentNeedAssessment(
            intake.intake_id, intake.project_id, "REUSE_EXISTING",
            ("Existing role is suitable for this integration test.",),
            (), (), (), (), "a" * 64,
        )


class ObservedAgentDirector(AgentDirector):
    def __init__(self):
        super().__init__()
        self.selection_context_digests = []
        self.prompt_context_digests = []

    def recommend_agents(self, context, task_description, requested_agents=()):
        self.selection_context_digests.append(digest(asdict(context)))
        return super().recommend_agents(context, task_description, requested_agents)

    def compile_prompt(self, context, agent_id, overlay, task_description,
                       *, model_profile_ref, policy_ref, tools_ref):
        self.prompt_context_digests.append(digest(asdict(context)))
        return super().compile_prompt(
            context, agent_id, overlay, task_description,
            model_profile_ref=model_profile_ref, policy_ref=policy_ref,
            tools_ref=tools_ref,
        )


def inputs():
    intake = AgentIntake(
        intake_id="REQ-D3-001", project_id="PROJECT-D3-001",
        requested_by="trusted-owner", request_origin="OWNER",
        problem_statement="Need software engineering for a web application",
        expected_outcome="Produce software engineering implementation plan",
        required_knowledge=("software engineering",),
        required_integrations=("web application",),
        data_domains=("project data",),
        constraints=("no production changes",),
        out_of_scope=("no deployment",),
        success_metrics=("all requirements trace to tests",),
    )
    project_context = ProjectContext(
        project_id="PROJECT-D3-001", request_id="REQ-D3-001",
        domain="software", software_kind="software engineering",
        product_typology="web application", industry="technology",
        jurisdiction="PE", project_phase="DESIGN",
        objectives=("deliver maintainable software",),
        constraints=("no production changes",), risks=("regression risk",),
        unknowns=("deployment target",),
        authoritative_sources=("scc:project-record",),
    )
    payload = {
        "schema_version": 1,
        "principal_id": "principal:trusted-owner",
        "request_id": "REQ-D3-001",
        "stage_id": "PREPARACION_ENCARGO",
        "project": {
            "project_id": "PROJECT-D3-001", "name": "D3 test project",
            "description": "Synthetic integration fixture", "status": "ACTIVE",
            "created_at": "2026-12-23T10:00:00+00:00",
        },
        "objective": {
            "objective_id": "OBJ-D3-001", "project_id": "PROJECT-D3-001",
            "title": "Deliver maintainable software",
            "description": "Build a tested implementation plan",
            "status": "ACTIVE", "created_at": "2026-12-23T10:00:00+00:00",
        },
        "plan_revision": {
            "plan_id": "PLAN-D3-001", "objective_id": "OBJ-D3-001",
            "project_id": "PROJECT-D3-001", "revision": 3,
            "status": "PUBLISHED", "created_at": "2026-12-23T10:00:00+00:00",
            "published_at": "2026-12-23T10:05:00+00:00",
            "ordered_task_ids": ["TASK-D3-001"], "waves": [["TASK-D3-001"]],
            "dependency_count": 0,
        },
        "plan_tasks": [{
            "task_id": "TASK-D3-001", "depends_on": [], "priority": "HIGH",
        }],
        "current_task": {
            "task_id": "TASK-D3-001", "project_id": "PROJECT-D3-001",
            "title": "Prepare implementation plan",
            "description": "Produce requirements traceability and test strategy",
            "status": "READY", "priority": "HIGH",
            "created_at": "2026-12-23T10:00:00+00:00",
        },
        "project_memory": [{
            "memory_id": "MEM-D3-001", "project_id": "PROJECT-D3-001",
            "category": "DECISION", "content": "No production deployment in this phase.",
            "source_type": "PROJECT_RECORD", "source_ref": "record:D3-001",
            "source_digest": "b" * 64, "supersedes_memory_id": None,
            "created_at": "2026-12-23T10:00:00+00:00",
        }],
        "copilot_session_id": "SESSION-D3-001",
        "copilot_history": [{"role": "user", "content": "Prepare the implementation plan."}],
    }
    payload["context_digest"] = digest(payload)
    return intake, project_context, AssembledContextFixture(payload)


def test_same_scc_context_digest_reaches_selector_and_prompt_director():
    intake, project_context, assembled = inputs()
    base_task = "Prepare implementation plan: Produce requirements traceability and test strategy"
    requested = ("sdlc.software_engineer",)
    selected = AgentDirector().recommend_agents(
        project_context, base_task, requested_agents=requested
    ).selected_agents
    overlays = {
        agent_id: ContextOverlay(
            agent_id=agent_id,
            priorities=("traceable implementation",),
            mandatory_requirements=("requirements must map to tests",),
            exclusions=("no deployment",),
            deliverables=("implementation plan",),
            acceptance_criteria=("all requirements have tests",),
        )
        for agent_id in selected
    }
    director = ObservedAgentDirector()
    runner = GovernedAgentPreparation(
        need_analyzer=ReuseExistingNeedAnalyzer(), director=director,
    )
    result = prepare_lifecycle_work(
        assembled_context=assembled, intake=intake,
        project_context=project_context, overlays=overlays,
        model_profile_ref="scc-model-profile:local-coder",
        policy_ref="scc-policy:PROJECT-D3-001",
        tools_ref="cayu-toolset:restricted",
        requested_agents=requested, preparation=runner,
    )
    expected_digest = assembled.to_dict()["context_digest"]
    assert result.prepared_work.readiness == "PREPARED_PENDING_SCC_APPROVAL"
    assert director.selection_context_digests
    assert director.prompt_context_digests
    assert set(director.selection_context_digests) == {director.prompt_context_digests[0]}
    assert all(expected_digest in manifest.layers["project_context"]
               for manifest in result.prepared_work.manifests)
    assert all(assignment.context_digest_sha256 == director.prompt_context_digests[0]
               for assignment in result.prepared_work.assignments)
    assert result.evidence.preparation_id.startswith("prep-")
    assert result.evidence.context_digest == expected_digest
    assert result.evidence.plan_revision == 3
    assert result.evidence.task_id == "TASK-D3-001"
    assert result.evidence.requires_scc_approval is True
    assert result.evidence.readiness == "PREPARED_PENDING_SCC_APPROVAL"
    assert len(result.evidence.manifest_digests) == len(result.prepared_work.manifests)
    assert result.evidence.evidence_digest == digest({
        key: value for key, value in asdict(result.evidence).items()
        if key != "evidence_digest"
    })


def test_rejects_tampered_assembled_context_digest():
    intake, project_context, assembled = inputs()
    assembled.payload["current_task"]["title"] = "Tampered task"
    with pytest.raises(LifecyclePreparationError, match="digest mismatch"):
        prepare_lifecycle_work(
            assembled_context=assembled, intake=intake,
            project_context=project_context, overlays={},
            model_profile_ref="model", policy_ref="policy", tools_ref="tools",
        )


def test_rejects_cross_project_or_request_opc_context():
    intake, project_context, assembled = inputs()
    foreign = ProjectContext(
        project_id="OTHER-PROJECT", request_id="REQ-D3-001",
        domain="software", software_kind="software engineering",
        product_typology="web application", industry="technology",
        jurisdiction="PE", project_phase="DESIGN",
        objectives=("deliver maintainable software",),
    )
    with pytest.raises(LifecyclePreparationError, match="project_id"):
        prepare_lifecycle_work(
            assembled_context=assembled, intake=intake,
            project_context=foreign, overlays={},
            model_profile_ref="model", policy_ref="policy", tools_ref="tools",
        )


def test_preparation_is_not_authorization_or_dispatch():
    intake, project_context, assembled = inputs()
    task = "Prepare implementation plan: Produce requirements traceability and test strategy"
    requested = ("sdlc.software_engineer",)
    selected = AgentDirector().recommend_agents(
        project_context, task, requested_agents=requested
    ).selected_agents
    overlays = {
        agent_id: ContextOverlay(
            agent_id=agent_id, priorities=("traceability",),
            mandatory_requirements=("tests",), exclusions=("deployment",),
            deliverables=("plan",), acceptance_criteria=("requirements mapped",),
        ) for agent_id in selected
    }
    result = prepare_lifecycle_work(
        assembled_context=assembled, intake=intake,
        project_context=project_context, overlays=overlays,
        model_profile_ref="model", policy_ref="policy", tools_ref="restricted",
        requested_agents=requested,
        preparation=GovernedAgentPreparation(need_analyzer=ReuseExistingNeedAnalyzer()),
    )
    assert result.evidence.requires_scc_approval is True
    assert result.evidence.readiness == "PREPARED_PENDING_SCC_APPROVAL"
    assert not hasattr(result, "authorization")
    assert not hasattr(result, "cayu_task_id")



def test_agent_preparation_is_restricted_to_the_preparation_lifecycle_stage():
    intake, project_context, assembled = inputs()
    payload = assembled.to_dict()
    payload["stage_id"] = "EJECUCION"
    payload.pop("context_digest")
    payload["context_digest"] = digest(payload)
    invalid_stage_context = AssembledContextFixture(payload)
    with pytest.raises(LifecyclePreparationError, match="PREPARACION_ENCARGO"):
        prepare_lifecycle_work(
            assembled_context=invalid_stage_context, intake=intake,
            project_context=project_context, overlays={},
            model_profile_ref="model", policy_ref="policy", tools_ref="tools",
        )



def test_rejects_oversized_lifecycle_context_without_truncating_evidence():
    intake, project_context, assembled = inputs()
    payload = assembled.to_dict()
    payload["copilot_history"] = [{"role": "user", "content": "x" * 70000}]
    payload.pop("context_digest")
    payload["context_digest"] = digest(payload)
    oversized = AssembledContextFixture(payload)
    with pytest.raises(LifecyclePreparationError, match="64 KiB"):
        prepare_lifecycle_work(
            assembled_context=oversized, intake=intake,
            project_context=project_context, overlays={},
            model_profile_ref="model", policy_ref="policy", tools_ref="tools",
        )



def test_trusted_adapter_factory_uses_server_inputs_and_existing_opc_preparation():
    intake, project_context, assembled = inputs()
    task = "Prepare implementation plan: Produce requirements traceability and test strategy"
    requested = ("sdlc.software_engineer",)
    selected = AgentDirector().recommend_agents(
        project_context, task, requested_agents=requested
    ).selected_agents
    overlays = {
        agent_id: ContextOverlay(
            agent_id=agent_id,
            priorities=("traceable implementation",),
            mandatory_requirements=("requirements map to tests",),
            exclusions=("no deployment",),
            deliverables=("implementation plan",),
            acceptance_criteria=("all requirements have tests",),
        )
        for agent_id in selected
    }
    provider_calls = []

    def trusted_provider(received_context):
        provider_calls.append(received_context.to_dict()["context_digest"])
        return LifecyclePreparationInputs(
            intake=intake,
            project_context=project_context,
            overlays=overlays,
            model_profile_ref="model-profile:trusted",
            policy_ref="policy:trusted",
            tools_ref="tools:restricted",
            requested_agents=requested,
            approved_prompt_policy=approved_prompt_policy(project_context.project_id),
        )

    adapter = build_lifecycle_preparation_adapter(
        trusted_provider,
        preparation=GovernedAgentPreparation(
            need_analyzer=ReuseExistingNeedAnalyzer()
        ),
    )
    result = adapter(assembled)
    assert provider_calls == [assembled.to_dict()["context_digest"]]
    assert result.evidence.readiness == "PREPARED_PENDING_SCC_APPROVAL"
    assert result.evidence.requires_scc_approval is True
    assert result.evidence.context_digest == assembled.to_dict()["context_digest"]
    assert len(result.prepared_work.prompt_validation_results) == len(result.prepared_work.manifests)
    assert all(item.passed for item in result.prepared_work.prompt_validation_results)


def test_trusted_adapter_factory_rejects_untyped_provider_output():
    _, _, assembled = inputs()
    adapter = build_lifecycle_preparation_adapter(lambda _context: {"project_id": "untrusted"})
    with pytest.raises(LifecyclePreparationError, match="LifecyclePreparationInputs"):
        adapter(assembled)
