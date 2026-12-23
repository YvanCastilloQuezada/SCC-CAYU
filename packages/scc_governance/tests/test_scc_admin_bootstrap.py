from __future__ import annotations

import hashlib
import json
import sqlite3

import pytest

from scc_core import admin_cli
from scc_core.errors import AuthorizationError, ConflictError
from scc_core.motor_registry import MotorRegistry


def test_bootstrap_creates_motor_and_binding_atomically_once(tmp_path):
    database = tmp_path / "scc.sqlite3"
    registry = MotorRegistry(database)
    motor, binding = registry.bootstrap_motor_binding(
        "cayu-028", "cayu-0.28.0", "scc-workloads", "cayu-worker",
        created_by="operator:local-bootstrap",
    )
    assert motor.status == "ACTIVE"
    assert binding.status == "ACTIVE"
    assert registry.resolve("scc-workloads", "cayu-worker").motor_id == "cayu-028"

    with pytest.raises(ConflictError, match="already been consumed"):
        registry.bootstrap_motor_binding(
            "cayu-029", "cayu-0.28.0", "scc-workloads", "other-worker",
            created_by="operator:second-attempt",
        )

    with sqlite3.connect(database) as conn:
        guard = conn.execute(
            "SELECT consumed_by FROM scc_bootstrap_guard WHERE singleton=1"
        ).fetchone()
        events = conn.execute(
            "SELECT event_type FROM motor_registry_events ORDER BY event_type"
        ).fetchall()
    assert guard == ("operator:local-bootstrap",)
    assert {row[0] for row in events} == {"MOTOR_REGISTERED", "WORKLOAD_BOUND"}


def test_bootstrap_cli_requires_matching_one_time_token_before_mutation(tmp_path, monkeypatch):
    database = tmp_path / "scc.sqlite3"
    token = "one-time-bootstrap-secret-for-tests"
    monkeypatch.setenv("SCC_DATABASE_PATH", str(database))
    monkeypatch.setenv(
        "SCC_ADMIN_BOOTSTRAP_TOKEN_SHA256", hashlib.sha256(token.encode()).hexdigest()
    )
    monkeypatch.setattr(admin_cli.getpass, "getpass", lambda _prompt: "wrong-token")
    args = [
        "bootstrap-motor", "--motor-id", "cayu-028",
        "--motor-type", "cayu-0.28.0", "--issuer", "scc-workloads",
        "--principal-id", "cayu-worker", "--operator-id", "operator:test",
    ]
    with pytest.raises(AuthorizationError):
        admin_cli.main(args)
    assert not database.exists()

    monkeypatch.setattr(admin_cli.getpass, "getpass", lambda _prompt: token)
    assert admin_cli.main(args) == 0
    assert MotorRegistry(database).resolve("scc-workloads", "cayu-worker").motor_id == "cayu-028"


def test_bootstrap_guard_is_immutable(tmp_path):
    database = tmp_path / "scc.sqlite3"
    MotorRegistry(database).bootstrap_motor_binding(
        "cayu-028", "cayu-0.28.0", "scc-workloads", "cayu-worker",
        created_by="operator:test",
    )
    with sqlite3.connect(database) as conn:
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            conn.execute("DELETE FROM scc_bootstrap_guard")
