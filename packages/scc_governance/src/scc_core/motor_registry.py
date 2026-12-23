"""SCC registry for execution motors and authenticated workload bindings.

This module is identity/governance only. It deliberately contains no dispatch
permit or alternate authorization mechanism.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .errors import AuthorizationError, ConflictError, NotFoundError, ValidationError


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _required(value: str, field: str, limit: int) -> str:
    if (not isinstance(value, str) or not value.strip() or len(value.strip()) > limit
            or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise ValidationError(f"{field} must contain 1..{limit} printable characters")
    return value.strip()


@dataclass(frozen=True, slots=True)
class MotorRecord:
    motor_id: str
    motor_type: str
    status: str
    created_at: str
    updated_at: str


@dataclass(frozen=True, slots=True)
class MotorBinding:
    binding_id: str
    issuer: str
    principal_id: str
    motor_id: str
    status: str
    created_by: str
    created_at: str
    revoked_by: str | None
    revoked_at: str | None
    revocation_reason: str | None


class MotorRegistry:
    """Persistent SCC authority for motor lifecycle and workload assignment."""

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database == ":memory:":
            raise ValidationError("MotorRegistry requires the canonical file-backed SCC database")
        Path(self.database).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        conn = sqlite3.connect(self.database, timeout=10.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=10000")
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=FULL")
        return conn

    def _initialize(self) -> None:
        with closing(self._connect()) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS execution_motors (
                    motor_id TEXT PRIMARY KEY,
                    motor_type TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('ACTIVE','SUSPENDED','REVOKED')),
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS motor_workload_bindings (
                    binding_id TEXT PRIMARY KEY,
                    issuer TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    motor_id TEXT NOT NULL REFERENCES execution_motors(motor_id),
                    status TEXT NOT NULL CHECK(status IN ('ACTIVE','REVOKED')),
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    revoked_by TEXT,
                    revoked_at TEXT,
                    revocation_reason TEXT,
                    CHECK((status='ACTIVE' AND revoked_at IS NULL AND revoked_by IS NULL)
                       OR (status='REVOKED' AND revoked_at IS NOT NULL AND revoked_by IS NOT NULL))
                );
                CREATE UNIQUE INDEX IF NOT EXISTS uq_active_workload_principal
                    ON motor_workload_bindings(issuer,principal_id) WHERE status='ACTIVE';
                CREATE INDEX IF NOT EXISTS idx_motor_bindings_motor
                    ON motor_workload_bindings(motor_id,status);
                CREATE TABLE IF NOT EXISTS motor_registry_events (
                    event_id TEXT PRIMARY KEY,
                    aggregate_type TEXT NOT NULL,
                    aggregate_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS motor_registry_events_no_update
                    BEFORE UPDATE ON motor_registry_events
                    BEGIN SELECT RAISE(ABORT, 'motor registry events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS motor_registry_events_no_delete
                    BEFORE DELETE ON motor_registry_events
                    BEGIN SELECT RAISE(ABORT, 'motor registry events are append-only'); END;
                CREATE TABLE IF NOT EXISTS scc_bootstrap_guard (
                    singleton INTEGER PRIMARY KEY CHECK(singleton = 1),
                    consumed_by TEXT NOT NULL,
                    consumed_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS scc_bootstrap_guard_no_update
                    BEFORE UPDATE ON scc_bootstrap_guard
                    BEGIN SELECT RAISE(ABORT, 'SCC bootstrap guard is immutable'); END;
                CREATE TRIGGER IF NOT EXISTS scc_bootstrap_guard_no_delete
                    BEFORE DELETE ON scc_bootstrap_guard
                    BEGIN SELECT RAISE(ABORT, 'SCC bootstrap guard is immutable'); END;
            """)

    @staticmethod
    def _event(conn, aggregate_type: str, aggregate_id: str,
               event_type: str, now: str, payload: dict) -> None:
        conn.execute(
            "INSERT INTO motor_registry_events VALUES(?,?,?,?,?,?)",
            ("mre_" + uuid.uuid4().hex, aggregate_type, aggregate_id, event_type,
             now, json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))),
        )

    @staticmethod
    def _motor(row) -> MotorRecord:
        return MotorRecord(row["motor_id"], row["motor_type"], row["status"],
                           row["created_at"], row["updated_at"])

    @staticmethod
    def _binding(row) -> MotorBinding:
        return MotorBinding(
            row["binding_id"], row["issuer"], row["principal_id"], row["motor_id"],
            row["status"], row["created_by"], row["created_at"], row["revoked_by"],
            row["revoked_at"], row["revocation_reason"],
        )

    def register_motor(self, motor_id: str, motor_type: str, *, created_by: str) -> MotorRecord:
        motor_id = _required(motor_id, "motor_id", 128)
        motor_type = _required(motor_type, "motor_type", 64)
        created_by = _required(created_by, "created_by", 256)
        now = _now()
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                if conn.execute("SELECT 1 FROM execution_motors WHERE motor_id=?", (motor_id,)).fetchone():
                    raise ConflictError("motor_id is already registered")
                conn.execute(
                    """INSERT INTO execution_motors
                       (motor_id,motor_type,status,created_by,created_at,updated_at)
                       VALUES(?,?, 'ACTIVE',?,?,?)""",
                    (motor_id, motor_type, created_by, now, now),
                )
                self._event(conn, "motor", motor_id, "MOTOR_REGISTERED", now,
                            {"motor_type": motor_type, "created_by": created_by})
                row = conn.execute("SELECT * FROM execution_motors WHERE motor_id=?", (motor_id,)).fetchone()
                conn.commit()
                return self._motor(row)
            except Exception:
                conn.rollback()
                raise

    def bind_principal(self, issuer: str, principal_id: str, motor_id: str,
                       *, created_by: str) -> MotorBinding:
        issuer = _required(issuer, "issuer", 256)
        principal_id = _required(principal_id, "principal_id", 256)
        motor_id = _required(motor_id, "motor_id", 128)
        created_by = _required(created_by, "created_by", 256)
        now, binding_id = _now(), "mb_" + uuid.uuid4().hex
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                motor = conn.execute("SELECT status FROM execution_motors WHERE motor_id=?", (motor_id,)).fetchone()
                if motor is None:
                    raise NotFoundError("execution motor is not registered")
                if motor["status"] != "ACTIVE":
                    raise AuthorizationError("execution motor is not active")
                conn.execute(
                    """INSERT INTO motor_workload_bindings
                       (binding_id,issuer,principal_id,motor_id,status,created_by,created_at)
                       VALUES(?,?,?,?, 'ACTIVE',?,?)""",
                    (binding_id, issuer, principal_id, motor_id, created_by, now),
                )
                self._event(conn, "workload_binding", binding_id, "WORKLOAD_BOUND", now,
                            {"issuer": issuer, "principal_id": principal_id,
                             "motor_id": motor_id, "created_by": created_by})
                row = conn.execute("SELECT * FROM motor_workload_bindings WHERE binding_id=?", (binding_id,)).fetchone()
                conn.commit()
                return self._binding(row)
            except sqlite3.IntegrityError as exc:
                conn.rollback()
                raise ConflictError("workload principal already has an active motor binding") from exc
            except Exception:
                conn.rollback()
                raise

    def bootstrap_motor_binding(
        self, motor_id: str, motor_type: str, issuer: str, principal_id: str,
        *, created_by: str,
    ) -> tuple[MotorRecord, MotorBinding]:
        """Atomically create the initial motor and workload binding exactly once."""
        motor_id = _required(motor_id, "motor_id", 128)
        motor_type = _required(motor_type, "motor_type", 64)
        issuer = _required(issuer, "issuer", 256)
        principal_id = _required(principal_id, "principal_id", 256)
        created_by = _required(created_by, "created_by", 256)
        now, binding_id = _now(), "mb_" + uuid.uuid4().hex
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                if conn.execute(
                    "SELECT 1 FROM scc_bootstrap_guard WHERE singleton=1"
                ).fetchone():
                    raise ConflictError("SCC initial bootstrap has already been consumed")
                if conn.execute("SELECT 1 FROM execution_motors LIMIT 1").fetchone():
                    raise ConflictError("motor registry is not empty; bootstrap is forbidden")
                conn.execute(
                    "INSERT INTO scc_bootstrap_guard(singleton,consumed_by,consumed_at) VALUES(1,?,?)",
                    (created_by, now),
                )
                conn.execute(
                    """INSERT INTO execution_motors
                       (motor_id,motor_type,status,created_by,created_at,updated_at)
                       VALUES(?,?,'ACTIVE',?,?,?)""",
                    (motor_id, motor_type, created_by, now, now),
                )
                conn.execute(
                    """INSERT INTO motor_workload_bindings
                       (binding_id,issuer,principal_id,motor_id,status,created_by,created_at)
                       VALUES(?,?,?,?, 'ACTIVE',?,?)""",
                    (binding_id, issuer, principal_id, motor_id, created_by, now),
                )
                self._event(conn, "motor", motor_id, "MOTOR_REGISTERED", now,
                            {"motor_type": motor_type, "created_by": created_by,
                             "bootstrap": True})
                self._event(conn, "workload_binding", binding_id, "WORKLOAD_BOUND", now,
                            {"issuer": issuer, "principal_id": principal_id,
                             "motor_id": motor_id, "created_by": created_by,
                             "bootstrap": True})
                motor = conn.execute(
                    "SELECT * FROM execution_motors WHERE motor_id=?", (motor_id,)
                ).fetchone()
                binding = conn.execute(
                    "SELECT * FROM motor_workload_bindings WHERE binding_id=?", (binding_id,)
                ).fetchone()
                conn.commit()
                return self._motor(motor), self._binding(binding)
            except sqlite3.IntegrityError as exc:
                conn.rollback()
                raise ConflictError("initial SCC motor bootstrap conflicts with registry state") from exc
            except Exception:
                conn.rollback()
                raise


    def resolve(self, issuer: str, principal_id: str) -> MotorBinding:
        issuer = _required(issuer, "issuer", 256)
        principal_id = _required(principal_id, "principal_id", 256)
        with closing(self._connect()) as conn:
            row = conn.execute(
                """SELECT b.* FROM motor_workload_bindings b
                   JOIN execution_motors m ON m.motor_id=b.motor_id
                   WHERE b.issuer=? AND b.principal_id=?
                     AND b.status='ACTIVE' AND m.status='ACTIVE'""",
                (issuer, principal_id),
            ).fetchone()
        if row is None:
            raise AuthorizationError("verified workload has no active SCC motor binding")
        return self._binding(row)

    def assert_principal_binding(self, principal) -> MotorBinding:
        binding = self.resolve(principal.issuer, principal.principal_id)
        if not getattr(principal, "motor_id", None) or principal.motor_id != binding.motor_id:
            raise AuthorizationError("authenticated principal motor does not match SCC registry")
        return binding

    def revoke_binding(self, issuer: str, principal_id: str, *, revoked_by: str,
                       reason: str) -> MotorBinding:
        issuer = _required(issuer, "issuer", 256)
        principal_id = _required(principal_id, "principal_id", 256)
        revoked_by = _required(revoked_by, "revoked_by", 256)
        reason = _required(reason, "reason", 512)
        now = _now()
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute(
                    """SELECT * FROM motor_workload_bindings
                       WHERE issuer=? AND principal_id=? AND status='ACTIVE'""",
                    (issuer, principal_id),
                ).fetchone()
                if row is None:
                    raise NotFoundError("active workload binding not found")
                conn.execute(
                    """UPDATE motor_workload_bindings
                       SET status='REVOKED',revoked_by=?,revoked_at=?,revocation_reason=?
                       WHERE binding_id=? AND status='ACTIVE'""",
                    (revoked_by, now, reason, row["binding_id"]),
                )
                self._event(conn, "workload_binding", row["binding_id"],
                            "WORKLOAD_BINDING_REVOKED", now,
                            {"issuer": issuer, "principal_id": principal_id,
                             "motor_id": row["motor_id"], "revoked_by": revoked_by,
                             "reason": reason})
                updated = conn.execute("SELECT * FROM motor_workload_bindings WHERE binding_id=?",
                                       (row["binding_id"],)).fetchone()
                conn.commit()
                return self._binding(updated)
            except Exception:
                conn.rollback()
                raise

    def set_motor_status(self, motor_id: str, status: str, *, changed_by: str,
                         reason: str) -> MotorRecord:
        motor_id = _required(motor_id, "motor_id", 128)
        changed_by = _required(changed_by, "changed_by", 256)
        reason = _required(reason, "reason", 512)
        if status not in {"ACTIVE", "SUSPENDED", "REVOKED"}:
            raise ValidationError("status must be ACTIVE, SUSPENDED or REVOKED")
        now = _now()
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute("SELECT * FROM execution_motors WHERE motor_id=?", (motor_id,)).fetchone()
                if row is None:
                    raise NotFoundError("execution motor is not registered")
                if row["status"] == "REVOKED" and status != "REVOKED":
                    raise ConflictError("revoked motor cannot be reactivated")
                conn.execute("UPDATE execution_motors SET status=?,updated_at=? WHERE motor_id=?",
                             (status, now, motor_id))
                self._event(conn, "motor", motor_id, "MOTOR_STATUS_CHANGED", now,
                            {"from": row["status"], "to": status,
                             "changed_by": changed_by, "reason": reason})
                updated = conn.execute("SELECT * FROM execution_motors WHERE motor_id=?", (motor_id,)).fetchone()
                conn.commit()
                return self._motor(updated)
            except Exception:
                conn.rollback()
                raise
