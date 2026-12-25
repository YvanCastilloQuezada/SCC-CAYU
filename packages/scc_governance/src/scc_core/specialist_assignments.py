"""Immutable specialist-to-task assignments bound to an existing SCC authorization.

This store does not select specialists, compile prompts, dispatch CAYU work, or
identify runtime executors. OPC supplies the specialist and prompt digests;
SCC validates and records the exact authorized project/plan/task binding.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .errors import AuthorizationError, ConflictError, NotFoundError, ValidationError
from .execution_governance import ExecutionGovernanceStore
from .models import new_id, utc_now


def _required(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string")
    return value.strip()


def _digest(value: str, name: str) -> str:
    value = _required(value, name).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValidationError(f"{name} must be a 64-character SHA-256 hex digest")
    return value


@dataclass(frozen=True, slots=True)
class SpecialistAssignment:
    assignment_id: str
    project_id: str
    plan_id: str
    task_id: str
    authorization_id: str
    authorizing_principal_id: str
    specialist_agent_id: str
    catalog_version: str
    prompt_manifest_id: str
    prompt_manifest_digest_sha256: str
    context_digest_sha256: str
    policy_ref: str
    tools_ref: str
    assigned_at: str


class SpecialistAssignmentStore:
    """Append-only assignment records sharing the canonical SCC SQLite database."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        self._governance = ExecutionGovernanceStore(self.database)
        with closing(self._connect()) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS specialist_assignments (
                    assignment_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    plan_id TEXT NOT NULL REFERENCES plan_revisions(plan_id),
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    authorization_id TEXT NOT NULL UNIQUE,
                    authorizing_principal_id TEXT NOT NULL,
                    specialist_agent_id TEXT NOT NULL,
                    catalog_version TEXT NOT NULL,
                    prompt_manifest_id TEXT NOT NULL,
                    prompt_manifest_digest_sha256 TEXT NOT NULL,
                    context_digest_sha256 TEXT NOT NULL,
                    policy_ref TEXT NOT NULL,
                    tools_ref TEXT NOT NULL,
                    assigned_at TEXT NOT NULL,
                    FOREIGN KEY(authorization_id,project_id,plan_id,task_id)
                      REFERENCES execution_authorizations(
                        authorization_id,project_id,plan_id,task_id
                      )
                );
                CREATE INDEX IF NOT EXISTS idx_specialist_assignment_scope
                    ON specialist_assignments(project_id,plan_id,task_id);
                CREATE TRIGGER IF NOT EXISTS specialist_assignments_no_update
                    BEFORE UPDATE ON specialist_assignments
                    BEGIN SELECT RAISE(ABORT, 'specialist assignments are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS specialist_assignments_no_delete
                    BEFORE DELETE ON specialist_assignments
                    BEGIN SELECT RAISE(ABORT, 'specialist assignments are append-only'); END;
            """)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database, timeout=10.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=10000")
        if self.database != ":memory:":
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=FULL")
        return conn

    @staticmethod
    def _record(row: sqlite3.Row) -> SpecialistAssignment:
        return SpecialistAssignment(**dict(row))

    def approve_assignment(
        self, *, authorization_id: str, specialist_agent_id: str,
        catalog_version: str, prompt_manifest_id: str,
        prompt_manifest_digest_sha256: str, context_digest_sha256: str,
        policy_ref: str, tools_ref: str,
    ) -> SpecialistAssignment:
        """Persist exactly one specialist assignment for one live ALLOW authorization."""
        values = {
            "specialist_agent_id": _required(specialist_agent_id, "specialist_agent_id"),
            "catalog_version": _required(catalog_version, "catalog_version"),
            "prompt_manifest_id": _required(prompt_manifest_id, "prompt_manifest_id"),
            "prompt_manifest_digest_sha256": _digest(
                prompt_manifest_digest_sha256, "prompt_manifest_digest_sha256"),
            "context_digest_sha256": _digest(context_digest_sha256, "context_digest_sha256"),
            "policy_ref": _required(policy_ref, "policy_ref"),
            "tools_ref": _required(tools_ref, "tools_ref"),
        }
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            auth = conn.execute(
                "SELECT * FROM execution_authorizations WHERE authorization_id=?",
                (authorization_id,),
            ).fetchone()
            if auth is None:
                raise NotFoundError(f"Authorization not found: {authorization_id}")
            if auth["decision"] != "ALLOW" or auth["revoked_at"] is not None:
                raise AuthorizationError("A live ALLOW authorization is required for assignment")
            expiry = datetime.fromisoformat(auth["expires_at"].replace("Z", "+00:00"))
            if expiry <= datetime.now(timezone.utc):
                raise AuthorizationError("Authorization has expired")
            existing = conn.execute(
                "SELECT * FROM specialist_assignments WHERE authorization_id=?",
                (authorization_id,),
            ).fetchone()
            if existing is not None:
                proposed = (
                    auth["project_id"], auth["plan_id"], auth["task_id"],
                    auth["principal_id"], *values.values(),
                )
                persisted = (
                    existing["project_id"], existing["plan_id"], existing["task_id"],
                    existing["authorizing_principal_id"], existing["specialist_agent_id"],
                    existing["catalog_version"], existing["prompt_manifest_id"],
                    existing["prompt_manifest_digest_sha256"], existing["context_digest_sha256"],
                    existing["policy_ref"], existing["tools_ref"],
                )
                if persisted != proposed:
                    raise ConflictError("Authorization is already bound to a different specialist assignment")
                conn.commit()
                return self._record(existing)

            record = SpecialistAssignment(
                assignment_id=new_id("asg"), project_id=auth["project_id"],
                plan_id=auth["plan_id"], task_id=auth["task_id"],
                authorization_id=authorization_id,
                authorizing_principal_id=auth["principal_id"],
                assigned_at=utc_now(), **values,
            )
            conn.execute(
                """INSERT INTO specialist_assignments VALUES(
                   ?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                tuple(record.__dict__.values()) if hasattr(record, "__dict__") else (
                    record.assignment_id, record.project_id, record.plan_id, record.task_id,
                    record.authorization_id, record.authorizing_principal_id,
                    record.specialist_agent_id, record.catalog_version,
                    record.prompt_manifest_id, record.prompt_manifest_digest_sha256,
                    record.context_digest_sha256, record.policy_ref, record.tools_ref,
                    record.assigned_at,
                ),
            )
            conn.commit()
            return record

    def get_for_task(self, project_id: str, plan_id: str, task_id: str) -> SpecialistAssignment:
        with closing(self._connect()) as conn:
            row = conn.execute(
                """SELECT * FROM specialist_assignments
                   WHERE project_id=? AND plan_id=? AND task_id=?""",
                (project_id, plan_id, task_id),
            ).fetchone()
        if row is None:
            raise NotFoundError("Specialist assignment not found in the requested scope")
        return self._record(row)

    def list_for_plan(self, project_id: str, plan_id: str) -> tuple[SpecialistAssignment, ...]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """SELECT * FROM specialist_assignments
                   WHERE project_id=? AND plan_id=? ORDER BY assigned_at,task_id""",
                (project_id, plan_id),
            ).fetchall()
        return tuple(self._record(row) for row in rows)
