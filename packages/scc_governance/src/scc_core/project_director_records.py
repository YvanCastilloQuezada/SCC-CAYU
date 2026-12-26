"""Append-only project intelligence records owned by SCC Project Director."""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

from .errors import ConflictError, NotFoundError, ValidationError
from .models import new_id, utc_now
from .project_director import ProjectDirectorStore
from .project_director_contracts import (
    Recommendation, RecommendationStatus, validate_recommendation,
)


_ALLOWED_TYPES = {
    "RISK", "RECOMMENDATION", "SCENARIO", "ARCHITECTURE_DECISION",
    "INTEGRATION_CHECKPOINT", "TECHNICAL_DEBT", "LESSON",
    "RESOURCE_DEMAND", "RESOURCE_CAPACITY", "PORTFOLIO",
}


class ProjectDirectorRecordStore:
    """Versioned append-only evidence records; no record grants execution authority."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        ProjectDirectorStore(self.database)
        with closing(self._connect()) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS project_director_records (
                    record_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    plan_id TEXT REFERENCES plan_revisions(plan_id),
                    record_type TEXT NOT NULL,
                    record_version INTEGER NOT NULL CHECK(record_version > 0),
                    status TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    evidence_refs_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    supersedes_record_id TEXT REFERENCES project_director_records(record_id),
                    UNIQUE(project_id,record_type,record_version,record_id)
                );
                CREATE INDEX IF NOT EXISTS idx_project_director_records_scope
                    ON project_director_records(project_id,plan_id,record_type,created_at);
                CREATE TRIGGER IF NOT EXISTS project_director_records_no_update
                BEFORE UPDATE ON project_director_records
                BEGIN SELECT RAISE(ABORT,'Project Director records are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS project_director_records_no_delete
                BEFORE DELETE ON project_director_records
                BEGIN SELECT RAISE(ABORT,'Project Director records cannot be deleted'); END;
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

    def append(
        self, *, project_id: str, record_type: str, payload: dict[str, Any],
        evidence_refs: tuple[str, ...] = (), plan_id: str | None = None,
        status: str = "OPEN", supersedes_record_id: str | None = None,
    ) -> dict[str, Any]:
        if not isinstance(record_type, str) or not record_type.strip():
            raise ValidationError("record_type must be a non-empty string")
        record_type = record_type.strip().upper()
        if record_type not in _ALLOWED_TYPES:
            raise ValidationError("unsupported Project Director record_type")
        if not isinstance(project_id, str) or not project_id.strip():
            raise ValidationError("project_id must be a non-empty string")
        if plan_id is not None and (not isinstance(plan_id, str) or not plan_id.strip()):
            raise ValidationError("plan_id must be a non-empty string when supplied")
        if not isinstance(payload, dict) or not payload:
            raise ValidationError("payload must be a non-empty object")
        if not isinstance(evidence_refs, tuple) or any(
            not isinstance(ref, str) or not ref.strip() for ref in evidence_refs
        ):
            raise ValidationError("evidence_refs must be a tuple of non-empty references")
        evidence_refs = tuple(ref.strip() for ref in evidence_refs)
        if len(set(evidence_refs)) != len(evidence_refs):
            raise ValidationError("evidence_refs must not contain duplicates")
        allowed_statuses = {"OPEN", "IN_PROGRESS", "RESOLVED", "ACCEPTED", "SUPERSEDED"}
        if not isinstance(status, str) or status not in allowed_statuses:
            raise ValidationError("unsupported Project Director record status")
        if supersedes_record_id is not None and (
            not isinstance(supersedes_record_id, str) or not supersedes_record_id.strip()
        ):
            raise ValidationError("supersedes_record_id must be a non-empty string")
        try:
            payload_json = json.dumps(
                payload, sort_keys=True, ensure_ascii=False,
                separators=(",", ":"), allow_nan=False,
            )
        except (TypeError, ValueError):
            raise ValidationError("payload must be canonical JSON") from None
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT 1 FROM projects WHERE project_id=?", (project_id,)).fetchone() is None:
                raise NotFoundError("project not found")
            if plan_id is not None:
                plan = conn.execute(
                    "SELECT project_id FROM plan_revisions WHERE plan_id=?", (plan_id,)
                ).fetchone()
                if plan is None or plan["project_id"] != project_id:
                    raise ValidationError("plan does not belong to project")
            if record_type == "RECOMMENDATION":
                required = {"problem", "proposed_action", "confidence"}
                if not required.issubset(payload):
                    raise ValidationError("recommendation payload is incomplete")
                if not evidence_refs:
                    raise ValidationError("recommendation requires evidence references")
                confidence = payload["confidence"]
                if not isinstance(confidence, (int, float)) or isinstance(confidence, bool) or not 0 <= confidence <= 1:
                    raise ValidationError("recommendation confidence must be between 0 and 1")
            if supersedes_record_id:
                previous = conn.execute(
                    "SELECT project_id,plan_id,record_type FROM project_director_records WHERE record_id=?",
                    (supersedes_record_id,),
                ).fetchone()
                if previous is None:
                    raise NotFoundError("superseded record not found")
                if previous["project_id"] != project_id or previous["record_type"] != record_type:
                    raise ValidationError("superseded record must match project and record type")
                if previous["plan_id"] != plan_id:
                    raise ValidationError("superseded record must match plan scope")
                successor = conn.execute(
                    "SELECT 1 FROM project_director_records WHERE supersedes_record_id=? LIMIT 1",
                    (supersedes_record_id,),
                ).fetchone()
                if successor is not None:
                    raise ConflictError("record already has a successor; branching is not allowed")
            version = conn.execute(
                """SELECT COALESCE(MAX(record_version),0)+1 AS n
                   FROM project_director_records WHERE project_id=? AND record_type=?""",
                (project_id, record_type),
            ).fetchone()["n"]
            record_id = new_id("pdr")
            created_at = utc_now()
            conn.execute(
                """INSERT INTO project_director_records
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (record_id, project_id, plan_id, record_type, version, status,
                 payload_json, json.dumps(evidence_refs), created_at, supersedes_record_id),
            )
            conn.commit()
        return {
            "record_id": record_id, "project_id": project_id, "plan_id": plan_id,
            "record_type": record_type, "record_version": version, "status": status,
            "payload": payload, "evidence_refs": list(evidence_refs),
            "created_at": created_at, "supersedes_record_id": supersedes_record_id,
        }

    def list_records(
        self, *, project_id: str, record_type: str | None = None,
        plan_id: str | None = None, limit: int = 100, offset: int = 0,
        after_created_at: str | None = None, after_record_id: str | None = None,
    ) -> tuple[dict[str, Any], ...]:
        """List records by stable keyset cursor; offset remains for compatibility."""
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValidationError("limit must be between 1 and 500")
        if type(offset) is not int or offset < 0:
            raise ValidationError("offset must be a non-negative integer")
        if (after_created_at is None) != (after_record_id is None):
            raise ValidationError("both record cursor fields must be supplied together")
        clauses = ["project_id=?"]
        params: list[Any] = [project_id]
        if record_type is not None:
            if not isinstance(record_type, str) or not record_type.strip():
                raise ValidationError("record_type must be a non-empty string")
            normalized_type = record_type.strip().upper()
            if normalized_type not in _ALLOWED_TYPES:
                raise ValidationError("unsupported Project Director record_type")
            clauses.append("record_type=?")
            params.append(normalized_type)
        if plan_id:
            clauses.append("(plan_id IS NULL OR plan_id=?)")
            params.append(plan_id)
        if after_created_at is not None:
            clauses.append("(created_at < ? OR (created_at = ? AND record_id > ?))")
            params.extend([after_created_at, after_created_at, after_record_id])
        params.append(limit)
        if after_created_at is None:
            params.append(offset)
            paging = " LIMIT ? OFFSET ?"
        else:
            paging = " LIMIT ?"
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM project_director_records WHERE " + " AND ".join(clauses)
                + " ORDER BY created_at DESC,record_id ASC" + paging, params,
            ).fetchall()
        return tuple({
            "record_id": row["record_id"], "project_id": row["project_id"],
            "plan_id": row["plan_id"], "record_type": row["record_type"],
            "record_version": row["record_version"], "status": row["status"],
            "payload": json.loads(row["payload_json"]),
            "evidence_refs": json.loads(row["evidence_refs_json"]),
            "created_at": row["created_at"],
            "supersedes_record_id": row["supersedes_record_id"],
        } for row in rows)
