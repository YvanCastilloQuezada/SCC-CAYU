from __future__ import annotations

import sqlite3

import pytest

from scc_core.errors import NotFoundError, ValidationError
from scc_core.governance_resources import GovernanceResourceStore
from scc_core.store import SQLiteStore


def setup_store(tmp_path):
    canonical = SQLiteStore(tmp_path / "scc.sqlite3")
    project = canonical.create_project("Governance resource test")
    return canonical, project, GovernanceResourceStore(canonical)


def test_revision_registry_uses_existing_scc_database_and_returns_exact_binding(tmp_path):
    canonical, project, resources = setup_store(tmp_path)
    result = resources.create_revision(
        project_id=project.project_id,
        resource_type="project_profile_revision",
        resource_id="profile-main",
        content={"domain": "urbanism", "unknowns": ["jurisdiction"]},
    )
    assert resources.database == canonical.database
    assert result["revision"] == 1
    assert result["content_digest"] == SQLiteStore.digest_payload(result["content"])
    assert resources.resolve_current(
        project.project_id, "project_profile_revision", "profile-main"
    )["content_digest"] == result["content_digest"]


def test_new_content_creates_new_revision_and_does_not_rewrite_previous(tmp_path):
    _, project, resources = setup_store(tmp_path)
    first = resources.create_revision(
        project_id=project.project_id, resource_type="preparation_bundle_revision",
        resource_id="bundle-main",
        content={"agents": ["agent-a"], "model_profile_ref": "model:v1"},
    )
    second = resources.create_revision(
        project_id=project.project_id, resource_type="preparation_bundle_revision",
        resource_id="bundle-main",
        content={"agents": ["agent-a", "agent-b"], "model_profile_ref": "model:v2"},
    )
    assert (first["revision"], second["revision"]) == (1, 2)
    assert resources.get_revision(
        project_id=project.project_id, resource_type="preparation_bundle_revision",
        resource_id="bundle-main", revision=1,
    )["content_digest"] == first["content_digest"]
    assert resources.resolve_current(
        project.project_id, "preparation_bundle_revision", "bundle-main"
    )["content_digest"] == second["content_digest"]


def test_revision_sequences_are_isolated_by_project_and_resource_type(tmp_path):
    canonical, first_project, resources = setup_store(tmp_path)
    second_project = canonical.create_project("Second project")
    first = resources.create_revision(
        project_id=first_project.project_id, resource_type="project_profile_revision",
        resource_id="shared-id", content={"classification": "A"},
    )
    second = resources.create_revision(
        project_id=second_project.project_id, resource_type="project_profile_revision",
        resource_id="shared-id", content={"classification": "B"},
    )
    bundle = resources.create_revision(
        project_id=first_project.project_id, resource_type="preparation_bundle_revision",
        resource_id="shared-id", content={"classification": "C"},
    )
    assert first["revision"] == second["revision"] == bundle["revision"] == 1
    assert first["content_digest"] != second["content_digest"]


def test_unknown_project_and_resource_type_fail_closed(tmp_path):
    _, project, resources = setup_store(tmp_path)
    with pytest.raises(NotFoundError):
        resources.create_revision(
            project_id="missing-project", resource_type="project_profile_revision",
            resource_id="profile", content={"x": 1},
        )
    with pytest.raises(ValidationError):
        resources.create_revision(
            project_id=project.project_id, resource_type="execution_authorization",
            resource_id="resource", content={"x": 1},
        )


def test_non_json_and_oversized_content_are_rejected(tmp_path):
    _, project, resources = setup_store(tmp_path)
    with pytest.raises(ValidationError):
        resources.create_revision(
            project_id=project.project_id, resource_type="project_profile_revision",
            resource_id="profile", content={"not_json": object()},
        )
    with pytest.raises(ValidationError):
        resources.create_revision(
            project_id=project.project_id, resource_type="project_profile_revision",
            resource_id="profile", content={"large": "x" * (1024 * 1024)},
        )


def test_database_triggers_reject_update_and_delete(tmp_path):
    canonical, project, resources = setup_store(tmp_path)
    resources.create_revision(
        project_id=project.project_id, resource_type="project_profile_revision",
        resource_id="profile", content={"domain": "architecture"},
    )
    with sqlite3.connect(canonical.database) as db:
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            db.execute(
                "UPDATE governance_resource_revisions SET content_json='{}' WHERE project_id=?",
                (project.project_id,),
            )
        with pytest.raises(sqlite3.IntegrityError, match="cannot be deleted"):
            db.execute(
                "DELETE FROM governance_resource_revisions WHERE project_id=?",
                (project.project_id,),
            )


def test_resolver_is_compatible_with_governance_decision_service(tmp_path):
    _, project, resources = setup_store(tmp_path)
    resources.create_revision(
        project_id=project.project_id, resource_type="project_profile_revision",
        resource_id="profile", content={"domain": "architecture"},
    )
    binding = resources.resolve_current(
        project.project_id, "project_profile_revision", "profile"
    )
    assert binding["project_id"] == project.project_id
    assert binding["resource_type"] == "project_profile_revision"
    assert binding["resource_id"] == "profile"
    assert binding["revision"] == 1
    assert len(binding["content_digest"]) == 64
