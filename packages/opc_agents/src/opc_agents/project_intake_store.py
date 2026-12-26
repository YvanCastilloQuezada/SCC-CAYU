"""Append-only SQLite persistence for deterministic SCC project intake.

This store persists classification and the selected route only. It does not
approve lifecycle gates, create CAYU tasks, or authorize execution.
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

from .project_intake import (
    IntakeStatus,
    IntakeWorkstream,
    ProjectIntake,
    ProjectIntakeError,
    ProjectKind,
)


class ProjectIntakeStoreError(ValueError):
    """Raised when an intake record is invalid, missing, or conflicts."""


def _canonical(value: dict) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(value: dict) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


class SQLiteProjectIntakeStore:
    """Persist one immutable route-selection record per project/request scope."""

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database == ":memory:":
            raise ValueError("project intake persistence requires the shared file-backed SCC database")
        Path(self.database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS scc_project_intakes (
                    intake_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    lifecycle_route TEXT NOT NULL CHECK(lifecycle_route IN ('A','B','C','UNDECIDED')),
                    status TEXT NOT NULL CHECK(status IN ('ROUTE_SELECTED','CLARIFICATION_REQUIRED')),
                    content_json TEXT NOT NULL,
                    content_digest_sha256 TEXT NOT NULL CHECK(length(content_digest_sha256)=64),
                    created_at TEXT NOT NULL,
                    UNIQUE(project_id, request_id)
                );
                CREATE TRIGGER IF NOT EXISTS scc_project_intakes_no_update
                    BEFORE UPDATE ON scc_project_intakes
                    BEGIN SELECT RAISE(ABORT, 'project intake records are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS scc_project_intakes_no_delete
                    BEFORE DELETE ON scc_project_intakes
                    BEGIN SELECT RAISE(ABORT, 'project intake records are append-only'); END;
                CREATE INDEX IF NOT EXISTS idx_scc_project_intakes_project
                    ON scc_project_intakes(project_id, created_at);
            """)

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA synchronous=FULL")
        return db

    @staticmethod
    def _encode(intake: ProjectIntake) -> dict:
        if not isinstance(intake, ProjectIntake):
            raise ProjectIntakeStoreError("intake must be a ProjectIntake")
        for field in ("project_id", "request_id", "description", "lifecycle_route"):
            value = getattr(intake, field, None)
            if not isinstance(value, str) or not value.strip():
                raise ProjectIntakeStoreError(f"{field} is required")
        if not isinstance(intake.project_kind, ProjectKind):
            raise ProjectIntakeStoreError("project_kind must be a ProjectKind")
        if not isinstance(intake.status, IntakeStatus):
            raise ProjectIntakeStoreError("status must be an IntakeStatus")
        if intake.status is IntakeStatus.ROUTE_SELECTED and intake.lifecycle_route not in {"A", "B", "C"}:
            raise ProjectIntakeStoreError("selected intake must have a canonical route")
        if intake.status is IntakeStatus.CLARIFICATION_REQUIRED and intake.lifecycle_route != "UNDECIDED":
            raise ProjectIntakeStoreError("intake requiring clarification must remain UNDECIDED")
        if isinstance(intake.initial_stage, bool) or not isinstance(intake.initial_stage, int) or intake.initial_stage < 1:
            raise ProjectIntakeStoreError("initial_stage must be a positive integer")
        for field in ("initial_agents", "transversal_functions", "missing_information",
                      "lifecycle_phases", "execution_preconditions"):
            value = getattr(intake, field, None)
            if not isinstance(value, tuple) or any(not isinstance(item, str) or not item.strip() for item in value):
                raise ProjectIntakeStoreError(f"{field} must be a tuple of non-empty strings")
        if not isinstance(intake.workstreams, tuple) or any(
            not isinstance(item, IntakeWorkstream) for item in intake.workstreams
        ):
            raise ProjectIntakeStoreError("workstreams must be a tuple of IntakeWorkstream")
        return asdict(intake)

    def put(self, intake_id: str, intake: ProjectIntake) -> str:
        if not isinstance(intake_id, str) or not intake_id.strip():
            raise ProjectIntakeStoreError("intake_id is required")
        body = self._encode(intake)
        encoded = _canonical(body)
        digest = _digest(body)
        created_at = datetime.now(timezone.utc).isoformat()
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT * FROM scc_project_intakes WHERE intake_id=? OR (project_id=? AND request_id=?)",
                (intake_id.strip(), intake.project_id, intake.request_id),
            ).fetchone()
            if existing is not None:
                if (
                    existing["intake_id"] != intake_id.strip()
                    or existing["content_json"] != encoded
                    or existing["content_digest_sha256"] != digest
                ):
                    db.execute("ROLLBACK")
                    raise ProjectIntakeStoreError("project/request intake is already bound to different identity or content")
                db.execute("COMMIT")
                return intake_id.strip()
            db.execute(
                """INSERT INTO scc_project_intakes
                   (intake_id,project_id,request_id,lifecycle_route,status,content_json,
                    content_digest_sha256,created_at)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (intake_id.strip(), intake.project_id, intake.request_id,
                 intake.lifecycle_route, intake.status.value, encoded, digest, created_at),
            )
            db.execute("COMMIT")
        return intake_id.strip()

    def get(self, intake_id: str) -> ProjectIntake:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT content_json,content_digest_sha256 FROM scc_project_intakes WHERE intake_id=?",
                (intake_id,),
            ).fetchone()
        if row is None:
            raise ProjectIntakeStoreError("project intake not found")
        try:
            body = json.loads(row["content_json"])
            if _digest(body) != row["content_digest_sha256"]:
                raise ProjectIntakeStoreError("persisted project intake digest is invalid")
            body["project_kind"] = ProjectKind(body["project_kind"])
            body["status"] = IntakeStatus(body["status"])
            body["initial_agents"] = tuple(body["initial_agents"])
            body["transversal_functions"] = tuple(body["transversal_functions"])
            body["missing_information"] = tuple(body["missing_information"])
            body["lifecycle_phases"] = tuple(body["lifecycle_phases"])
            body["execution_preconditions"] = tuple(body["execution_preconditions"])
            body["workstreams"] = tuple(IntakeWorkstream(**item) for item in body["workstreams"])
            return ProjectIntake(**body)
        except ProjectIntakeStoreError:
            raise
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            raise ProjectIntakeStoreError("persisted project intake is malformed") from None

    def get_by_scope(self, *, project_id: str, request_id: str) -> ProjectIntake:
        with closing(self._connect()) as db:
            rows = db.execute(
                """SELECT intake_id FROM scc_project_intakes
                   WHERE project_id=? AND request_id=?""",
                (project_id, request_id),
            ).fetchall()
        if not rows:
            raise ProjectIntakeStoreError("project intake not found for scope")
        if len(rows) != 1:
            raise ProjectIntakeStoreError("project intake scope is ambiguous")
        return self.get(rows[0]["intake_id"])


__all__ = ["ProjectIntakeStoreError", "SQLiteProjectIntakeStore"]
