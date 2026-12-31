"""SQLite-backed canonical store for SCC's first vertical slice.

SQLite is the source of truth here. Runtime state is stored only as a
correlated observation; it never overwrites SCC's project/task authority.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from typing import Any

from .errors import ConflictError, InvalidTransitionError, NotFoundError, ValidationError
from .models import (
    Operation,
    OperationRequest,
    OperationStatus,
    Project,
    Task,
    TaskStatus,
    new_id,
    utc_now,
)

_ALLOWED_OPERATION_TRANSITIONS: dict[OperationStatus, set[OperationStatus]] = {
    OperationStatus.ACCEPTED: {
        OperationStatus.QUEUED, OperationStatus.RUNNING,
        OperationStatus.WAITING_APPROVAL, OperationStatus.WAITING_INPUT,
        OperationStatus.SUCCEEDED, OperationStatus.FAILED,
        OperationStatus.TIMED_OUT, OperationStatus.INTERRUPTED,
        OperationStatus.CANCELLED, OperationStatus.UNKNOWN,
    },
    OperationStatus.QUEUED: {
        OperationStatus.RUNNING, OperationStatus.CANCEL_REQUESTED,
        OperationStatus.FAILED, OperationStatus.INTERRUPTED, OperationStatus.UNKNOWN,
    },
    OperationStatus.RUNNING: {
        OperationStatus.WAITING_APPROVAL, OperationStatus.WAITING_INPUT,
        OperationStatus.PAUSE_REQUESTED, OperationStatus.CANCEL_REQUESTED,
        OperationStatus.SUCCEEDED, OperationStatus.FAILED,
        OperationStatus.TIMED_OUT, OperationStatus.INTERRUPTED, OperationStatus.UNKNOWN,
    },
    OperationStatus.WAITING_APPROVAL: {
        OperationStatus.QUEUED, OperationStatus.CANCELLED, OperationStatus.FAILED,
        OperationStatus.UNKNOWN,
    },
    OperationStatus.WAITING_INPUT: {
        OperationStatus.QUEUED, OperationStatus.CANCELLED, OperationStatus.FAILED,
        OperationStatus.UNKNOWN,
    },
    OperationStatus.PAUSE_REQUESTED: {
        OperationStatus.PAUSED, OperationStatus.RUNNING, OperationStatus.FAILED,
        OperationStatus.UNKNOWN,
    },
    OperationStatus.PAUSED: {
        OperationStatus.QUEUED, OperationStatus.CANCEL_REQUESTED,
        OperationStatus.FAILED, OperationStatus.UNKNOWN,
    },
    OperationStatus.CANCEL_REQUESTED: {
        OperationStatus.CANCELLED, OperationStatus.RUNNING,
        OperationStatus.FAILED, OperationStatus.UNKNOWN,
    },
    OperationStatus.UNKNOWN: {
        OperationStatus.QUEUED, OperationStatus.RUNNING, OperationStatus.CANCELLED,
        OperationStatus.FAILED, OperationStatus.SUCCEEDED,
    },
    OperationStatus.INTERRUPTED: {
        OperationStatus.QUEUED, OperationStatus.RUNNING,
        OperationStatus.CANCELLED, OperationStatus.FAILED, OperationStatus.UNKNOWN,
    },
    OperationStatus.SUCCEEDED: set(),
    OperationStatus.FAILED: set(),
    OperationStatus.TIMED_OUT: set(),
    OperationStatus.CANCELLED: set(),
}


class SQLiteStore:
    SCHEMA_VERSION = 1

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database != ":memory:":
            Path(self.database).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database, timeout=10.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 10000")
        if self.database != ":memory:":
            for attempt in range(20):
                try:
                    conn.execute("PRAGMA journal_mode = WAL")
                    break
                except sqlite3.OperationalError as exc:
                    if "locked" not in str(exc).lower() or attempt == 19:
                        raise
                    time.sleep(0.05 * (attempt + 1))
            conn.execute("PRAGMA synchronous = FULL")
        return conn

    def _initialize(self) -> None:
        with closing(self._connect()) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS schema_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    status TEXT NOT NULL,
                    priority INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_tasks_project ON tasks(project_id);
                CREATE TABLE IF NOT EXISTS intake_requests (
                    request_id TEXT PRIMARY KEY,
                    idempotency_key TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    source TEXT NOT NULL,
                    description TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status = 'RECEIVED'),
                    project_id TEXT REFERENCES projects(project_id),
                    created_at TEXT NOT NULL,
                    UNIQUE(actor_id, idempotency_key)
                );
                CREATE INDEX IF NOT EXISTS idx_intake_requests_created
                    ON intake_requests(created_at, request_id);
                CREATE TABLE IF NOT EXISTS operations (
                    operation_id TEXT PRIMARY KEY,
                    idempotency_key TEXT NOT NULL,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    actor_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    status TEXT NOT NULL,
                    runtime_name TEXT,
                    runtime_execution_id TEXT,
                    error_code TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(project_id, idempotency_key)
                );
                CREATE INDEX IF NOT EXISTS idx_operations_status ON operations(status);
                CREATE INDEX IF NOT EXISTS idx_operations_runtime_execution_id
                    ON operations(runtime_execution_id);
                CREATE TABLE IF NOT EXISTS audit_events (
                    event_id TEXT PRIMARY KEY,
                    aggregate_type TEXT NOT NULL,
                    aggregate_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_events_aggregate
                    ON audit_events(aggregate_type, aggregate_id, occurred_at);
                CREATE TABLE IF NOT EXISTS governance_resource_decisions (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    decision_id TEXT NOT NULL UNIQUE,
                    request_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    issuer TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    resource_type TEXT NOT NULL CHECK(resource_type IN (
                        'project_profile_revision', 'preparation_bundle_revision',
                        'prompt_validation_policy_revision'
                    )),
                    resource_id TEXT NOT NULL,
                    revision INTEGER NOT NULL CHECK(revision > 0),
                    content_digest TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN ('APPROVE', 'REJECT', 'REVOKE')),
                    policy_ref TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT,
                    revokes_decision_id TEXT,
                    decision_digest TEXT NOT NULL,
                    UNIQUE(principal_id, request_id),
                    FOREIGN KEY(revokes_decision_id) REFERENCES governance_resource_decisions(decision_id)
                );
                CREATE INDEX IF NOT EXISTS idx_governance_resource_decisions_resource
                    ON governance_resource_decisions(
                        project_id, resource_type, resource_id, revision, sequence
                    );
                CREATE TRIGGER IF NOT EXISTS governance_resource_decisions_no_update
                    BEFORE UPDATE ON governance_resource_decisions
                    BEGIN
                        SELECT RAISE(ABORT, 'governance decisions are append-only');
                    END;
                CREATE TRIGGER IF NOT EXISTS governance_resource_decisions_no_delete
                    BEFORE DELETE ON governance_resource_decisions
                    BEGIN
                        SELECT RAISE(ABORT, 'governance decisions are append-only');
                    END;
                CREATE TABLE IF NOT EXISTS cayu_event_projection (
                    runtime_execution_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    sequence INTEGER NOT NULL CHECK(sequence > 0),
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    event_id TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    projected_at TEXT NOT NULL,
                    PRIMARY KEY(runtime_execution_id, session_id, sequence),
                    UNIQUE(runtime_execution_id, session_id, event_id)
                );
                CREATE INDEX IF NOT EXISTS idx_cayu_event_projection_project_task
                    ON cayu_event_projection(project_id, task_id, projected_at);
            """)
            # Upgrade the append-only decision ledger CHECK constraint without
            # losing existing decisions or revocation self-references.
            decision_schema = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name='governance_resource_decisions'"
            ).fetchone()
            decision_sql = "" if decision_schema is None else decision_schema["sql"]
            if "prompt_validation_policy_revision" not in decision_sql:
                conn.execute("PRAGMA foreign_keys=OFF")
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("""
                    CREATE TABLE governance_resource_decisions_v2 (
                        sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                        decision_id TEXT NOT NULL UNIQUE,
                        request_id TEXT NOT NULL,
                        principal_id TEXT NOT NULL,
                        issuer TEXT NOT NULL,
                        project_id TEXT NOT NULL,
                        resource_type TEXT NOT NULL CHECK(resource_type IN (
                            'project_profile_revision', 'preparation_bundle_revision',
                            'prompt_validation_policy_revision'
                        )),
                        resource_id TEXT NOT NULL,
                        revision INTEGER NOT NULL CHECK(revision > 0),
                        content_digest TEXT NOT NULL,
                        decision TEXT NOT NULL CHECK(decision IN ('APPROVE', 'REJECT', 'REVOKE')),
                        policy_ref TEXT NOT NULL,
                        reason TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        expires_at TEXT,
                        revokes_decision_id TEXT,
                        decision_digest TEXT NOT NULL,
                        UNIQUE(principal_id, request_id),
                        FOREIGN KEY(revokes_decision_id) REFERENCES governance_resource_decisions_v2(decision_id)
                    )
                """)
                conn.execute("""
                    INSERT INTO governance_resource_decisions_v2(
                        sequence, decision_id, request_id, principal_id, issuer,
                        project_id, resource_type, resource_id, revision, content_digest,
                        decision, policy_ref, reason, created_at, expires_at,
                        revokes_decision_id, decision_digest
                    )
                    SELECT sequence, decision_id, request_id, principal_id, issuer,
                        project_id, resource_type, resource_id, revision, content_digest,
                        decision, policy_ref, reason, created_at, expires_at,
                        revokes_decision_id, decision_digest
                    FROM governance_resource_decisions
                """)
                conn.execute("DROP TABLE governance_resource_decisions")
                conn.execute("ALTER TABLE governance_resource_decisions_v2 RENAME TO governance_resource_decisions")
                conn.execute("""
                    CREATE INDEX idx_governance_resource_decisions_resource
                    ON governance_resource_decisions(
                        project_id, resource_type, resource_id, revision, sequence
                    )
                """)
                conn.execute("""
                    CREATE TRIGGER governance_resource_decisions_no_update
                    BEFORE UPDATE ON governance_resource_decisions
                    BEGIN
                        SELECT RAISE(ABORT, 'governance decisions are append-only');
                    END
                """)
                conn.execute("""
                    CREATE TRIGGER governance_resource_decisions_no_delete
                    BEFORE DELETE ON governance_resource_decisions
                    BEGIN
                        SELECT RAISE(ABORT, 'governance decisions are append-only');
                    END
                """)
                if conn.execute("PRAGMA foreign_key_check").fetchall():
                    raise RuntimeError("governance decision migration failed foreign_key_check")
                conn.commit()
                conn.execute("PRAGMA foreign_keys=ON")
            conn.execute(
                "INSERT OR IGNORE INTO schema_meta(key, value) VALUES('schema_version', ?)",
                (str(self.SCHEMA_VERSION),),
            )
            version = conn.execute(
                "SELECT value FROM schema_meta WHERE key='schema_version'"
            ).fetchone()["value"]
            if int(version) != self.SCHEMA_VERSION:
                raise RuntimeError(
                    f"Unsupported database schema {version}; expected {self.SCHEMA_VERSION}"
                )

    @staticmethod
    def digest_payload(payload: dict[str, Any]) -> str:
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    @staticmethod
    def _validate_intake_request(payload: dict[str, Any]) -> dict[str, Any]:
        """Validate an intake envelope; receipt never grants execution authority."""
        if not isinstance(payload, dict):
            raise ValidationError("intake request must be an object")
        required = {"request_id", "idempotency_key", "actor_id", "source", "description"}
        allowed = required | {"project_id", "metadata"}
        if not required.issubset(payload) or set(payload) - allowed:
            raise ValidationError("intake request has missing or unsupported fields")
        for field in ("request_id", "idempotency_key", "actor_id", "source", "description"):
            value = payload[field]
            if not isinstance(value, str) or not value.strip() or len(value) > 4096:
                raise ValidationError(f"{field} must be a non-empty bounded string")
        project_id = payload.get("project_id")
        if project_id is not None and (
            not isinstance(project_id, str) or not project_id.strip()
        ):
            raise ValidationError("project_id must be null or a non-empty string")
        metadata = payload.get("metadata", {})
        if not isinstance(metadata, dict):
            raise ValidationError("metadata must be an object")
        try:
            json.dumps(metadata, sort_keys=True, ensure_ascii=False)
        except (TypeError, ValueError) as exc:
            raise ValidationError("metadata must be JSON serializable") from exc
        return {
            "request_id": payload["request_id"].strip(),
            "idempotency_key": payload["idempotency_key"].strip(),
            "actor_id": payload["actor_id"].strip(),
            "source": payload["source"].strip(),
            "description": payload["description"].strip(),
            "project_id": project_id.strip() if isinstance(project_id, str) else None,
            "metadata": metadata,
        }

    def receive_intake_request(self, payload: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        """Persist one request exactly once; an exact retry is a read-only replay."""
        record = self._validate_intake_request(payload)
        digest = self.digest_payload(record)
        created_at = utc_now()
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute(
                "SELECT * FROM intake_requests WHERE actor_id=? AND idempotency_key=?",
                (record["actor_id"], record["idempotency_key"]),
            ).fetchone()
            if existing is not None:
                existing_record = self._intake_request(existing)
                if existing_record["payload_digest"] != digest:
                    raise ConflictError(
                        "intake idempotency key was reused with different request content"
                    )
                conn.commit()
                return existing_record, False
            request_id_owner = conn.execute(
                "SELECT actor_id, idempotency_key FROM intake_requests WHERE request_id=?",
                (record["request_id"],),
            ).fetchone()
            if request_id_owner is not None:
                raise ConflictError("intake request_id is already bound to another request")
            if record["project_id"] is not None:
                project = conn.execute(
                    "SELECT project_id FROM projects WHERE project_id=?",
                    (record["project_id"],),
                ).fetchone()
                if project is None:
                    raise NotFoundError(f"Project not found: {record['project_id']}")
            conn.execute(
                """INSERT INTO intake_requests(
                    request_id, idempotency_key, actor_id, source, description,
                    payload_json, payload_digest, status, project_id, created_at
                ) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    record["request_id"], record["idempotency_key"], record["actor_id"],
                    record["source"], record["description"],
                    json.dumps(record, sort_keys=True, ensure_ascii=False),
                    digest, "RECEIVED", record["project_id"], created_at,
                ),
            )
            self._insert_event(
                conn, "intake_request", record["request_id"], "intake.request.received",
                {"request_id": record["request_id"], "actor_id": record["actor_id"],
                 "source": record["source"], "payload_digest": digest,
                 "status": "RECEIVED", "execution_authorized": False},
            )
            row = conn.execute(
                "SELECT * FROM intake_requests WHERE request_id=?",
                (record["request_id"],),
            ).fetchone()
            conn.commit()
            return self._intake_request(row), True

    def get_intake_request(self, request_id: str) -> dict[str, Any]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValidationError("request_id must be a non-empty string")
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM intake_requests WHERE request_id=?",
                (request_id.strip(),),
            ).fetchone()
        if row is None:
            raise NotFoundError(f"Intake request not found: {request_id}")
        result = self._intake_request(row)
        stored_payload = json.loads(row["payload_json"])
        if self.digest_payload(stored_payload) != result["payload_digest"]:
            raise ValidationError("persisted intake request digest is invalid")
        return result

    @staticmethod
    def _intake_request(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "request_id": row["request_id"],
            "idempotency_key": row["idempotency_key"],
            "actor_id": row["actor_id"],
            "source": row["source"],
            "description": row["description"],
            "payload": json.loads(row["payload_json"]),
            "payload_digest": row["payload_digest"],
            "status": row["status"],
            "project_id": row["project_id"],
            "created_at": row["created_at"],
            "execution_authorized": False,
        }

    def create_project(self, name: str, description: str = "") -> Project:
        if not name.strip():
            raise ValidationError("Project name cannot be empty")
        project = Project(new_id("prj"), name.strip(), description, "ACTIVE", utc_now())
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "INSERT INTO projects VALUES(?,?,?,?,?)",
                (project.project_id, project.name, project.description,
                 project.status, project.created_at),
            )
            self._insert_event(conn, "project", project.project_id, "project.created",
                               {"name": project.name})
            conn.commit()
        return project

    def create_task(
        self, project_id: str, title: str, description: str = "", priority: int = 50
    ) -> Task:
        if not title.strip():
            raise ValidationError("Task title cannot be empty")
        if not 0 <= priority <= 100:
            raise ValidationError("Priority must be between 0 and 100")
        task = Task(new_id("tsk"), project_id, title.strip(), description,
                    TaskStatus.BACKLOG, priority, utc_now())
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT 1 FROM projects WHERE project_id=?",
                            (project_id,)).fetchone() is None:
                raise NotFoundError(f"Project not found: {project_id}")
            conn.execute(
                "INSERT INTO tasks VALUES(?,?,?,?,?,?,?)",
                (task.task_id, task.project_id, task.title, task.description,
                 task.status.value, task.priority, task.created_at),
            )
            self._insert_event(conn, "task", task.task_id, "task.created",
                               {"project_id": project_id, "title": task.title})
            conn.commit()
        return task

    @staticmethod
    def _validate_page(limit: int, offset: int) -> None:
        if not 1 <= limit <= 500:
            raise ValidationError("limit must be between 1 and 500")
        if offset < 0:
            raise ValidationError("offset cannot be negative")

    def list_projects(self, *, limit: int = 100, offset: int = 0) -> list[Project]:
        self._validate_page(limit, offset)
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM projects ORDER BY created_at, project_id LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
        return [Project(row["project_id"], row["name"], row["description"],
                        row["status"], row["created_at"]) for row in rows]

    def list_tasks(
        self, *, project_id: str | None = None, status: TaskStatus | None = None,
        limit: int = 100, offset: int = 0,
    ) -> list[Task]:
        self._validate_page(limit, offset)
        clauses: list[str] = []
        params: list[Any] = []
        if project_id is not None:
            clauses.append("project_id=?")
            params.append(project_id)
        if status is not None:
            clauses.append("status=?")
            params.append(status.value)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend([limit, offset])
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM tasks" + where +
                " ORDER BY priority DESC, created_at, task_id LIMIT ? OFFSET ?",
                params,
            ).fetchall()
        return [Task(row["task_id"], row["project_id"], row["title"],
                     row["description"], TaskStatus(row["status"]),
                     row["priority"], row["created_at"]) for row in rows]

    def list_operations(
        self, *, project_id: str | None = None, task_id: str | None = None,
        status: OperationStatus | None = None, limit: int = 100, offset: int = 0,
    ) -> list[Operation]:
        self._validate_page(limit, offset)
        clauses: list[str] = []
        params: list[Any] = []
        if project_id is not None:
            clauses.append("project_id=?")
            params.append(project_id)
        if task_id is not None:
            clauses.append("task_id=?")
            params.append(task_id)
        if status is not None:
            clauses.append("status=?")
            params.append(status.value)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend([limit, offset])
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM operations" + where +
                " ORDER BY created_at DESC, operation_id LIMIT ? OFFSET ?",
                params,
            ).fetchall()
        return [self._operation(row) for row in rows]

    def get_project(self, project_id: str) -> Project:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM projects WHERE project_id=?", (project_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError(f"Project not found: {project_id}")
        return Project(row["project_id"], row["name"], row["description"],
                       row["status"], row["created_at"])

    def get_task(self, task_id: str) -> Task:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError(f"Task not found: {task_id}")
        return Task(row["task_id"], row["project_id"], row["title"],
                    row["description"], TaskStatus(row["status"]),
                    row["priority"], row["created_at"])

    @classmethod
    def digest_operation_request(cls, request: OperationRequest) -> str:
        return cls.digest_payload({
            "project_id": request.project_id,
            "task_id": request.task_id,
            "actor_id": request.actor_id,
            "action": request.action,
            "payload": request.payload,
        })

    def create_operation(self, request: OperationRequest) -> tuple[Operation, bool]:
        if request.payload_digest != self.digest_operation_request(request):
            raise ValidationError("Operation payload digest does not match request content")
        if not request.idempotency_key.strip():
            raise ValidationError("idempotency_key cannot be empty")
        if not request.actor_id.strip():
            raise ValidationError("actor_id cannot be empty")
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            task = conn.execute(
                "SELECT project_id FROM tasks WHERE task_id=?", (request.task_id,)
            ).fetchone()
            if task is None or task["project_id"] != request.project_id:
                raise NotFoundError("Task does not exist in the requested project")
            existing = conn.execute(
                "SELECT * FROM operations WHERE project_id=? AND idempotency_key=?",
                (request.project_id, request.idempotency_key),
            ).fetchone()
            if existing is not None:
                if existing["payload_digest"] != request.payload_digest:
                    raise ConflictError("Idempotency key reused with a different payload")
                conn.commit()
                return self._operation(existing), False
            now = utc_now()
            conn.execute(
                """INSERT INTO operations(
                    operation_id,idempotency_key,project_id,task_id,actor_id,action,
                    payload_json,payload_digest,status,runtime_name,runtime_execution_id,
                    error_code,created_at,updated_at
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (request.operation_id, request.idempotency_key, request.project_id,
                 request.task_id, request.actor_id, request.action,
                 json.dumps(request.payload, sort_keys=True, ensure_ascii=False),
                 request.payload_digest, OperationStatus.ACCEPTED.value,
                 None, None, None, now, now),
            )
            self._insert_event(conn, "operation", request.operation_id, "operation.accepted",
                               {"task_id": request.task_id, "actor_id": request.actor_id,
                                "payload_digest": request.payload_digest})
            row = conn.execute(
                "SELECT * FROM operations WHERE operation_id=?", (request.operation_id,)
            ).fetchone()
            conn.commit()
            return self._operation(row), True

    def create_governed_operation(
        self,
        request: OperationRequest,
        *,
        intent_id: str,
        request_digest: str,
    ) -> tuple[Operation, bool]:
        """Atomically persist one operation and its governed dispatch link."""
        if request.payload_digest != self.digest_operation_request(request):
            raise ValidationError("Operation payload digest does not match request content")
        if not all(isinstance(value, str) and value.strip() for value in (
            intent_id, request_digest, request.idempotency_key, request.actor_id,
        )):
            raise ValidationError("Governed operation identity fields are required")
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS dispatch_operation_links (
                    operation_id TEXT PRIMARY KEY,
                    intent_id TEXT NOT NULL UNIQUE,
                    project_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    request_digest TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(project_id, idempotency_key)
                )
            """)
            task = conn.execute(
                "SELECT project_id FROM tasks WHERE task_id=?", (request.task_id,)
            ).fetchone()
            if task is None or task["project_id"] != request.project_id:
                raise NotFoundError("Task does not exist in the requested project")

            existing = conn.execute(
                "SELECT * FROM operations WHERE project_id=? AND idempotency_key=?",
                (request.project_id, request.idempotency_key),
            ).fetchone()
            created = existing is None
            if existing is not None:
                if existing["payload_digest"] != request.payload_digest:
                    raise ConflictError("Idempotency key reused with a different payload")
                operation_id = existing["operation_id"]
            else:
                operation_id = request.operation_id
                now = utc_now()
                conn.execute(
                    """INSERT INTO operations(
                        operation_id,idempotency_key,project_id,task_id,actor_id,action,
                        payload_json,payload_digest,status,runtime_name,runtime_execution_id,
                        error_code,created_at,updated_at
                    ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (operation_id, request.idempotency_key, request.project_id,
                     request.task_id, request.actor_id, request.action,
                     json.dumps(request.payload, sort_keys=True, ensure_ascii=False),
                     request.payload_digest, OperationStatus.ACCEPTED.value,
                     None, None, None, now, now),
                )
                self._insert_event(
                    conn, "operation", operation_id, "operation.accepted",
                    {"task_id": request.task_id, "actor_id": request.actor_id,
                     "payload_digest": request.payload_digest},
                )

            linked = conn.execute(
                """SELECT operation_id,intent_id,request_digest
                   FROM dispatch_operation_links
                   WHERE project_id=? AND idempotency_key=?""",
                (request.project_id, request.idempotency_key),
            ).fetchone()
            if linked is not None:
                if (
                    linked["operation_id"] != operation_id
                    or linked["intent_id"] != intent_id
                    or linked["request_digest"] != request_digest
                ):
                    raise ConflictError(
                        "Operation idempotency key is already linked to another intent"
                    )
            else:
                conn.execute(
                    """INSERT INTO dispatch_operation_links(
                        operation_id,intent_id,project_id,idempotency_key,
                        request_digest,created_at
                    ) VALUES(?,?,?,?,?,?)""",
                    (operation_id, intent_id, request.project_id,
                     request.idempotency_key, request_digest, utc_now()),
                )
            row = conn.execute(
                "SELECT * FROM operations WHERE operation_id=?", (operation_id,)
            ).fetchone()
            conn.commit()
            return self._operation(row), created

    def transition_operation(
        self,
        operation_id: str,
        status: OperationStatus,
        *,
        runtime_name: str | None = None,
        runtime_execution_id: str | None = None,
        error_code: str | None = None,
    ) -> Operation:
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT * FROM operations WHERE operation_id=?", (operation_id,)
            ).fetchone()
            if row is None:
                raise NotFoundError(f"Operation not found: {operation_id}")
            current = OperationStatus(row["status"])
            if status != current and status not in _ALLOWED_OPERATION_TRANSITIONS[current]:
                raise InvalidTransitionError(f"Illegal operation transition: {current} -> {status}")
            now = utc_now()
            conn.execute(
                """UPDATE operations SET status=?, runtime_name=COALESCE(?,runtime_name),
                   runtime_execution_id=COALESCE(?,runtime_execution_id),
                   error_code=?, updated_at=? WHERE operation_id=?""",
                (status.value, runtime_name, runtime_execution_id, error_code, now, operation_id),
            )
            self._insert_event(conn, "operation", operation_id, "operation.state_changed",
                               {"from": current.value, "to": status.value,
                                "runtime_name": runtime_name,
                                "runtime_execution_id": runtime_execution_id,
                                "error_code": error_code})
            updated = conn.execute(
                "SELECT * FROM operations WHERE operation_id=?", (operation_id,)
            ).fetchone()
            conn.commit()
            return self._operation(updated)

    def get_operation_by_idempotency_key(
        self, project_id: str, idempotency_key: str
    ) -> Operation:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM operations WHERE project_id=? AND idempotency_key=?",
                (project_id, idempotency_key),
            ).fetchone()
        if row is None:
            raise NotFoundError("Operation not found for idempotency key")
        return self._operation(row)

    def get_operation(self, operation_id: str) -> Operation:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM operations WHERE operation_id=?", (operation_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError(f"Operation not found: {operation_id}")
        return self._operation(row)

    def get_operation_request(self, operation_id: str) -> OperationRequest:
        """Rehydrate the exact persisted dispatch request, including its payload."""
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM operations WHERE operation_id=?", (operation_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError(f"Operation not found: {operation_id}")
        try:
            payload = json.loads(row["payload_json"])
        except (TypeError, json.JSONDecodeError):
            raise ValidationError("Persisted operation payload is not valid JSON") from None
        if not isinstance(payload, dict):
            raise ValidationError("Persisted operation payload must be an object")
        request = OperationRequest(
            operation_id=row["operation_id"],
            idempotency_key=row["idempotency_key"],
            project_id=row["project_id"],
            task_id=row["task_id"],
            actor_id=row["actor_id"],
            action=row["action"],
            payload=payload,
            payload_digest=row["payload_digest"],
            created_at=row["created_at"],
        )
        if request.payload_digest != self.digest_operation_request(request):
            raise ValidationError("Persisted operation request digest is invalid")
        return request

    def get_operation_by_runtime_execution_id(
        self, runtime_execution_id: str
    ) -> Operation:
        """Resolve one SCC operation from its persisted runtime correlation ID."""
        if not isinstance(runtime_execution_id, str) or not runtime_execution_id.strip():
            raise ValidationError("runtime_execution_id cannot be empty")
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM operations WHERE runtime_execution_id=? "
                "ORDER BY created_at, operation_id LIMIT 2",
                (runtime_execution_id.strip(),),
            ).fetchall()
        if not rows:
            raise NotFoundError(
                f"Operation not found for runtime execution: {runtime_execution_id}"
            )
        if len(rows) != 1:
            raise ConflictError(
                "Runtime execution ID is correlated to multiple SCC operations"
            )
        return self._operation(rows[0])

    def record_lifecycle_preparation(
        self, evidence: dict[str, Any]
    ) -> dict[str, Any]:
        """Append one immutable, idempotent preparation record to SCC audit_events.

        The existing SCC SQLiteStore remains the only persistence authority. A
        preparation can be replayed with identical bytes, but a stable preparation
        ID cannot be rebound to different evidence.
        """
        if not isinstance(evidence, dict):
            raise ValidationError("lifecycle preparation evidence must be a mapping")
        payload = dict(evidence)
        supplied_digest = payload.pop("evidence_digest", None)
        if not isinstance(supplied_digest, str) or len(supplied_digest) != 64:
            raise ValidationError("lifecycle preparation evidence digest is missing or malformed")
        if self.digest_payload(payload) != supplied_digest:
            raise ValidationError("lifecycle preparation evidence digest mismatch")
        required = (
            "preparation_id", "principal_id", "project_id", "request_id",
            "stage_id", "plan_id", "task_id", "context_digest",
        )
        for field in required:
            value = payload.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValidationError(f"{field} must be a non-empty string")
        revision = payload.get("plan_revision")
        if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
            raise ValidationError("plan_revision must be a positive integer")
        context_digest = payload.get("context_digest")
        if len(context_digest) != 64 or any(c not in "0123456789abcdef" for c in context_digest):
            raise ValidationError("context_digest must be a lowercase SHA-256 digest")
        if payload.get("stage_id") != "PREPARACION_ENCARGO":
            raise ValidationError("agent preparation evidence must belong to PREPARACION_ENCARGO")
        if payload.get("readiness") != "PREPARED_PENDING_SCC_APPROVAL":
            raise ValidationError("only PREPARED_PENDING_SCC_APPROVAL evidence can be persisted")
        if payload.get("requires_scc_approval") is not True:
            raise ValidationError("SCC approval must remain mandatory")
        for field in ("need_assessment_digest",):
            value = payload.get(field)
            if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
                raise ValidationError(f"{field} must be a lowercase SHA-256 digest")
        for field in ("model_profile_ref", "policy_ref", "tools_ref"):
            value = payload.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValidationError(f"{field} must be a non-empty string")
        manifest_ids = payload.get("manifest_ids")
        manifest_digests = payload.get("manifest_digests")
        assignment_digests = payload.get("assignment_context_digests")
        prompt_tests = payload.get("prompt_tests_passed")
        selected_agents = payload.get("selected_agents")
        collections = (manifest_ids, manifest_digests, assignment_digests, prompt_tests, selected_agents)
        if any(not isinstance(value, (list, tuple)) for value in collections):
            raise ValidationError("agent, manifest, assignment and prompt-test evidence must be collections")
        if not manifest_ids or not (
            len(manifest_ids) == len(manifest_digests) == len(assignment_digests)
            == len(prompt_tests) == len(selected_agents)
        ):
            raise ValidationError("prepared agent, manifest, assignment and prompt-test evidence must align")
        if not all(value is True for value in prompt_tests):
            raise ValidationError("all prompt tests must pass before preparation evidence is persisted")
        for field, values in (
            ("manifest_digests", manifest_digests),
            ("assignment_context_digests", assignment_digests),
        ):
            if any(
                not isinstance(value, str) or len(value) != 64
                or any(c not in "0123456789abcdef" for c in value)
                for value in values
            ):
                raise ValidationError(f"{field} must contain lowercase SHA-256 digests")
        identity_payload = dict(payload)
        identity_payload.pop("preparation_id", None)
        expected_preparation_id = "prep-" + self.digest_payload(identity_payload)[:24]
        if payload["preparation_id"] != expected_preparation_id:
            raise ValidationError("preparation_id does not match the complete evidence envelope")
        # Reconstitute the original envelope including its verified digest.
        stored_payload = dict(payload)
        stored_payload["evidence_digest"] = supplied_digest
        serialized = json.dumps(
            stored_payload, sort_keys=True, ensure_ascii=False,
            separators=(",", ":"), allow_nan=False,
        )
        preparation_id = payload["preparation_id"]
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            rows = conn.execute(
                """SELECT event_id, occurred_at, payload_json FROM audit_events
                   WHERE aggregate_type=? AND aggregate_id=? AND event_type=?
                   ORDER BY occurred_at, event_id""",
                ("lifecycle_preparation", preparation_id, "lifecycle.preparation.recorded"),
            ).fetchall()
            if rows:
                if len(rows) != 1 or rows[0]["payload_json"] != serialized:
                    raise ConflictError(
                        "preparation_id already exists with different or duplicate evidence"
                    )
                conn.commit()
                return {
                    "preparation_id": preparation_id,
                    "event_id": rows[0]["event_id"],
                    "evidence_digest": supplied_digest,
                    "created": False,
                }
            event_id = new_id("evt")
            occurred_at = utc_now()
            conn.execute(
                """INSERT INTO audit_events
                   (event_id, aggregate_type, aggregate_id, event_type, occurred_at, payload_json)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (event_id, "lifecycle_preparation", preparation_id,
                 "lifecycle.preparation.recorded", occurred_at, serialized),
            )
            conn.commit()
        return {
            "preparation_id": preparation_id,
            "event_id": event_id,
            "evidence_digest": supplied_digest,
            "created": True,
        }

    def find_lifecycle_preparation_request(
        self, *, principal_id: str, request_id: str
    ) -> dict[str, Any] | None:
        """Find an existing preparation by authenticated principal and request id.

        Request IDs are idempotency keys at the lifecycle API boundary. A caller
        must use a new request ID when the source context has materially changed.
        """
        if not isinstance(principal_id, str) or not principal_id.strip():
            raise ValidationError("principal_id must be a non-empty string")
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValidationError("request_id must be a non-empty string")
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """SELECT event_id, aggregate_id, payload_json FROM audit_events
                   WHERE aggregate_type=? AND event_type=?
                   ORDER BY occurred_at, event_id""",
                ("lifecycle_preparation", "lifecycle.preparation.recorded"),
            ).fetchall()
        matches = []
        for row in rows:
            try:
                payload = json.loads(row["payload_json"])
            except (TypeError, json.JSONDecodeError):
                raise ValidationError("Persisted lifecycle preparation JSON is invalid") from None
            if (
                isinstance(payload, dict)
                and payload.get("principal_id") == principal_id.strip()
                and payload.get("request_id") == request_id.strip()
            ):
                matches.append((row["event_id"], row["aggregate_id"]))
        if not matches:
            return None
        if len(matches) != 1:
            raise ConflictError("request_id is already associated with multiple lifecycle preparations")
        event_id, preparation_id = matches[0]
        evidence = self.get_lifecycle_preparation(preparation_id)
        return {"event_id": event_id, "evidence": evidence}

    def get_lifecycle_preparation(self, preparation_id: str) -> dict[str, Any]:
        """Read back and independently verify one immutable SCC preparation record."""
        if not isinstance(preparation_id, str) or not preparation_id.strip():
            raise ValidationError("preparation_id must be a non-empty string")
        events = self.get_events("lifecycle_preparation", preparation_id.strip())
        matches = [
            event for event in events
            if event["event_type"] == "lifecycle.preparation.recorded"
        ]
        if not matches:
            raise NotFoundError(f"Lifecycle preparation not found: {preparation_id}")
        if len(matches) != 1:
            raise ConflictError("Lifecycle preparation has duplicate canonical records")
        payload = matches[0]["payload"]
        if not isinstance(payload, dict):
            raise ValidationError("Persisted lifecycle preparation payload is not an object")
        supplied_digest = payload.get("evidence_digest")
        digest_payload = dict(payload)
        digest_payload.pop("evidence_digest", None)
        if not isinstance(supplied_digest, str) or self.digest_payload(digest_payload) != supplied_digest:
            raise ValidationError("Persisted lifecycle preparation evidence digest is invalid")
        if payload.get("preparation_id") != preparation_id:
            raise ConflictError("Persisted lifecycle preparation ID does not match its aggregate")
        return payload

    def record_event(
        self, aggregate_type: str, aggregate_id: str,
        event_type: str, payload: dict[str, Any]
    ) -> None:
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            self._insert_event(conn, aggregate_type, aggregate_id, event_type, payload)
            conn.commit()

    def project_cayu_event(
        self,
        *,
        runtime_execution_id: str,
        session_id: str,
        sequence: int,
        event_id: str,
        project_id: str,
        task_id: str,
        event: dict[str, Any],
    ) -> bool:
        """Atomically project one CAYU source event; exact retries are no-ops."""
        required = (runtime_execution_id, session_id, event_id, project_id, task_id)
        if any(not isinstance(value, str) or not value.strip() for value in required):
            raise ValidationError("CAYU event projection identities must be non-empty strings")
        if type(sequence) is not int or sequence < 1:
            raise ValidationError("CAYU event sequence must be a positive integer")
        if not isinstance(event, dict):
            raise ValidationError("CAYU event payload must be an object")
        if event.get("id") != event_id or event.get("session_id") != session_id:
            raise ValidationError("CAYU event identity does not match its envelope")
        payload_json = json.dumps(event, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        payload_digest = hashlib.sha256(payload_json.encode("utf-8")).hexdigest()
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute(
                """SELECT project_id,task_id,event_id,payload_digest
                   FROM cayu_event_projection
                   WHERE runtime_execution_id=? AND session_id=? AND sequence=?""",
                (runtime_execution_id, session_id, sequence),
            ).fetchone()
            if existing is not None:
                if (
                    existing["project_id"] != project_id
                    or existing["task_id"] != task_id
                    or existing["event_id"] != event_id
                    or existing["payload_digest"] != payload_digest
                ):
                    raise ConflictError("CAYU source event identity was replayed with different content")
                conn.commit()
                return False
            conn.execute(
                """INSERT INTO cayu_event_projection
                   (runtime_execution_id,session_id,sequence,project_id,task_id,event_id,
                    payload_digest,payload_json,projected_at)
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (runtime_execution_id, session_id, sequence, project_id, task_id,
                 event_id, payload_digest, payload_json, utc_now()),
            )
            self._insert_event(
                conn, "project", project_id, "cayu.execution_event.projected",
                {
                    "runtime_execution_id": runtime_execution_id,
                    "session_id": session_id,
                    "sequence": sequence,
                    "event_id": event_id,
                    "task_id": task_id,
                    "source_event_type": event.get("type"),
                    "source_event": event,
                },
            )
            conn.commit()
            return True

    def get_cayu_event_checkpoint(
        self, runtime_execution_id: str, session_id: str
    ) -> int:
        with closing(self._connect()) as conn:
            row = conn.execute(
                """SELECT MAX(sequence) AS sequence FROM cayu_event_projection
                   WHERE runtime_execution_id=? AND session_id=?""",
                (runtime_execution_id, session_id),
            ).fetchone()
        return 0 if row is None or row["sequence"] is None else int(row["sequence"])

    def get_events(self, aggregate_type: str, aggregate_id: str) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """SELECT * FROM audit_events WHERE aggregate_type=? AND aggregate_id=?
                   ORDER BY occurred_at, event_id""",
                (aggregate_type, aggregate_id),
            ).fetchall()
        return [{
            "event_id": row["event_id"], "aggregate_type": row["aggregate_type"],
            "aggregate_id": row["aggregate_id"], "event_type": row["event_type"],
            "occurred_at": row["occurred_at"], "payload": json.loads(row["payload_json"]),
        } for row in rows]

    @staticmethod
    def _insert_event(
        conn: sqlite3.Connection, aggregate_type: str, aggregate_id: str,
        event_type: str, payload: dict[str, Any]
    ) -> None:
        conn.execute(
            "INSERT INTO audit_events VALUES(?,?,?,?,?,?)",
            (new_id("evt"), aggregate_type, aggregate_id, event_type, utc_now(),
             json.dumps(payload, sort_keys=True, ensure_ascii=False)),
        )

    @staticmethod
    def _validate_governance_decision_payload(payload: dict[str, Any]) -> dict[str, Any]:
        """Validate a decision record; authorization belongs to the API/service boundary."""
        if not isinstance(payload, dict):
            raise ValidationError("governance decision must be an object")
        required = {
            "decision_id", "request_id", "principal_id", "issuer", "project_id",
            "resource_type", "resource_id", "revision", "content_digest",
            "decision", "policy_ref", "reason", "created_at", "expires_at",
            "revokes_decision_id",
        }
        if set(payload) != required:
            raise ValidationError("governance decision has missing or unsupported fields")
        for field in (
            "decision_id", "request_id", "principal_id", "issuer", "project_id",
            "resource_id", "content_digest", "decision", "policy_ref", "reason",
            "created_at",
        ):
            value = payload[field]
            if not isinstance(value, str) or not value.strip() or len(value) > 2048:
                raise ValidationError(f"{field} must be a non-empty bounded string")
        if not isinstance(payload["resource_type"], str) or payload["resource_type"] not in {
            "project_profile_revision", "preparation_bundle_revision",
            "prompt_validation_policy_revision"
        }:
            raise ValidationError("unsupported governance decision resource_type")
        if isinstance(payload["revision"], bool) or not isinstance(payload["revision"], int) or payload["revision"] < 1:
            raise ValidationError("revision must be a positive integer")
        if len(payload["content_digest"]) != 64 or any(
            char not in "0123456789abcdef" for char in payload["content_digest"]
        ):
            raise ValidationError("content_digest must be a lowercase SHA-256 digest")
        if not isinstance(payload["decision"], str) or payload["decision"] not in {"APPROVE", "REJECT", "REVOKE"}:
            raise ValidationError("unsupported governance decision")
        from datetime import datetime
        for field in ("created_at", "expires_at"):
            value = payload[field]
            if value is None and field == "expires_at":
                continue
            if not isinstance(value, str) or not value.strip():
                raise ValidationError(f"{field} must be an ISO-8601 timestamp")
            try:
                parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValidationError(f"{field} must be an ISO-8601 timestamp") from exc
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValidationError(f"{field} must include a timezone")
        if payload["decision"] == "REVOKE":
            if not isinstance(payload["revokes_decision_id"], str) or not payload["revokes_decision_id"].strip():
                raise ValidationError("REVOKE must identify the approval decision it revokes")
        elif payload["revokes_decision_id"] is not None:
            raise ValidationError("only REVOKE may reference revokes_decision_id")
        return dict(payload)

    def record_governance_decision(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Append one immutable resource decision.

        This is a persistence primitive, not an authorization endpoint. Callers
        must authenticate the principal and enforce a dedicated resource-scoped
        approval permission before invoking it.
        """
        record = self._validate_governance_decision_payload(payload)
        digest_payload = dict(record)
        decision_digest = self.digest_payload(digest_payload)
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute(
                "SELECT * FROM governance_resource_decisions WHERE principal_id=? AND request_id=?",
                (record["principal_id"], record["request_id"]),
            ).fetchone()
            if existing is not None:
                existing_record = self._governance_decision(existing)
                existing_payload = {
                    key: value for key, value in existing_record.items()
                    if key != "decision_digest"
                }
                if self.digest_payload(existing_payload) != existing_record["decision_digest"]:
                    raise ValidationError("persisted governance decision digest is invalid")
                # decision_id and created_at are generated by the service on each
                # attempt. They are not part of the caller's idempotent intent.
                # Compare every other persisted field, including trusted identity,
                # policy reference, resource binding, expiry and revocation target.
                existing_intent = {
                    key: value for key, value in existing_payload.items()
                    if key not in {"decision_id", "created_at"}
                }
                requested_intent = {
                    key: value for key, value in record.items()
                    if key not in {"decision_id", "created_at"}
                }
                if existing_intent != requested_intent:
                    raise ConflictError("governance decision request_id reused with different content")
                conn.commit()
                return existing_record
            if record["decision"] == "REVOKE":
                target = conn.execute(
                    "SELECT * FROM governance_resource_decisions WHERE decision_id=?",
                    (record["revokes_decision_id"],),
                ).fetchone()
                if target is None or target["decision"] != "APPROVE":
                    raise ValidationError("REVOKE target must be an existing APPROVE decision")
                for field in ("project_id", "resource_type", "resource_id", "revision", "content_digest"):
                    if target[field] != record[field]:
                        raise ValidationError("REVOKE target scope does not match the decision")
                prior_revocation = conn.execute(
                    "SELECT decision_id FROM governance_resource_decisions "
                    "WHERE decision='REVOKE' AND revokes_decision_id=?",
                    (record["revokes_decision_id"],),
                ).fetchone()
                if prior_revocation is not None:
                    raise ConflictError("governance approval has already been revoked")
            record["decision_digest"] = decision_digest
            conn.execute(
                """INSERT INTO governance_resource_decisions(
                    decision_id, request_id, principal_id, issuer, project_id,
                    resource_type, resource_id, revision, content_digest, decision,
                    policy_ref, reason, created_at, expires_at, revokes_decision_id,
                    decision_digest
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    record["decision_id"], record["request_id"], record["principal_id"],
                    record["issuer"], record["project_id"], record["resource_type"],
                    record["resource_id"], record["revision"], record["content_digest"],
                    record["decision"], record["policy_ref"], record["reason"],
                    record["created_at"], record["expires_at"], record["revokes_decision_id"],
                    decision_digest,
                ),
            )
            self._insert_event(
                conn, "governance_decision", record["decision_id"],
                "governance.decision.recorded", record,
            )
            row = conn.execute(
                "SELECT * FROM governance_resource_decisions WHERE decision_id=?",
                (record["decision_id"],),
            ).fetchone()
            conn.commit()
            return self._governance_decision(row)

    def get_governance_decision(self, decision_id: str) -> dict[str, Any]:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM governance_resource_decisions WHERE decision_id=?", (decision_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError(f"Governance decision not found: {decision_id}")
        result = self._governance_decision(row)
        digest_payload = {key: value for key, value in result.items() if key != "decision_digest"}
        if self.digest_payload(digest_payload) != result["decision_digest"]:
            raise ValidationError("governance decision digest is invalid")
        return result

    def resolve_governance_approval(
        self, *, project_id: str, resource_type: str, resource_id: str,
        revision: int, content_digest: str,
    ) -> dict[str, Any] | None:
        """Resolve the latest exact-revision decision; return only a live APPROVE."""
        if not isinstance(project_id, str) or not project_id.strip():
            raise ValidationError("project_id must be a non-empty string")
        if not isinstance(resource_id, str) or not resource_id.strip():
            raise ValidationError("resource_id must be a non-empty string")
        if not isinstance(resource_type, str) or resource_type not in {
            "project_profile_revision", "preparation_bundle_revision",
            "prompt_validation_policy_revision"
        }:
            raise ValidationError("unsupported governance decision resource_type")
        if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
            raise ValidationError("revision must be a positive integer")
        if not isinstance(content_digest, str) or len(content_digest) != 64 or any(
            char not in "0123456789abcdef" for char in content_digest
        ):
            raise ValidationError("content_digest must be a lowercase SHA-256 digest")
        with closing(self._connect()) as conn:
            row = conn.execute(
                """SELECT * FROM governance_resource_decisions
                   WHERE project_id=? AND resource_type=? AND resource_id=?
                     AND revision=? AND content_digest=?
                   ORDER BY sequence DESC LIMIT 1""",
                (project_id, resource_type, resource_id, revision, content_digest),
            ).fetchone()
        if row is None or row["decision"] != "APPROVE":
            return None
        result = self._governance_decision(row)
        digest_payload = {
            key: value for key, value in result.items() if key != "decision_digest"
        }
        if self.digest_payload(digest_payload) != result["decision_digest"]:
            raise ValidationError("governance decision digest is invalid")
        if result["expires_at"] is not None:
            from datetime import datetime, timezone
            try:
                expiry = datetime.fromisoformat(result["expires_at"].replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValidationError("governance decision expires_at is invalid") from exc
            if expiry.tzinfo is None or expiry <= datetime.now(timezone.utc):
                return None
        return result

    @staticmethod
    def _governance_decision(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "decision_id": row["decision_id"],
            "request_id": row["request_id"],
            "principal_id": row["principal_id"],
            "issuer": row["issuer"],
            "project_id": row["project_id"],
            "resource_type": row["resource_type"],
            "resource_id": row["resource_id"],
            "revision": row["revision"],
            "content_digest": row["content_digest"],
            "decision": row["decision"],
            "policy_ref": row["policy_ref"],
            "reason": row["reason"],
            "created_at": row["created_at"],
            "expires_at": row["expires_at"],
            "revokes_decision_id": row["revokes_decision_id"],
            "decision_digest": row["decision_digest"],
        }

    @staticmethod
    def _operation(row: sqlite3.Row) -> Operation:
        return Operation(
            operation_id=row["operation_id"], idempotency_key=row["idempotency_key"],
            project_id=row["project_id"], task_id=row["task_id"], actor_id=row["actor_id"],
            action=row["action"], status=OperationStatus(row["status"]),
            payload_digest=row["payload_digest"], runtime_name=row["runtime_name"],
            runtime_execution_id=row["runtime_execution_id"], created_at=row["created_at"],
            updated_at=row["updated_at"], error_code=row["error_code"],
        )
