from __future__ import annotations

import sqlite3
from dataclasses import replace

import pytest

from opc_agents.project_intake import (
    IntakeStatus,
    ProjectKind,
    build_project_intake,
)
from opc_agents.project_intake_store import (
    ProjectIntakeStoreError,
    SQLiteProjectIntakeStore,
)


def _new_intake():
    return build_project_intake({
        "project_id": "project-route-a-001",
        "request_id": "request-route-a-001",
        "project_kind": "NEW",
        "description": "Build a new public service with measurable acceptance criteria",
    })


def test_route_a_intake_survives_store_reopen(tmp_path):
    database = tmp_path / "scc.sqlite3"
    intake = _new_intake()

    store = SQLiteProjectIntakeStore(database)
    assert store.put("intake-route-a-001", intake) == "intake-route-a-001"

    reopened = SQLiteProjectIntakeStore(database)
    persisted = reopened.get("intake-route-a-001")

    assert persisted == intake
    assert persisted.project_kind is ProjectKind.NEW
    assert persisted.status is IntakeStatus.ROUTE_SELECTED
    assert persisted.lifecycle_route == "A"
    assert len(persisted.lifecycle_phases) == 12


def test_route_a_intake_put_is_idempotent_for_identical_content(tmp_path):
    store = SQLiteProjectIntakeStore(tmp_path / "scc.sqlite3")
    intake = _new_intake()

    assert store.put("intake-1", intake) == "intake-1"
    assert store.put("intake-1", intake) == "intake-1"
    assert store.get_by_scope(
        project_id="project-route-a-001",
        request_id="request-route-a-001",
    ) == intake


def test_route_a_intake_rejects_rebinding_scope_to_different_content(tmp_path):
    store = SQLiteProjectIntakeStore(tmp_path / "scc.sqlite3")
    intake = _new_intake()
    store.put("intake-1", intake)
    changed = build_project_intake({
        "project_id": "project-route-a-001",
        "request_id": "request-route-a-001",
        "project_kind": "NEW",
        "description": "A different request body must not overwrite the original",
    })

    with pytest.raises(ProjectIntakeStoreError, match="already bound"):
        store.put("intake-1", changed)


def test_route_a_intake_records_are_append_only(tmp_path):
    database = tmp_path / "scc.sqlite3"
    SQLiteProjectIntakeStore(database).put("intake-1", _new_intake())

    with sqlite3.connect(database) as db:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute(
                "UPDATE scc_project_intakes SET lifecycle_route='B' WHERE intake_id='intake-1'"
            )


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"project_id": None}, "project_id is required"),
        ({"status": "ROUTE_SELECTED"}, "status must be an IntakeStatus"),
        ({"lifecycle_route": "A", "status": IntakeStatus.CLARIFICATION_REQUIRED},
         "intake requiring clarification must remain UNDECIDED"),
        ({"initial_stage": True}, "initial_stage must be a positive integer"),
    ],
)
def test_route_a_intake_store_rejects_malformed_domain_objects(tmp_path, changes, message):
    store = SQLiteProjectIntakeStore(tmp_path / "scc.sqlite3")
    malformed = replace(_new_intake(), **changes)

    with pytest.raises(ProjectIntakeStoreError, match=message):
        store.put("intake-malformed", malformed)
