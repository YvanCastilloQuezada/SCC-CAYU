from __future__ import annotations

import pytest

from scc_core.errors import ValidationError
from scc_core.governance_resource_schemas import (
    validate_governance_resource,
    validate_preparation_bundle,
    validate_project_profile,
)


def provenance():
    return {
        "source_type": "SCC_PROJECT_RECORD",
        "source_ref": "scc:project:source-1",
        "source_version": "1",
        "author_principal": "human:reviewer-1",
        "recorded_at": "2026-12-28T00:00:00Z",
    }


def profile(project_id="p-1"):
    fields = ("domain", "software_kind", "product_typology", "industry",
              "jurisdiction", "project_phase", "objectives", "user_groups",
              "scale", "criticality", "constraints", "risks", "assumptions")
    return {
        "schema_version": "1.0.0", "profile_id": "profile-1",
        "project_id": project_id, "domain": "urbanism",
        "software_kind": "planning", "product_typology": "urban-plan",
        "industry": "built-environment", "jurisdiction": "PE",
        "project_phase": "design", "objectives": ["objective-1"],
        "user_groups": [], "scale": "district",
        "criticality": "NORMAL", "constraints": [], "risks": [],
        "assumptions": [], "unknowns": [],
        "provenance": {field: provenance() for field in fields},
    }


def bundle(project_id="p-1"):
    return {
        "schema_version": "1.0.0", "bundle_id": "bundle-1",
        "project_id": project_id, "model_profile_ref": "model:approved:v1",
        "policy_ref": "policy:approved:v1", "tools_ref": "tools:approved:v1",
        "prompt_validation_policy_ref": "prompt-tests:v1",
        "effective_from": "2026-12-28T00:00:00Z",
        "agents": [{
            "agent_id": "urban-planner", "catalog_version": "1.2.0",
            "overlay_version": "1.0.0", "priorities": ["accessibility"],
            "mandatory_requirements": [], "exclusions": [],
            "deliverables": ["diagnostic"], "acceptance_criteria": ["evidence-backed"],
            "source_refs": ["scc:objective:objective-1"],
            "source_provenance": {
                field: provenance() for field in (
                    "priorities", "mandatory_requirements", "exclusions",
                    "deliverables", "acceptance_criteria"
                )
            },
        }],
    }


def test_project_profile_strict_schema_and_field_provenance():
    result = validate_project_profile(profile(), project_id="p-1")
    assert result["profile_id"] == "profile-1"


def test_project_profile_rejects_missing_provenance():
    value = profile()
    del value["provenance"]["jurisdiction"]
    with pytest.raises(ValidationError, match="cover every"):
        validate_project_profile(value, project_id="p-1")


def test_project_profile_rejects_cross_project_scope():
    with pytest.raises(ValidationError, match="scope mismatch"):
        validate_project_profile(profile(), project_id="p-2")


def test_project_profile_rejects_unknown_fields():
    value = profile()
    value["approved"] = True
    with pytest.raises(ValidationError, match="unsupported fields"):
        validate_project_profile(value, project_id="p-1")


def test_preparation_bundle_validates_agent_overlay_and_provenance():
    result = validate_preparation_bundle(bundle(), project_id="p-1")
    assert result["agents"][0]["agent_id"] == "urban-planner"


def test_preparation_bundle_rejects_duplicate_agents():
    value = bundle()
    value["agents"].append(value["agents"][0])
    with pytest.raises(ValidationError, match="must be unique"):
        validate_preparation_bundle(value, project_id="p-1")


def test_preparation_bundle_rejects_incomplete_overlay():
    value = bundle()
    value["agents"][0]["acceptance_criteria"] = []
    with pytest.raises(ValidationError, match="must not be empty"):
        validate_preparation_bundle(value, project_id="p-1")


def test_preparation_bundle_rejects_missing_provenance():
    value = bundle()
    del value["agents"][0]["source_provenance"]["deliverables"]
    with pytest.raises(ValidationError, match="cover every"):
        validate_preparation_bundle(value, project_id="p-1")


def test_dispatchable_resource_type_is_not_accepted_by_domain_validator():
    with pytest.raises(ValidationError, match="unsupported"):
        validate_governance_resource("execution_authorization", {}, project_id="p-1")


def prompt_policy(project_id="p-1"):
    return {
        "schema_version": "1.0.0",
        "policy_id": "prompt-policy-1",
        "project_id": project_id,
        "evaluator_id": "opc.prompt_manifest_validator",
        "evaluator_version": "1.0.0",
        "checks": [
            {"check_id": check_id, "required": True, "parameters": {}}
            for check_id in (
                "identity_layer_present", "project_context_present",
                "specialized_directives_present", "task_and_acceptance_present",
                "authority_boundary_present", "untrusted_input_boundary_present",
                "no_permission_escalation", "project_scope_bound",
                "manifest_digest_valid",
            )
        ],
        "effective_from": "2026-12-28T00:00:00Z",
        "effective_until": None,
        "provenance": provenance(),
    }


def test_prompt_validation_policy_accepts_closed_v1_contract():
    from scc_core.governance_resource_schemas import validate_prompt_validation_policy

    result = validate_prompt_validation_policy(prompt_policy(), project_id="p-1")
    assert result["evaluator_id"] == "opc.prompt_manifest_validator"
    assert len(result["checks"]) == 9


@pytest.mark.parametrize("mutation,match", [
    (lambda p: p.update({"unexpected": True}), "unsupported fields"),
    (lambda p: p.update({"project_id": "p-2"}), "scope mismatch"),
    (lambda p: p.update({"evaluator_id": "arbitrary.python"}), "unsupported"),
    (lambda p: p.update({"evaluator_version": "latest"}), "semantic version"),
    (lambda p: p.update({"effective_from": "2026-12-28T00:00:00"}), "timezone"),
    (lambda p: p.update({"effective_until": "2026-12-27T00:00:00Z"}), "later than"),
    (lambda p: p.update({"checks": []}), "non-empty"),
    (lambda p: p["checks"][0].update({"required": False}), "must be required"),
    (lambda p: p["checks"][0].update({"parameters": {"expression": "1+1"}}), "must be empty"),
    (lambda p: p["checks"][0].update({"check_id": "execute_arbitrary_code"}), "unsupported"),
    (lambda p: p["checks"].append(p["checks"][0]), "must be unique"),
    (lambda p: p["provenance"].update({"source_digest": "not-a-digest"}), "SHA-256"),
])
def test_prompt_validation_policy_rejects_invalid_contract(mutation, match):
    from scc_core.governance_resource_schemas import validate_prompt_validation_policy

    value = prompt_policy()
    mutation(value)
    with pytest.raises(ValidationError, match=match):
        validate_prompt_validation_policy(value, project_id="p-1")


def test_governance_resource_dispatch_accepts_prompt_policy_type():
    value = prompt_policy()
    result = validate_governance_resource(
        "prompt_validation_policy_revision", value, project_id="p-1"
    )
    assert result["policy_id"] == "prompt-policy-1"
