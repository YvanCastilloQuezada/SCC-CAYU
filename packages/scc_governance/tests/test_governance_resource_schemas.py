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
