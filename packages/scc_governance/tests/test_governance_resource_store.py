from __future__ import annotations

import json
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

def test_resource_registry_rejects_in_memory_database(tmp_path):
    canonical = SQLiteStore(":memory:")
    with pytest.raises(ValueError, match="file-backed"):
        GovernanceResourceStore(canonical)


def test_revision_write_records_correlated_audit_event(tmp_path):
    canonical, project, resources = setup_store(tmp_path)
    revision = resources.create_revision(
        project_id=project.project_id,
        resource_type="project_profile_revision",
        resource_id="profile-audit",
        content={"domain": "architecture"},
    )
    with sqlite3.connect(canonical.database) as db:
        row = db.execute(
            """SELECT event_id, aggregate_type, aggregate_id, event_type, payload_json
               FROM audit_events WHERE event_id=?""",
            (revision["event_id"],),
        ).fetchone()
    assert row is not None
    assert row[0] == revision["event_id"]
    assert row[1] == "governance_resource"
    assert row[2] == json.dumps([project.project_id, "project_profile_revision", "profile-audit"], ensure_ascii=False, separators=(",", ":"))
    assert row[3] == "governance.resource_revision.created"
    payload = json.loads(row[4])
    assert payload == {
        "project_id": project.project_id,
        "resource_type": "project_profile_revision",
        "resource_id": "profile-audit",
        "revision": 1,
        "content_digest": revision["content_digest"],
    }


def test_readback_detects_persisted_revision_digest_tampering(tmp_path):
    canonical, project, resources = setup_store(tmp_path)
    revision = resources.create_revision(
        project_id=project.project_id,
        resource_type="project_profile_revision",
        resource_id="profile-tamper",
        content={"domain": "architecture"},
    )
    with sqlite3.connect(canonical.database) as db:
        db.execute("DROP TRIGGER governance_resource_no_update")
        db.execute(
            """UPDATE governance_resource_revisions
               SET content_digest=? WHERE project_id=? AND resource_id=?""",
            ("0" * 64, project.project_id, "profile-tamper"),
        )
    with pytest.raises(ValidationError, match="digest is invalid"):
        resources.get_revision(
            project_id=project.project_id,
            resource_type="project_profile_revision",
            resource_id="profile-tamper",
            revision=revision["revision"],
        )


def test_prompt_validation_policy_uses_same_immutable_revision_registry(tmp_path):
    canonical, project, resources = setup_store(tmp_path)
    result = resources.create_revision(
        project_id=project.project_id,
        resource_type="prompt_validation_policy_revision",
        resource_id="prompt-policy-main",
        content={
            "schema_version": "1.0.0", "policy_id": "policy-main",
            "project_id": project.project_id,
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
            "provenance": {
                "source_type": "SCC_PROJECT_RECORD",
                "source_ref": "scc:prompt-policy-source",
                "source_version": "1",
                "author_principal": "human:reviewer",
                "recorded_at": "2026-12-28T00:00:00Z",
            },
        },
    )
    assert result["revision"] == 1
    assert resources.resolve_current(
        project.project_id, "prompt_validation_policy_revision", "prompt-policy-main"
    )["content_digest"] == result["content_digest"]
    assert resources.validate_revision(
        project_id=project.project_id,
        resource_type="prompt_validation_policy_revision",
        resource_id="prompt-policy-main",
        revision=1,
    )["content"]["policy_id"] == "policy-main"


def test_prompt_policy_revision_type_is_isolated_from_other_resource_types(tmp_path):
    _, project, resources = setup_store(tmp_path)
    policy = resources.create_revision(
        project_id=project.project_id,
        resource_type="prompt_validation_policy_revision",
        resource_id="same-id",
        content={"kind": "policy"},
    )
    profile = resources.create_revision(
        project_id=project.project_id,
        resource_type="project_profile_revision",
        resource_id="same-id",
        content={"kind": "profile"},
    )
    assert policy["revision"] == profile["revision"] == 1
