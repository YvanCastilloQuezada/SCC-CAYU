"""Persistent Project Director records owned by SCC.

This module stores objectives and immutable published plan revisions in the
same SQLite database as the SCC core. It does not dispatch or execute tasks.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .errors import ConflictError, NotFoundError, ValidationError
from .models import new_id, utc_now
from .planning import DependencyPlanner, PlannedTask


@dataclass(frozen=True, slots=True)
class Objective:
    objective_id: str
    project_id: str
    title: str
    description: str
    status: str
    created_at: str


@dataclass(frozen=True, slots=True)
class BaselineRevision:
    baseline_id: str
    project_id: str
    revision: int
    status: str
    content: dict
    content_digest: str
    created_at: str
    created_by: str
    approval_ref: str | None
    approved_by: str | None
    approved_at: str | None


@dataclass(frozen=True, slots=True)
class PlanRevision:
    plan_id: str
    objective_id: str
    project_id: str
    revision: int
    status: str
    created_at: str
    published_at: str | None
    ordered_task_ids: tuple[str, ...]
    waves: tuple[tuple[str, ...], ...]
    dependency_count: int
    request_id: str | None = None


class ProjectDirectorStore:
    """Transactional persistence for SCC objectives and versioned plans."""

    DIRECTOR_SCHEMA_VERSION = 2

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database != ":memory:":
            Path(self.database).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database, timeout=10.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=10000")
        if self.database != ":memory:":
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=FULL")
        return conn

    def _initialize(self) -> None:
        with closing(self._connect()) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS director_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS objectives (
                    objective_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('ACTIVE','COMPLETED','CANCELLED')),
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_objectives_project
                    ON objectives(project_id, created_at);
                CREATE TABLE IF NOT EXISTS project_baseline_revisions (
                    baseline_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    revision INTEGER NOT NULL CHECK(revision > 0),
                    status TEXT NOT NULL CHECK(status IN ('DRAFT','APPROVED')),
                    content_json TEXT NOT NULL,
                    content_digest TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    approval_ref TEXT UNIQUE,
                    approved_by TEXT,
                    approved_at TEXT,
                    UNIQUE(project_id, revision),
                    CHECK(
                        (status='DRAFT' AND approval_ref IS NULL AND approved_by IS NULL AND approved_at IS NULL)
                        OR
                        (status='APPROVED' AND approval_ref IS NOT NULL AND approved_by IS NOT NULL AND approved_at IS NOT NULL)
                    )
                );
                CREATE INDEX IF NOT EXISTS idx_project_baselines_project
                    ON project_baseline_revisions(project_id, revision DESC);
                CREATE TRIGGER IF NOT EXISTS approved_project_baseline_immutable
                BEFORE UPDATE ON project_baseline_revisions
                WHEN OLD.status='APPROVED'
                BEGIN
                    SELECT RAISE(ABORT, 'approved project baseline is immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS approved_project_baseline_no_delete
                BEFORE DELETE ON project_baseline_revisions
                WHEN OLD.status='APPROVED'
                BEGIN
                    SELECT RAISE(ABORT, 'approved project baseline cannot be deleted');
                END;
                CREATE TABLE IF NOT EXISTS plan_revisions (
                    plan_id TEXT PRIMARY KEY,
                    objective_id TEXT NOT NULL REFERENCES objectives(objective_id),
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    request_id TEXT,
                    revision INTEGER NOT NULL CHECK(revision > 0),
                    status TEXT NOT NULL CHECK(status IN ('DRAFT','PUBLISHED')),
                    created_at TEXT NOT NULL,
                    published_at TEXT,
                    ordered_task_ids_json TEXT NOT NULL,
                    waves_json TEXT NOT NULL,
                    dependency_count INTEGER NOT NULL CHECK(dependency_count >= 0),
                    UNIQUE(objective_id, revision)
                );
                CREATE INDEX IF NOT EXISTS idx_plan_revisions_objective
                    ON plan_revisions(objective_id, revision DESC);
                CREATE TABLE IF NOT EXISTS plan_tasks (
                    plan_id TEXT NOT NULL REFERENCES plan_revisions(plan_id),
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    priority INTEGER NOT NULL CHECK(priority BETWEEN 0 AND 100),
                    PRIMARY KEY(plan_id, task_id)
                );
                CREATE TABLE IF NOT EXISTS plan_dependencies (
                    plan_id TEXT NOT NULL,
                    task_id TEXT NOT NULL,
                    depends_on_task_id TEXT NOT NULL,
                    PRIMARY KEY(plan_id, task_id, depends_on_task_id),
                    FOREIGN KEY(plan_id, task_id)
                        REFERENCES plan_tasks(plan_id, task_id),
                    FOREIGN KEY(plan_id, depends_on_task_id)
                        REFERENCES plan_tasks(plan_id, task_id),
                    CHECK(task_id <> depends_on_task_id)
                );
                CREATE TRIGGER IF NOT EXISTS published_plan_revision_immutable
                BEFORE UPDATE ON plan_revisions
                WHEN OLD.status = 'PUBLISHED'
                BEGIN
                    SELECT RAISE(ABORT, 'published plan revision is immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS published_plan_revision_no_delete
                BEFORE DELETE ON plan_revisions
                WHEN OLD.status = 'PUBLISHED'
                BEGIN
                    SELECT RAISE(ABORT, 'published plan revision cannot be deleted');
                END;
                CREATE TRIGGER IF NOT EXISTS published_plan_tasks_no_insert
                BEFORE INSERT ON plan_tasks
                WHEN (SELECT status FROM plan_revisions WHERE plan_id=NEW.plan_id) = 'PUBLISHED'
                BEGIN
                    SELECT RAISE(ABORT, 'published plan revision is immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS published_plan_tasks_no_update
                BEFORE UPDATE ON plan_tasks
                WHEN (SELECT status FROM plan_revisions WHERE plan_id=OLD.plan_id) = 'PUBLISHED'
                BEGIN
                    SELECT RAISE(ABORT, 'published plan revision is immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS published_plan_tasks_no_delete
                BEFORE DELETE ON plan_tasks
                WHEN (SELECT status FROM plan_revisions WHERE plan_id=OLD.plan_id) = 'PUBLISHED'
                BEGIN
                    SELECT RAISE(ABORT, 'published plan revision is immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS published_plan_dependencies_no_insert
                BEFORE INSERT ON plan_dependencies
                WHEN (SELECT status FROM plan_revisions WHERE plan_id=NEW.plan_id) = 'PUBLISHED'
                BEGIN
                    SELECT RAISE(ABORT, 'published plan revision is immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS published_plan_dependencies_no_update
                BEFORE UPDATE ON plan_dependencies
                WHEN (SELECT status FROM plan_revisions WHERE plan_id=OLD.plan_id) = 'PUBLISHED'
                BEGIN
                    SELECT RAISE(ABORT, 'published plan revision is immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS published_plan_dependencies_no_delete
                BEFORE DELETE ON plan_dependencies
                WHEN (SELECT status FROM plan_revisions WHERE plan_id=OLD.plan_id) = 'PUBLISHED'
                BEGIN
                    SELECT RAISE(ABORT, 'published plan revision is immutable');
                END;
            """)
            conn.execute(
                "INSERT OR IGNORE INTO director_meta(key,value) VALUES('schema_version',?)",
                (str(self.DIRECTOR_SCHEMA_VERSION),),
            )
            version = int(conn.execute(
                "SELECT value FROM director_meta WHERE key='schema_version'"
            ).fetchone()["value"])
            columns = {
                row["name"] for row in conn.execute(
                    "PRAGMA table_info(plan_revisions)"
                ).fetchall()
            }
            if version == 1:
                if "request_id" not in columns:
                    conn.execute("ALTER TABLE plan_revisions ADD COLUMN request_id TEXT")
                conn.execute(
                    "UPDATE director_meta SET value=? WHERE key='schema_version'",
                    (str(self.DIRECTOR_SCHEMA_VERSION),),
                )
                version = self.DIRECTOR_SCHEMA_VERSION
                columns.add("request_id")
            if version != self.DIRECTOR_SCHEMA_VERSION or "request_id" not in columns:
                raise RuntimeError(
                    f"Unsupported Project Director schema {version}; "
                    f"expected {self.DIRECTOR_SCHEMA_VERSION} with request_id binding"
                )

    @staticmethod
    def _objective(row: sqlite3.Row) -> Objective:
        return Objective(row["objective_id"], row["project_id"], row["title"],
                         row["description"], row["status"], row["created_at"])

    @staticmethod
    def _plan(row: sqlite3.Row) -> PlanRevision:
        return PlanRevision(
            row["plan_id"], row["objective_id"], row["project_id"],
            row["revision"], row["status"], row["created_at"],
            row["published_at"], tuple(json.loads(row["ordered_task_ids_json"])),
            tuple(tuple(wave) for wave in json.loads(row["waves_json"])),
            row["dependency_count"], row["request_id"],
        )

    @staticmethod
    def _baseline(row: sqlite3.Row) -> BaselineRevision:
        content = json.loads(row["content_json"])
        encoded = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        if digest != row["content_digest"]:
            raise RuntimeError("Persisted project baseline content digest mismatch")
        return BaselineRevision(
            row["baseline_id"], row["project_id"], row["revision"], row["status"],
            content, row["content_digest"], row["created_at"], row["created_by"],
            row["approval_ref"], row["approved_by"], row["approved_at"],
        )

    def create_baseline_revision(
        self, *, project_id: str, content: dict, created_by: str,
    ) -> BaselineRevision:
        """Persist a draft baseline revision in SCC's canonical Project Director store."""
        if not isinstance(project_id, str) or not project_id.strip():
            raise ValidationError("project_id cannot be empty")
        if not isinstance(created_by, str) or not created_by.strip():
            raise ValidationError("created_by cannot be empty")
        if not isinstance(content, dict):
            raise ValidationError("baseline content must be an object")
        try:
            encoded = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError):
            raise ValidationError("baseline content must be finite JSON-compatible data") from None
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        baseline = BaselineRevision(
            new_id("bln"), project_id.strip(), 0, "DRAFT", json.loads(encoded),
            digest, utc_now(), created_by.strip(), None, None, None,
        )
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT 1 FROM projects WHERE project_id=?", (baseline.project_id,)).fetchone() is None:
                raise NotFoundError(f"Project not found: {baseline.project_id}")
            revision = conn.execute(
                "SELECT COALESCE(MAX(revision),0)+1 AS next_revision FROM project_baseline_revisions WHERE project_id=?",
                (baseline.project_id,),
            ).fetchone()["next_revision"]
            conn.execute(
                """INSERT INTO project_baseline_revisions(
                    baseline_id,project_id,revision,status,content_json,content_digest,
                    created_at,created_by,approval_ref,approved_by,approved_at
                ) VALUES(?,?,?,'DRAFT',?,?,?,?,NULL,NULL,NULL)""",
                (baseline.baseline_id, baseline.project_id, revision, encoded, digest,
                 baseline.created_at, baseline.created_by),
            )
            self._event(conn, "project_baseline", baseline.baseline_id,
                        "project_baseline.created", {
                            "project_id": baseline.project_id, "revision": revision,
                            "content_digest": digest, "created_by": baseline.created_by,
                        })
            row = conn.execute(
                "SELECT * FROM project_baseline_revisions WHERE baseline_id=?",
                (baseline.baseline_id,),
            ).fetchone()
            conn.commit()
        return self._baseline(row)

    def approve_baseline_revision(
        self, *, project_id: str, baseline_id: str, approved_by: str,
    ) -> BaselineRevision:
        """Approve one exact draft baseline; approval is explicit and append-only."""
        if not all(isinstance(value, str) and value.strip()
                   for value in (project_id, baseline_id, approved_by)):
            raise ValidationError("project_id, baseline_id and approved_by are required")
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT * FROM project_baseline_revisions WHERE baseline_id=? AND project_id=?",
                (baseline_id.strip(), project_id.strip()),
            ).fetchone()
            if row is None:
                raise NotFoundError(f"Project baseline not found: {baseline_id}")
            if row["status"] == "APPROVED":
                if row["approved_by"] != approved_by.strip():
                    raise ConflictError("baseline was already approved by another principal")
                conn.commit()
                return self._baseline(row)
            approval_ref = new_id("blnapr")
            approved_at = utc_now()
            conn.execute(
                """UPDATE project_baseline_revisions
                   SET status='APPROVED',approval_ref=?,approved_by=?,approved_at=?
                   WHERE baseline_id=? AND project_id=? AND status='DRAFT'""",
                (approval_ref, approved_by.strip(), approved_at,
                 baseline_id.strip(), project_id.strip()),
            )
            self._event(conn, "project_baseline", baseline_id.strip(),
                        "project_baseline.approved", {
                            "project_id": project_id.strip(), "approval_ref": approval_ref,
                            "approved_by": approved_by.strip(),
                        })
            updated = conn.execute(
                "SELECT * FROM project_baseline_revisions WHERE baseline_id=?",
                (baseline_id.strip(),),
            ).fetchone()
            conn.commit()
        return self._baseline(updated)

    def get_approved_baseline(
        self, *, project_id: str, baseline_id: str,
    ) -> BaselineRevision:
        """Return only the approved baseline bound to the requested project."""
        if not all(isinstance(value, str) and value.strip()
                   for value in (project_id, baseline_id)):
            raise ValidationError("project_id and baseline_id are required")
        with closing(self._connect()) as conn:
            row = conn.execute(
                """SELECT * FROM project_baseline_revisions
                   WHERE project_id=? AND baseline_id=? AND status='APPROVED'""",
                (project_id.strip(), baseline_id.strip()),
            ).fetchone()
        if row is None:
            raise NotFoundError(f"Approved project baseline not found: {baseline_id}")
        return self._baseline(row)

    def create_objective(self, project_id: str, title: str,
                         description: str = "") -> Objective:
        if not title or not title.strip():
            raise ValidationError("Objective title cannot be empty")
        objective = Objective(new_id("obj"), project_id, title.strip(),
                              description, "ACTIVE", utc_now())
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT 1 FROM projects WHERE project_id=?",
                            (project_id,)).fetchone() is None:
                raise NotFoundError(f"Project not found: {project_id}")
            conn.execute(
                "INSERT INTO objectives VALUES(?,?,?,?,?,?)",
                (objective.objective_id, objective.project_id, objective.title,
                 objective.description, objective.status, objective.created_at),
            )
            self._event(conn, "objective", objective.objective_id,
                        "objective.created", {"project_id": project_id})
            conn.commit()
        return objective

    def get_objective(self, objective_id: str) -> Objective:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM objectives WHERE objective_id=?",
                               (objective_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"Objective not found: {objective_id}")
        return self._objective(row)

    def list_objectives(self, project_id: str, *, limit: int = 100,
                        offset: int = 0) -> list[Objective]:
        self._validate_page(limit, offset)
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """SELECT * FROM objectives WHERE project_id=?
                   ORDER BY created_at, objective_id LIMIT ? OFFSET ?""",
                (project_id, limit, offset),
            ).fetchall()
        return [self._objective(row) for row in rows]

    def create_plan_revision(
        self,
        objective_id: str,
        tasks: Iterable[PlannedTask],
        *,
        request_id: str | None = None,
    ) -> PlanRevision:
        if request_id is not None:
            if (
                not isinstance(request_id, str) or not request_id.strip()
                or len(request_id) > 128
            ):
                raise ValidationError("request_id must contain 1..128 characters when supplied")
            request_id = request_id.strip()
        task_list = tuple(tasks)
        if not task_list:
            raise ValidationError("A plan revision must contain at least one task")
        plan = DependencyPlanner.build(task_list)
        task_ids = tuple(item.task_id for item in task_list)
        plan_id = new_id("pln")
        created_at = utc_now()
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            objective = conn.execute(
                "SELECT project_id FROM objectives WHERE objective_id=?",
                (objective_id,),
            ).fetchone()
            if objective is None:
                raise NotFoundError(f"Objective not found: {objective_id}")
            project_id = objective["project_id"]
            if request_id is not None:
                try:
                    intake = conn.execute(
                        """SELECT lifecycle_route,status FROM scc_project_intakes
                           WHERE project_id=? AND request_id=?""",
                        (project_id, request_id),
                    ).fetchone()
                except sqlite3.OperationalError:
                    raise ValidationError(
                        "request-scoped plan requires a persisted SCC project intake"
                    ) from None
                if (
                    intake is None
                    or intake["status"] != "ROUTE_SELECTED"
                    or intake["lifecycle_route"] not in {"A", "B", "C"}
                ):
                    raise ValidationError(
                        "request-scoped plan requires a route-selected SCC intake for the same project"
                    )
            placeholders = ",".join("?" for _ in task_ids)
            rows = conn.execute(
                f"SELECT task_id,project_id FROM tasks WHERE task_id IN ({placeholders})",
                task_ids,
            ).fetchall()
            found = {row["task_id"]: row["project_id"] for row in rows}
            missing = sorted(set(task_ids) - found.keys())
            if missing:
                raise NotFoundError("Plan references unknown SCC tasks: " + ", ".join(missing))
            foreign = sorted(task_id for task_id, owner in found.items()
                             if owner != project_id)
            if foreign:
                raise ValidationError(
                    "Plan tasks must belong to the objective project: " + ", ".join(foreign)
                )
            revision = conn.execute(
                "SELECT COALESCE(MAX(revision),0)+1 AS next_revision "
                "FROM plan_revisions WHERE objective_id=?",
                (objective_id,),
            ).fetchone()["next_revision"]
            conn.execute(
                """INSERT INTO plan_revisions(
                    plan_id,objective_id,project_id,request_id,revision,status,created_at,
                    published_at,ordered_task_ids_json,waves_json,dependency_count
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (plan_id, objective_id, project_id, request_id, revision, "DRAFT", created_at,
                 None, json.dumps(plan.ordered_task_ids),
                 json.dumps(plan.waves), plan.dependency_count),
            )
            for item in task_list:
                conn.execute(
                    "INSERT INTO plan_tasks(plan_id,task_id,priority) VALUES(?,?,?)",
                    (plan_id, item.task_id, item.priority),
                )
            for item in task_list:
                for dependency in item.depends_on:
                    conn.execute(
                        """INSERT INTO plan_dependencies(
                            plan_id,task_id,depends_on_task_id
                        ) VALUES(?,?,?)""",
                        (plan_id, item.task_id, dependency),
                    )
            self._event(conn, "plan_revision", plan_id, "plan_revision.created",
                        {"objective_id": objective_id, "request_id": request_id,
                         "revision": revision, "task_count": len(task_list)})
            row = conn.execute("SELECT * FROM plan_revisions WHERE plan_id=?",
                               (plan_id,)).fetchone()
            conn.commit()
        return self._plan(row)

    def publish_plan_revision(self, plan_id: str) -> PlanRevision:
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM plan_revisions WHERE plan_id=?",
                               (plan_id,)).fetchone()
            if row is None:
                raise NotFoundError(f"Plan revision not found: {plan_id}")
            if row["status"] == "PUBLISHED":
                conn.commit()
                return self._plan(row)
            published_at = utc_now()
            conn.execute(
                "UPDATE plan_revisions SET status='PUBLISHED',published_at=? WHERE plan_id=?",
                (published_at, plan_id),
            )
            self._event(conn, "plan_revision", plan_id, "plan_revision.published",
                        {"revision": row["revision"]})
            updated = conn.execute("SELECT * FROM plan_revisions WHERE plan_id=?",
                                    (plan_id,)).fetchone()
            conn.commit()
        return self._plan(updated)

    def get_plan_revision(self, plan_id: str) -> PlanRevision:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM plan_revisions WHERE plan_id=?",
                               (plan_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"Plan revision not found: {plan_id}")
        return self._plan(row)

    def list_plan_revisions(self, objective_id: str, *, limit: int = 100,
                            offset: int = 0) -> list[PlanRevision]:
        self._validate_page(limit, offset)
        with closing(self._connect()) as conn:
            if conn.execute(
                "SELECT 1 FROM objectives WHERE objective_id=?", (objective_id,)
            ).fetchone() is None:
                raise NotFoundError(f"Objective not found: {objective_id}")
            rows = conn.execute(
                """SELECT * FROM plan_revisions WHERE objective_id=?
                   ORDER BY revision DESC LIMIT ? OFFSET ?""",
                (objective_id, limit, offset),
            ).fetchall()
        return [self._plan(row) for row in rows]

    def get_plan_tasks(self, plan_id: str) -> tuple[PlannedTask, ...]:
        with closing(self._connect()) as conn:
            plan = conn.execute(
                "SELECT ordered_task_ids_json FROM plan_revisions WHERE plan_id=?",
                (plan_id,),
            ).fetchone()
            if plan is None:
                raise NotFoundError(f"Plan revision not found: {plan_id}")
            rows = conn.execute(
                """SELECT pt.task_id,pt.priority,pd.depends_on_task_id
                   FROM plan_tasks pt LEFT JOIN plan_dependencies pd
                   ON pd.plan_id=pt.plan_id AND pd.task_id=pt.task_id
                   WHERE pt.plan_id=? ORDER BY pt.task_id,pd.depends_on_task_id""",
                (plan_id,),
            ).fetchall()
        dependencies: dict[str, list[str]] = {}
        priorities: dict[str, int] = {}
        for row in rows:
            priorities[row["task_id"]] = row["priority"]
            dependencies.setdefault(row["task_id"], [])
            if row["depends_on_task_id"] is not None:
                dependencies[row["task_id"]].append(row["depends_on_task_id"])
        ordered_ids = json.loads(plan["ordered_task_ids_json"])
        if set(ordered_ids) != set(priorities) or len(ordered_ids) != len(priorities):
            raise RuntimeError("Persisted plan task order does not match task records")
        return tuple(
            PlannedTask(task_id, tuple(dependencies[task_id]), priorities[task_id])
            for task_id in ordered_ids
        )

    def plan_revision_digest(self, plan_id: str) -> str:
        """Return a deterministic SHA-256 for the exact persisted plan revision."""
        plan = self.get_plan_revision(plan_id)
        tasks = self.get_plan_tasks(plan_id)
        payload = {
            "contract": "scc.project_director.plan_revision_digest.v1",
            "plan_id": plan.plan_id,
            "objective_id": plan.objective_id,
            "project_id": plan.project_id,
            "revision": plan.revision,
            "status": plan.status,
            "ordered_task_ids": list(plan.ordered_task_ids),
            "waves": [list(wave) for wave in plan.waves],
            "dependency_count": plan.dependency_count,
            "tasks": [
                {"task_id": item.task_id, "depends_on": list(item.depends_on),
                 "priority": item.priority}
                for item in tasks
            ],
        }
        if plan.request_id is not None:
            payload["request_id"] = plan.request_id
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    def list_execution_observations(
        self, project_id: str, task_id: str, *, limit: int = 250, offset: int = 0,
        after_projected_at: str | None = None, after_session_id: str | None = None,
        after_sequence: int | None = None, after_runtime_execution_id: str | None = None,
    ) -> tuple[dict, ...]:
        """Read task-scoped CAYU evidence without mutating objectives or plans.

        The projection ledger is owned by the canonical SCC SQLiteStore and
        shares this database. Absence of that schema is treated as no available
        integration, not as permission to fall back to an unscoped event scan.
        """
        if not isinstance(project_id, str) or not project_id.strip():
            raise ValidationError("project_id cannot be empty")
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValidationError("task_id cannot be empty")
        self._validate_page(limit, offset)
        cursor_values = (after_projected_at, after_session_id, after_sequence, after_runtime_execution_id)
        if any(value is None for value in cursor_values) and not all(value is None for value in cursor_values):
            raise ValidationError("all observation cursor fields must be supplied together")
        if after_sequence is not None and (type(after_sequence) is not int or after_sequence < 0):
            raise ValidationError("after_sequence must be a non-negative integer")
        with closing(self._connect()) as conn:
            if conn.execute(
                "SELECT 1 FROM projects WHERE project_id=?", (project_id,)
            ).fetchone() is None:
                raise NotFoundError(f"Project not found: {project_id}")
            table = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' "
                "AND name='cayu_event_projection'"
            ).fetchone()
            if table is None:
                return ()
            query = """SELECT runtime_execution_id,session_id,sequence,event_id,
                               payload_digest,payload_json,projected_at
                        FROM cayu_event_projection
                        WHERE project_id=? AND task_id=?"""
            params: list = [project_id, task_id]
            if after_projected_at is not None:
                query += """ AND (projected_at > ?
                    OR (projected_at = ? AND session_id > ?)
                    OR (projected_at = ? AND session_id = ? AND sequence > ?)
                    OR (projected_at = ? AND session_id = ? AND sequence = ? AND runtime_execution_id > ?))"""
                params.extend([after_projected_at, after_projected_at, after_session_id,
                               after_projected_at, after_session_id, after_sequence,
                               after_projected_at, after_session_id, after_sequence, after_runtime_execution_id])
                query += " ORDER BY projected_at,session_id,sequence,runtime_execution_id LIMIT ?"
                params.append(limit)
            else:
                query += " ORDER BY projected_at,session_id,sequence LIMIT ? OFFSET ?"
                params.extend([limit, offset])
            rows = conn.execute(query, params).fetchall()
        return tuple({
            "runtime_execution_id": row["runtime_execution_id"],
            "session_id": row["session_id"],
            "sequence": row["sequence"],
            "event_id": row["event_id"],
            "payload_digest": row["payload_digest"],
            "event": json.loads(row["payload_json"]),
            "projected_at": row["projected_at"],
        } for row in rows)

    @staticmethod
    def _validate_page(limit: int, offset: int) -> None:
        if not 1 <= limit <= 500:
            raise ValidationError("limit must be between 1 and 500")
        if offset < 0:
            raise ValidationError("offset cannot be negative")

    @staticmethod
    def _event(conn: sqlite3.Connection, aggregate_type: str,
               aggregate_id: str, event_type: str, payload: dict) -> None:
        conn.execute(
            """INSERT INTO audit_events(
                event_id,aggregate_type,aggregate_id,event_type,occurred_at,payload_json
            ) VALUES(?,?,?,?,?,?)""",
            (new_id("evt"), aggregate_type, aggregate_id, event_type, utc_now(),
             json.dumps(payload, sort_keys=True, ensure_ascii=False)),
        )