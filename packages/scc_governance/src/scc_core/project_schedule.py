"""Versioned, append-only Project Director schedules in the canonical SCC DB."""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .errors import ConflictError, NotFoundError, ValidationError
from .models import new_id, utc_now
from .project_director import ProjectDirectorStore
from .project_director_contracts import ScheduleEntry, validate_schedule_revision


@dataclass(frozen=True, slots=True)
class PersistedScheduleRevision:
    schedule_id: str
    project_id: str
    plan_id: str
    revision: int
    status: str
    entries: tuple[ScheduleEntry, ...]
    created_at: str
    published_at: str | None
    supersedes_schedule_id: str | None


class ProjectScheduleStore:
    """Immutable schedule revisions; uses existing SCC projects and plan tasks."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        ProjectDirectorStore(self.database)
        with closing(self._connect()) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS project_schedule_revisions (
                    schedule_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    plan_id TEXT NOT NULL REFERENCES plan_revisions(plan_id),
                    revision INTEGER NOT NULL CHECK(revision > 0),
                    status TEXT NOT NULL CHECK(status IN ('DRAFT','PUBLISHED','SUPERSEDED')),
                    entries_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    published_at TEXT,
                    supersedes_schedule_id TEXT REFERENCES project_schedule_revisions(schedule_id),
                    UNIQUE(plan_id, revision)
                );
                CREATE INDEX IF NOT EXISTS idx_project_schedule_scope
                    ON project_schedule_revisions(project_id,plan_id,revision DESC);
                CREATE TRIGGER IF NOT EXISTS published_schedule_no_update
                BEFORE UPDATE ON project_schedule_revisions
                WHEN OLD.status='PUBLISHED'
                BEGIN SELECT RAISE(ABORT,'published schedule revision is immutable'); END;
                CREATE TRIGGER IF NOT EXISTS published_schedule_no_delete
                BEFORE DELETE ON project_schedule_revisions
                WHEN OLD.status='PUBLISHED'
                BEGIN SELECT RAISE(ABORT,'published schedule revision cannot be deleted'); END;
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
    def _record(row: sqlite3.Row) -> PersistedScheduleRevision:
        raw = json.loads(row["entries_json"])
        entries = tuple(ScheduleEntry(**item) for item in raw)
        return PersistedScheduleRevision(
            row["schedule_id"], row["project_id"], row["plan_id"],
            row["revision"], row["status"], entries, row["created_at"],
            row["published_at"], row["supersedes_schedule_id"],
        )

    def create_revision(
        self, *, project_id: str, plan_id: str,
        entries: Iterable[ScheduleEntry],
        supersedes_schedule_id: str | None = None,
    ) -> PersistedScheduleRevision:
        entries = tuple(entries)
        if not entries:
            raise ValidationError("A schedule revision must contain at least one entry")
        director = ProjectDirectorStore(self.database)
        plan = director.get_plan_revision(plan_id)
        if plan.project_id != project_id:
            raise ValidationError("schedule project_id does not match plan project")
        if plan.status != "PUBLISHED":
            raise ValidationError("a schedule requires a published plan revision")
        try:
            validate_schedule_revision(
                project_id=project_id, plan_id=plan_id,
                task_ids=set(plan.ordered_task_ids), entries=entries, status="DRAFT",
            )
        except ValueError as exc:
            raise ValidationError(str(exc)) from None
        encoded = json.dumps([asdict(item) for item in entries],
                             sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            if supersedes_schedule_id:
                previous = conn.execute(
                    "SELECT * FROM project_schedule_revisions WHERE schedule_id=?",
                    (supersedes_schedule_id,),
                ).fetchone()
                if previous is None:
                    raise NotFoundError("superseded schedule revision not found")
                if previous["project_id"] != project_id or previous["plan_id"] != plan_id:
                    raise ValidationError("superseded schedule must belong to the same project and plan")
                if previous["status"] != "PUBLISHED":
                    raise ConflictError("only a published schedule can be superseded")
            revision = conn.execute(
                "SELECT COALESCE(MAX(revision),0)+1 AS n FROM project_schedule_revisions WHERE plan_id=?",
                (plan_id,),
            ).fetchone()["n"]
            record = PersistedScheduleRevision(
                new_id("sch"), project_id, plan_id, revision, "DRAFT",
                entries, utc_now(), None, supersedes_schedule_id,
            )
            conn.execute(
                """INSERT INTO project_schedule_revisions
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (record.schedule_id, project_id, plan_id, revision, "DRAFT",
                 encoded, record.created_at, None, supersedes_schedule_id),
            )
            conn.commit()
        return record

    def publish(self, schedule_id: str) -> PersistedScheduleRevision:
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT * FROM project_schedule_revisions WHERE schedule_id=?",
                (schedule_id,),
            ).fetchone()
            if row is None:
                raise NotFoundError("schedule revision not found")
            if row["status"] == "PUBLISHED":
                conn.commit()
                return self._record(row)
            if row["status"] != "DRAFT":
                raise ConflictError("only draft schedules can be published")
            published_at = utc_now()
            conn.execute(
                "UPDATE project_schedule_revisions SET status='PUBLISHED',published_at=? WHERE schedule_id=?",
                (published_at, schedule_id),
            )
            updated = conn.execute(
                "SELECT * FROM project_schedule_revisions WHERE schedule_id=?",
                (schedule_id,),
            ).fetchone()
            conn.commit()
        return self._record(updated)

    def get(self, schedule_id: str) -> PersistedScheduleRevision:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM project_schedule_revisions WHERE schedule_id=?",
                (schedule_id,),
            ).fetchone()
        if row is None:
            raise NotFoundError("schedule revision not found")
        return self._record(row)

    def latest_published(self, project_id: str, plan_id: str) -> PersistedScheduleRevision | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                """SELECT * FROM project_schedule_revisions
                   WHERE project_id=? AND plan_id=? AND status='PUBLISHED'
                   ORDER BY revision DESC LIMIT 1""",
                (project_id, plan_id),
            ).fetchone()
        return self._record(row) if row else None

    def list_revisions(self, project_id: str, plan_id: str) -> tuple[PersistedScheduleRevision, ...]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """SELECT * FROM project_schedule_revisions
                   WHERE project_id=? AND plan_id=? ORDER BY revision""",
                (project_id, plan_id),
            ).fetchall()
        return tuple(self._record(row) for row in rows)
