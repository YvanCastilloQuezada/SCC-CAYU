from __future__ import annotations

import sqlite3

import pytest

from scc_core.errors import AuthorizationError, ConflictError, ValidationError
from scc_core.identity import AuthenticatedPrincipal
from scc_core.motor_registry import MotorRegistry
from scc_core.workload_auth import WorkloadTokenVerifier, issue_workload_token


SECRET = "test-secret-material-with-at-least-32-bytes"
KEYS = {
    "cayu-key": {
        "secret": SECRET,
        "issuer": "scc-workloads",
        "principal_id": "cayu-worker",
        "motor_id": "motor-cayu",
        "permissions": ["execution:worker"],
    }
}


def _token(**overrides):
    args = {
        "key_id": "cayu-key", "secret": SECRET, "issuer": "scc-workloads",
        "principal_id": "cayu-worker", "motor_id": "motor-cayu",
    }
    args.update(overrides)
    return issue_workload_token(**args)


def test_valid_workload_token_resolves_server_side_identity_and_permissions(tmp_path):
    verifier = WorkloadTokenVerifier(tmp_path / "scc.sqlite3", KEYS)
    principal = verifier.resolve({"HTTP_X_SCC_WORKLOAD_TOKEN": _token()})
    assert principal == AuthenticatedPrincipal(
        "cayu-worker", frozenset({"execution:worker"}), "scc-workloads", "motor-cayu"
    )


def test_workload_token_is_single_use_and_tamper_evident(tmp_path):
    verifier = WorkloadTokenVerifier(tmp_path / "scc.sqlite3", KEYS)
    environ = {"HTTP_X_SCC_WORKLOAD_TOKEN": _token()}
    verifier.resolve(environ)
    with pytest.raises(AuthorizationError):
        verifier.resolve(environ)

    altered = _token()
    header, claims, signature = altered.split(".")
    tampered_first_byte = "A" if signature[0] != "A" else "B"
    signature = tampered_first_byte + signature[1:]
    altered = ".".join((header, claims, signature))
    with pytest.raises(AuthorizationError):
        verifier.resolve({"HTTP_X_SCC_WORKLOAD_TOKEN": altered})

    # Non-canonical Base64URL aliases can decode to the same signature bytes.
    # The verifier must reject alternate encodings rather than accept malleable tokens.
    token = _token()
    header, claims, signature = token.split(".")
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
    last_index = alphabet.index(signature[-1])
    alias_index = (last_index & 0b110000) | ((last_index ^ 1) & 0b001111)
    alias = ".".join((header, claims, signature[:-1] + alphabet[alias_index]))
    with pytest.raises(AuthorizationError):
        verifier.resolve({"HTTP_X_SCC_WORKLOAD_TOKEN": alias})


def test_token_cannot_select_an_unconfigured_motor_or_permissions(tmp_path):
    verifier = WorkloadTokenVerifier(tmp_path / "scc.sqlite3", KEYS)
    with pytest.raises(AuthorizationError):
        verifier.resolve({"HTTP_X_SCC_WORKLOAD_TOKEN": _token(motor_id="motor-other")})


def test_expired_and_overlong_tokens_fail_closed(tmp_path):
    verifier = WorkloadTokenVerifier(tmp_path / "scc.sqlite3", KEYS)
    with pytest.raises(AuthorizationError):
        verifier.resolve({"HTTP_X_SCC_WORKLOAD_TOKEN": _token(now=100, lifetime_seconds=30)})
    with pytest.raises(ValidationError):
        issue_workload_token(
            key_id="cayu-key", secret=SECRET, issuer="scc-workloads",
            principal_id="cayu-worker", motor_id="motor-cayu", lifetime_seconds=301,
        )


def test_motor_registry_binds_verified_identity_and_rejects_wrong_motor(tmp_path):
    registry = MotorRegistry(tmp_path / "scc.sqlite3")
    registry.register_motor("motor-cayu", "cayu-0.28.0", created_by="scc-admin")
    registry.bind_principal(
        "scc-workloads", "cayu-worker", "motor-cayu", created_by="scc-admin"
    )
    principal = AuthenticatedPrincipal(
        "cayu-worker", frozenset({"execution:worker"}), "scc-workloads", "motor-cayu"
    )
    assert registry.assert_principal_binding(principal).motor_id == "motor-cayu"
    forged = AuthenticatedPrincipal(
        "cayu-worker", frozenset({"execution:worker"}), "scc-workloads", "motor-other"
    )
    with pytest.raises(AuthorizationError):
        registry.assert_principal_binding(forged)


def test_registry_rejects_duplicate_active_binding_and_revoked_binding(tmp_path):
    registry = MotorRegistry(tmp_path / "scc.sqlite3")
    registry.register_motor("motor-cayu", "cayu-0.28.0", created_by="scc-admin")
    registry.register_motor("motor-other", "other", created_by="scc-admin")
    registry.bind_principal("scc-workloads", "cayu-worker", "motor-cayu", created_by="scc-admin")
    with pytest.raises(ConflictError):
        registry.bind_principal("scc-workloads", "cayu-worker", "motor-other", created_by="scc-admin")
    registry.revoke_binding(
        "scc-workloads", "cayu-worker", revoked_by="scc-admin", reason="rotation"
    )
    with pytest.raises(AuthorizationError):
        registry.resolve("scc-workloads", "cayu-worker")


def test_registry_has_no_dispatch_permit_authority_and_events_are_append_only(tmp_path):
    database = tmp_path / "scc.sqlite3"
    registry = MotorRegistry(database)
    registry.register_motor("motor-cayu", "cayu-0.28.0", created_by="scc-admin")
    with sqlite3.connect(database) as conn:
        tables = {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )}
        assert "motor_dispatch_permits" not in tables
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            conn.execute("DELETE FROM motor_registry_events")
