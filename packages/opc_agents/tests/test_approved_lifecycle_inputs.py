from __future__ import annotations

from types import SimpleNamespace

import pytest

from scc_core.approved_governance_resource_resolver import ApprovedGovernanceResourceResolver
from opc_agents.agent_director import AgentDirector
from opc_agents.agent_lifecycle import AgentIntake
from opc_agents.approved_lifecycle_inputs import build_approved_lifecycle_input_provider
from opc_agents.lifecycle_preparation import LifecyclePreparationError


PROJECT = "project-01"
REQUEST = "request-01"


def _profile():
    return {
        "domain": "architecture", "software_kind": "planning",
        "product_typology": "urban-plan", "industry": "built-environment",
        "jurisdiction": "PE", "project_phase": "definition",
        "objectives": ["improve public space"], "user_groups": [],
        "scale": "district", "criticality": "NORMAL", "constraints": [],
        "risks": [], "assumptions": [], "unknowns": [],
        "provenance": {
            "domain": {"source_ref": "scc:profile:domain"},
            "software_kind": {"source_ref": "scc:profile:kind"},
        },
    }


def _bundle(catalog_version="1.0.0"):
    return {
        "effective_from": "2026-01-01T00:00:00Z",
        "effective_until": None,
        "agents": [{
            "agent_id": "domain.architecture_bim",
            "catalog_version": catalog_version,
            "overlay_version": "1.0.0",
            "priorities": ["BIM coordination"],
            "mandatory_requirements": [],
            "exclusions": [],
            "deliverables": ["coordination report"],
            "acceptance_criteria": ["clashes reviewed"],
            "source_refs": ["scc:overlay:1"],
        }],
        "model_profile_ref": "model:approved:v1",
        "policy_ref": "policy:approved:v1",
        "tools_ref": "tools:approved:v1",
    }


def _provider(bundle=None, capability_resolver=None):
    resolver = object.__new__(ApprovedGovernanceResourceResolver)

    def resolve(*, project_id, resource_type, resource_id):
        assert project_id == PROJECT
        if resource_type == "project_profile_revision":
            return {"content": _profile()}
        if resource_type == "preparation_bundle_revision":
            return {"content": bundle or _bundle()}
        assert resource_type == "prompt_validation_policy_revision"
        return {
            "project_id": PROJECT, "resource_type": resource_type,
            "resource_id": resource_id, "revision": 2,
            "content_digest": "c" * 64, "content": {"policy_id": "policy-1"},
            "approval": {"decision_id": "decision-policy-1", "decision": "APPROVE",\n                        "project_id": PROJECT, "resource_type": resource_type,\n                        "resource_id": resource_id, "revision": 2,\n                        "content_digest": "c" * 64, "expires_at": None},
            "resolution": "APPROVED_CURRENT_REVISION_READ_ONLY",
        }

    resolver.resolve = resolve
    intake = AgentIntake(
        intake_id=REQUEST, project_id=PROJECT, requested_by="owner:1",
        request_origin="OWNER", problem_statement="Need an urban plan",
        expected_outcome="Approved planning brief", required_knowledge=(),
        required_integrations=(), data_domains=("urbanism",), constraints=(),
        out_of_scope=(), success_metrics=("approved brief",),
    )
    return build_approved_lifecycle_input_provider(
        resolver=resolver, profile_resource_id="profile-1",
        bundle_resource_id="bundle-1",
        prompt_validation_policy_resource_id="prompt-policy-1",
        intake_resolver=lambda payload: intake,
        capability_resolver=capability_resolver or (
            lambda kind, ref, project_id: {
                "ref": ref, "project_id": project_id, "version": "1.0.0",
                "status": "APPROVED", "approval_ref": f"scc:approval:{kind}:1",
                "content_digest": "a" * 64,
            }
        ),
        director=AgentDirector(),
    )


def _context():
    return SimpleNamespace(to_dict=lambda: {
        "project": {"project_id": PROJECT}, "request_id": REQUEST,
    })


def test_provider_builds_typed_inputs_from_approved_resources():
    inputs = _provider()(_context())
    assert inputs.intake.project_id == PROJECT
    assert inputs.project_context.project_id == PROJECT
    assert inputs.project_context.request_id == REQUEST
    assert inputs.project_context.domain == "architecture"
    assert tuple(inputs.overlays) == ("domain.architecture_bim",)
    assert inputs.model_profile_ref == "model:approved:v1"
    assert inputs.policy_ref == "policy:approved:v1"
    assert inputs.tools_ref == "tools:approved:v1"
    assert inputs.approved_prompt_policy["resource_id"] == "prompt-policy-1"
    assert inputs.approved_prompt_policy["approval"]["decision_id"] == "decision-policy-1"


def test_provider_rejects_catalog_version_mismatch():
    provider = _provider(bundle=_bundle("9.9.9"))
    with pytest.raises(LifecyclePreparationError, match="catalog_version"):
        provider(_context())


def test_provider_rejects_agent_absent_from_catalog():
    bundle = _bundle()
    bundle["agents"][0]["agent_id"] = "domain.not_registered"
    provider = _provider(bundle=bundle)
    with pytest.raises(LifecyclePreparationError, match="absent from installed OPC catalog"):
        provider(_context())


def test_provider_rejects_unresolved_or_unapproved_model_policy_or_tools():
    provider = _provider(capability_resolver=lambda kind, ref, project_id: None)
    with pytest.raises(LifecyclePreparationError, match="cannot be resolved"):
        provider(_context())


def test_provider_rejects_capability_from_another_project():
    provider = _provider(capability_resolver=lambda kind, ref, project_id: {
        "ref": ref, "project_id": "other-project", "version": "1.0.0",
        "status": "APPROVED", "approval_ref": "scc:approval:1",
        "content_digest": "a" * 64,
    })
    with pytest.raises(LifecyclePreparationError, match="scope or identity mismatch"):
        provider(_context())


def test_provider_rejects_capability_without_exact_approval_binding():
    provider = _provider(capability_resolver=lambda kind, ref, project_id: {
        "ref": ref, "project_id": project_id, "version": "1.0.0",
        "status": "APPROVED", "content_digest": "a" * 64,
    })
    with pytest.raises(LifecyclePreparationError, match="approval_ref"):
        provider(_context())


def test_provider_rejects_intake_outside_exact_project_request():
    provider = _provider()
    context = SimpleNamespace(to_dict=lambda: {
        "project": {"project_id": PROJECT}, "request_id": "other-request",
    })
    with pytest.raises(LifecyclePreparationError, match="does not match"):
        provider(context)
