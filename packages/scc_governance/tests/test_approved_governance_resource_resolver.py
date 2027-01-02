from __future__ import annotations

import pytest

from scc_core.approved_governance_resource_resolver import ApprovedGovernanceResourceResolver
from scc_core.errors import AuthorizationError, ValidationError
from scc_core.governance_decision_service import build_governance_decision_service
from scc_core.identity import AuthenticatedPrincipal
from scc_core.store import SQLiteStore


def _source():
    return {
        "source_type": "SCC_PROJECT_RECORD",
        "source_ref": "scc:project:source-1",
        "source_version": "1",
        "author_principal": "human:reviewer-1",
        "recorded_at": "2026-12-28T00:00:00Z",
    }


def _profile(project_id):
    fields = ("domain", "software_kind", "product_typology", "industry",
              "jurisdiction", "project_phase", "objectives", "user_groups",
              "scale", "criticality", "constraints", "risks", "assumptions")
    return {
        "schema_version": "1.0.0", "profile_id": "profile-1",
        "project_id": project_id, "domain": "urbanism",
        "software_kind": "planning", "product_typology": "urban-plan",
        "industry": "built-environment", "jurisdiction": "PE",
        "project_phase": "design", "objectives": ["objective-1"],
        "user_groups": [], "scale": "district", "criticality": "NORMAL",
        "constraints": [], "risks": [], "assumptions": [], "unknowns": [],
        "provenance": {field: _source() for field in fields},
    }


def _approved(tmp_path, *, source_resolver=None):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    project = store.create_project("Approved profile")
    resources, decisions = build_governance_decision_service(
        store, authorization_resolver=lambda *args: "policy:test:approved",
    )
    revision = resources.create_revision(
        project_id=project.project_id, resource_type="project_profile_revision",
        resource_id="profile-1", content=_profile(project.project_id),
    )
    decisions.record(AuthenticatedPrincipal(
        "human:reviewer", frozenset(), "test-issuer"
    ), {
        "request_id": "approve-profile-1", "project_id": project.project_id,
        "resource_type": "project_profile_revision", "resource_id": "profile-1",
        "revision": revision["revision"], "content_digest": revision["content_digest"],
        "decision": "APPROVE", "reason": "Reviewed", "expires_at": None,
        "revokes_decision_id": None,
    })
    resolver = ApprovedGovernanceResourceResolver(
        store, resources,
        source_resolver=source_resolver or (
            lambda source_type, source_ref, source_version: {
                "source_type": source_type, "source_ref": source_ref,
                "source_version": source_version,
                "author_principal": "human:reviewer-1",
                "recorded_at": "2026-12-28T00:00:00Z",
            }
        ),
    )
    return project, resources, revision, resolver


def test_resolver_returns_only_current_approved_validated_revision(tmp_path):
    project, _, revision, resolver = _approved(tmp_path)
    result = resolver.resolve(
        project_id=project.project_id, resource_type="project_profile_revision",
        resource_id="profile-1",
    )
    assert result["revision"] == revision["revision"]
    assert result["content_digest"] == revision["content_digest"]
    assert result["approval"]["decision"] == "APPROVE"
    assert result["resolution"] == "APPROVED_CURRENT_REVISION_READ_ONLY"


def test_resolver_rejects_missing_approval(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    project = store.create_project("Unapproved profile")
    resources, _ = build_governance_decision_service(
        store, authorization_resolver=lambda *args: "policy:test",
    )
    resources.create_revision(
        project_id=project.project_id, resource_type="project_profile_revision",
        resource_id="profile-1", content=_profile(project.project_id),
    )
    resolver = ApprovedGovernanceResourceResolver(
        store, resources, source_resolver=lambda source_type, source_ref, source_version: {
            "source_type": source_type, "source_ref": source_ref,
            "source_version": source_version, "author_principal": "human:reviewer-1",
            "recorded_at": "2026-12-28T00:00:00Z",
        },
    )
    with pytest.raises(AuthorizationError, match="no live approval"):
        resolver.resolve(
            project_id=project.project_id, resource_type="project_profile_revision",
            resource_id="profile-1",
        )


def test_resolver_rejects_superseded_revision(tmp_path):
    project, resources, first, resolver = _approved(tmp_path)
    resources.create_revision(
        project_id=project.project_id, resource_type="project_profile_revision",
        resource_id="profile-1",
        content={**_profile(project.project_id), "scale": "city"},
    )
    with pytest.raises(AuthorizationError, match="no longer current"):
        resolver.resolve(
            project_id=project.project_id, resource_type="project_profile_revision",
            resource_id="profile-1", revision=first["revision"],
        )


def test_resolver_rejects_unresolvable_provenance(tmp_path):
    project, _, _, resolver = _approved(
        tmp_path, source_resolver=lambda *args: None,
    )
    with pytest.raises(ValidationError, match="cannot be resolved"):
        resolver.resolve(
            project_id=project.project_id, resource_type="project_profile_revision",
            resource_id="profile-1",
        )


def test_resolver_rejects_source_digest_mismatch(tmp_path):
    project, resources, _, _ = _approved(tmp_path)
    content = _profile(project.project_id)
    content["provenance"]["jurisdiction"]["source_digest"] = "a" * 64
    resources.create_revision(
        project_id=project.project_id, resource_type="project_profile_revision",
        resource_id="profile-1", content=content,
    )
    # The new revision is intentionally not approved; approval is checked after provenance.
    resolver = ApprovedGovernanceResourceResolver(
        SQLiteStore(tmp_path / "scc.sqlite3"), resources,
        source_resolver=lambda *args: {
            "source_type": args[0], "source_ref": args[1],
            "source_version": args[2], "author_principal": "human:reviewer-1",
            "recorded_at": "2026-12-28T00:00:00Z", "source_digest": "b" * 64,
        },
    )
    with pytest.raises(ValidationError, match="digest mismatch"):
        resolver.resolve(
            project_id=project.project_id, resource_type="project_profile_revision",
            resource_id="profile-1",
        )
