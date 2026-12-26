from __future__ import annotations

import sqlite3

import pytest

from scc_core.errors import ConflictError, NotFoundError, ValidationError
from scc_core.project_director import ProjectDirectorStore
from scc_core.store import SQLiteStore


def setup_store(tmp_path):
    database = tmp_path / "scc.sqlite3"
    core = SQLiteStore(database)
    project = core.create_project("Baseline project")
    other = core.create_project("Other project")
    return database, project, other, ProjectDirectorStore(database)


def test_baseline_revision_requires_explicit_approval_and_is_project_scoped(tmp_path):
    _, project, other, director = setup_store(tmp_path)
    draft = director.create_baseline_revision(
        project_id=project.project_id,
        content={"goal": "Deliver governed work"},
        created_by="project-owner",
    )
    assert draft.status == "DRAFT"
    assert draft.content_digest
    with pytest.raises(NotFoundError):
        director.get_approved_baseline(
            project_id=project.project_id, baseline_id=draft.baseline_id,
        )
    with pytest.raises(NotFoundError):
        director.approve_baseline_revision(
            project_id=other.project_id,
            baseline_id=draft.baseline_id,
            approved_by="other-owner",
        )


def test_approval_records_principal_and_is_idempotent_for_same_approver(tmp_path):
    _, project, _, director = setup_store(tmp_path)
    draft = director.create_baseline_revision(
        project_id=project.project_id,
        content={"goal": "Traceable delivery"},
        created_by="author",
    )
    approved = director.approve_baseline_revision(
        project_id=project.project_id,
        baseline_id=draft.baseline_id,
        approved_by="owner",
    )
    replay = director.approve_baseline_revision(
        project_id=project.project_id,
        baseline_id=draft.baseline_id,
        approved_by="owner",
    )
    assert approved.status == "APPROVED"
    assert approved.approval_ref
    assert approved.approved_by == "owner"
    assert approved.approved_at
    assert replay == approved
    with pytest.raises(ConflictError):
        director.approve_baseline_revision(
            project_id=project.project_id,
            baseline_id=draft.baseline_id,
            approved_by="different-owner",
        )


def test_approved_baseline_is_immutable_at_database_level(tmp_path):
    database, project, _, director = setup_store(tmp_path)
    draft = director.create_baseline_revision(
        project_id=project.project_id,
        content={"goal": "Immutable baseline"},
        created_by="author",
    )
    approved = director.approve_baseline_revision(
        project_id=project.project_id,
        baseline_id=draft.baseline_id,
        approved_by="owner",
    )
    with sqlite3.connect(database) as conn:
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            conn.execute(
                "UPDATE project_baseline_revisions SET content_json=? WHERE baseline_id=?",
                ('{"goal":"tampered"}', approved.baseline_id),
            )
        with pytest.raises(sqlite3.IntegrityError, match="cannot be deleted"):
            conn.execute(
                "DELETE FROM project_baseline_revisions WHERE baseline_id=?",
                (approved.baseline_id,),
            )


def test_baseline_content_must_be_finite_json_data(tmp_path):
    _, project, _, director = setup_store(tmp_path)
    with pytest.raises(ValidationError):
        director.create_baseline_revision(
            project_id=project.project_id,
            content={"invalid": float("nan")},
            created_by="author",
        )
