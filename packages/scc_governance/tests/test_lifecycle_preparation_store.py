from __future__ import annotations

import json
import sqlite3

import pytest

from scc_core.errors import ConflictError, ValidationError
from scc_core.store import SQLiteStore


def evidence(**overrides):
    payload = {
        "schema_version": 1,
        "preparation_id": "prep-d3-store-001",
        "principal_id": "principal:owner-001",
        "request_id": "request-001",
        "stage_id": "PREPARACION_ENCARGO",
        "project_id": "project-001",
        "objective_id": "objective-001",
        "plan_id": "plan-001",
        "plan_revision": 4,
        "task_id": "task-001",
        "context_digest": "a" * 64,
        "need_assessment_digest": "b" * 64,
        "selected_agents": ("sdlc.software_engineer",),
        "selection_rationale": "Existing role is suitable.",
        "manifest_ids": ("manifest-001",),
        "manifest_digests": ("c" * 64,),
        "assignment_context_digests": ("d" * 64,),
        "prompt_tests_passed": (True,),
        "model_profile_ref": "model-profile:local",
        "policy_ref": "policy:project-001",
        "tools_ref": "tools:restricted",
        "readiness": "PREPARED_PENDING_SCC_APPROVAL",
        "requires_scc_approval": True,
    }
    payload.update(overrides)
    payload.pop("preparation_id")
    payload["preparation_id"] = "prep-" + SQLiteStore.digest_payload(payload)[:24]
    payload["evidence_digest"] = SQLiteStore.digest_payload(payload)
    return payload


def test_persist_and_read_back_lifecycle_preparation_idempotently(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    record = evidence()

    first = store.record_lifecycle_preparation(record)
    replay = store.record_lifecycle_preparation(record)
    readback = store.get_lifecycle_preparation(record["preparation_id"])

    assert first["created"] is True
    assert replay["created"] is False
    assert first["event_id"] == replay["event_id"]
    assert readback == json.loads(json.dumps(record, ensure_ascii=False))
    assert readback["evidence_digest"] == record["evidence_digest"]


def test_same_preparation_id_cannot_be_rebound_to_different_evidence(tmp_path):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    original = evidence()
    store.record_lifecycle_preparation(original)

    changed = dict(original)
    changed["selection_rationale"] = "Changed after preparation."
    digest_payload = dict(changed)
    digest_payload.pop("evidence_digest")
    changed["evidence_digest"] = SQLiteStore.digest_payload(digest_payload)
    with pytest.raises(ValidationError, match="preparation_id"):
        store.record_lifecycle_preparation(changed)


@pytest.mark.parametrize(
    "override",
    [
        {"readiness": "AUTHORIZED"},
        {"requires_scc_approval": False},
        {"stage_id": "EJECUCION"},
    ],
)
def test_store_rejects_authorized_or_non_pending_preparation(tmp_path, override):
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    with pytest.raises(ValidationError):
        store.record_lifecycle_preparation(evidence(**override))


def test_readback_detects_persisted_payload_tampering(tmp_path):
    database = tmp_path / "scc.sqlite3"
    store = SQLiteStore(database)
    record = evidence()
    store.record_lifecycle_preparation(record)

    tampered = dict(record)
    tampered["selection_rationale"] = "Tampered after persistence."
    with sqlite3.connect(database) as db:
        db.execute(
            "UPDATE audit_events SET payload_json=? WHERE aggregate_type=? AND aggregate_id=?",
            (json.dumps(tampered, sort_keys=True, ensure_ascii=False,
                        separators=(",", ":")),
             "lifecycle_preparation", record["preparation_id"]),
        )

    with pytest.raises(ValidationError, match="digest is invalid"):
        store.get_lifecycle_preparation(record["preparation_id"])
