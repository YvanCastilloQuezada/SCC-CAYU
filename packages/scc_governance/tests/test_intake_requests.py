from __future__ import annotations

import pytest

from scc_core.errors import ConflictError, NotFoundError, ValidationError
from scc_core.store import SQLiteStore


def request(**overrides):
    payload = {
        "request_id": "req-001",
        "idempotency_key": "client-001",
        "actor_id": "user:architect-01",
        "source": "cockpit",
        "description": "Implement a governed project intake",
        "metadata": {"channel": "web"},
    }
    payload.update(overrides)
    return payload


def test_intake_request_is_durably_received_and_read_back(tmp_path) -> None:
    database = tmp_path / "scc.sqlite3"
    store = SQLiteStore(database)

    record, created = store.receive_intake_request(request())
    assert created is True
    assert record["status"] == "RECEIVED"
    assert record["execution_authorized"] is False
    assert record["payload_digest"]
    assert store.get_intake_request("req-001") == record

    reopened = SQLiteStore(database)
    assert reopened.get_intake_request("req-001") == record


def test_exact_idempotent_retry_returns_existing_record(tmp_path) -> None:
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    first, created = store.receive_intake_request(request())
    replay, replay_created = store.receive_intake_request(request())

    assert created is True
    assert replay_created is False
    assert replay == first
    events = store.get_events("intake_request", "req-001")
    assert len(events) == 1


def test_reused_idempotency_key_with_changed_content_conflicts(tmp_path) -> None:
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    store.receive_intake_request(request())

    with pytest.raises(ConflictError, match="different request content"):
        store.receive_intake_request(request(description="Changed intent"))


def test_invalid_request_is_rejected_before_persistence(tmp_path) -> None:
    store = SQLiteStore(tmp_path / "scc.sqlite3")

    with pytest.raises(ValidationError, match="actor_id"):
        store.receive_intake_request(request(actor_id=" "))

    with pytest.raises(ValidationError, match="metadata"):
        store.receive_intake_request(request(metadata=["not", "an", "object"]))


def test_request_cannot_reference_unknown_project(tmp_path) -> None:
    store = SQLiteStore(tmp_path / "scc.sqlite3")

    with pytest.raises(NotFoundError, match="Project not found"):
        store.receive_intake_request(request(project_id="prj-missing"))


def test_request_id_collision_does_not_overwrite_existing_record(tmp_path) -> None:
    store = SQLiteStore(tmp_path / "scc.sqlite3")
    store.receive_intake_request(request())
    with pytest.raises(ConflictError, match="request_id is already bound"):
        store.receive_intake_request(
            request(request_id="req-001", idempotency_key="client-002")
        )
    assert store.get_intake_request("req-001")["idempotency_key"] == "client-001"

def test_concurrent_exact_retries_create_one_request_and_one_event(tmp_path) -> None:
    from concurrent.futures import ThreadPoolExecutor

    database = tmp_path / "scc.sqlite3"
    SQLiteStore(database)

    def submit():
        return SQLiteStore(database).receive_intake_request(request())

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: submit(), range(8)))

    assert sum(1 for _, created in results if created) == 1
    assert len({record["request_id"] for record, _ in results}) == 1
    events = SQLiteStore(database).get_events("intake_request", "req-001")
    assert len(events) == 1
