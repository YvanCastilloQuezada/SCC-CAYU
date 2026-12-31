"""Persistent SCC governance decision ledger and fail-closed transition gate.

Authentication is deliberately injected: this module never treats a caller-supplied
role string as proof of identity. The resolver must validate the credential/session
at the SCC API boundary and return the authoritative principal and project grants.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, UTC
import hashlib
import json
from pathlib import Path
import sqlite3
from contextlib import contextmanager
from typing import Protocol
from collections.abc import Iterator

from .phase_identity import historical_identity, validate_identity


class GovernanceError(ValueError):
    """Raised when a governance operation is invalid or unauthorized."""


@dataclass(frozen=True)
class Principal:
    principal_id: str
    principal_type: str
    roles: frozenset[str]
    project_ids: frozenset[str]


class PrincipalResolver(Protocol):
    def __call__(self, credential: str) -> Principal | None: ...


@dataclass(frozen=True)
class DecisionRecord:
    decision_id: str
    idempotency_key: str
    project_id: str
    request_id: str
    route: str
    stage: int
    dossier_digest_sha256: str
    decision: str
    rationale: str
    actor_id: str
    actor_type: str
    created_at: str
    record_digest_sha256: str
    phase_id: str = ""
    sequence_id: str = ""
    digest_version: int = 1


def _required(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise GovernanceError(f"{field} is required")
    return value.strip()


def _digest(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class SQLiteGovernanceStore:
    """Append-only SCC decision ledger; SQLite is owned by SCC, never by CAYU."""

    def __init__(self, database: str | Path, principal_resolver: PrincipalResolver):
        if not callable(principal_resolver):
            raise TypeError("principal_resolver must be callable")
        self.database = str(database)
        self._resolve = principal_resolver
        if self.database != ":memory:":
            Path(self.database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database, timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
        try:
            yield connection
        finally:
            connection.close()

    def _migrate_route_c_schema(self) -> None:
        """Expand persisted route constraints while preserving ledger rows."""
        with self._connection() as db:
            decision_sql = db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='governance_decisions'").fetchone()
            transition_sql = db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='lifecycle_transitions'").fetchone()
            if not decision_sql or not transition_sql:
                return
            if "'C'" in decision_sql[0] and "'C'" in transition_sql[0]:
                return
            db.execute("PRAGMA foreign_keys = OFF")
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute("""CREATE TABLE governance_decisions_v2 (
                    decision_id TEXT PRIMARY KEY, idempotency_key TEXT NOT NULL UNIQUE,
                    project_id TEXT NOT NULL, request_id TEXT NOT NULL,
                    route TEXT NOT NULL CHECK(route IN ('A','B','C')),
                    stage INTEGER NOT NULL CHECK(stage BETWEEN 1 AND 12),
                    dossier_digest_sha256 TEXT NOT NULL CHECK(length(dossier_digest_sha256)=64),
                    decision TEXT NOT NULL CHECK(decision IN ('APPROVED','REJECTED','RETURNED')),
                    rationale TEXT NOT NULL, actor_id TEXT NOT NULL,
                    actor_type TEXT NOT NULL CHECK(actor_type='HUMAN'),
                    created_at TEXT NOT NULL,
                    record_digest_sha256 TEXT NOT NULL CHECK(length(record_digest_sha256)=64))""")
                db.execute("INSERT INTO governance_decisions_v2 SELECT * FROM governance_decisions")
                db.execute("""CREATE TABLE lifecycle_transitions_v2 (
                    transition_id TEXT PRIMARY KEY, idempotency_key TEXT NOT NULL UNIQUE,
                    decision_id TEXT NOT NULL REFERENCES governance_decisions_v2(decision_id),
                    project_id TEXT NOT NULL, request_id TEXT NOT NULL,
                    route TEXT NOT NULL CHECK(route IN ('A','B','C')),
                    stage INTEGER NOT NULL CHECK(stage BETWEEN 1 AND 12),
                    dossier_digest_sha256 TEXT NOT NULL CHECK(length(dossier_digest_sha256)=64),
                    approval_record_digest_sha256 TEXT NOT NULL CHECK(length(approval_record_digest_sha256)=64),
                    actor_id TEXT NOT NULL, created_at TEXT NOT NULL,
                    transition_digest_sha256 TEXT NOT NULL CHECK(length(transition_digest_sha256)=64))""")
                db.execute("INSERT INTO lifecycle_transitions_v2 SELECT * FROM lifecycle_transitions")
                db.execute("DROP TABLE lifecycle_transitions")
                db.execute("DROP TABLE governance_decisions")
                db.execute("ALTER TABLE governance_decisions_v2 RENAME TO governance_decisions")
                db.execute("ALTER TABLE lifecycle_transitions_v2 RENAME TO lifecycle_transitions")
                db.execute("CREATE INDEX idx_governance_scope ON governance_decisions(project_id,request_id,route,stage,created_at)")
                db.execute("CREATE INDEX idx_lifecycle_transition_scope ON lifecycle_transitions(project_id,request_id,route,stage,created_at)")
                for table in ("governance_decisions", "lifecycle_transitions"):
                    db.execute(f"CREATE TRIGGER {table}_no_update BEFORE UPDATE ON {table} BEGIN SELECT RAISE(ABORT, 'append-only ledger'); END")
                    db.execute(f"CREATE TRIGGER {table}_no_delete BEFORE DELETE ON {table} BEGIN SELECT RAISE(ABORT, 'append-only ledger'); END")
                if db.execute("PRAGMA foreign_key_check").fetchall():
                    raise GovernanceError("foreign-key validation failed during Route C migration")
                db.execute("COMMIT")
            except Exception:
                db.execute("ROLLBACK")
                raise
            finally:
                db.execute("PRAGMA foreign_keys = ON")

    def _initialize(self) -> None:
        self._migrate_route_c_schema()
        with self._connection() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS governance_decisions (
                    decision_id TEXT PRIMARY KEY,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    route TEXT NOT NULL CHECK(route IN ('A', 'B', 'C')),
                    stage INTEGER NOT NULL CHECK(stage BETWEEN 1 AND 12),
                    dossier_digest_sha256 TEXT NOT NULL CHECK(length(dossier_digest_sha256)=64),
                    decision TEXT NOT NULL CHECK(decision IN ('APPROVED', 'REJECTED', 'RETURNED')),
                    rationale TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    actor_type TEXT NOT NULL CHECK(actor_type='HUMAN'),
                    created_at TEXT NOT NULL,
                    record_digest_sha256 TEXT NOT NULL CHECK(length(record_digest_sha256)=64)
                )
            """)
            db.execute("""
                CREATE TRIGGER IF NOT EXISTS governance_decisions_no_update
                BEFORE UPDATE ON governance_decisions
                BEGIN SELECT RAISE(ABORT, 'governance ledger is append-only'); END
            """)
            db.execute("""
                CREATE TRIGGER IF NOT EXISTS governance_decisions_no_delete
                BEFORE DELETE ON governance_decisions
                BEGIN SELECT RAISE(ABORT, 'governance ledger is append-only'); END
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_governance_scope
                ON governance_decisions(project_id, request_id, route, stage, created_at)
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS lifecycle_transitions (
                    transition_id TEXT PRIMARY KEY,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    decision_id TEXT NOT NULL REFERENCES governance_decisions(decision_id),
                    project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    route TEXT NOT NULL CHECK(route IN ('A', 'B', 'C')),
                    stage INTEGER NOT NULL CHECK(stage BETWEEN 1 AND 12),
                    dossier_digest_sha256 TEXT NOT NULL CHECK(length(dossier_digest_sha256)=64),
                    approval_record_digest_sha256 TEXT NOT NULL CHECK(length(approval_record_digest_sha256)=64),
                    actor_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    transition_digest_sha256 TEXT NOT NULL CHECK(length(transition_digest_sha256)=64)
                )
            """)
            db.execute("""
                CREATE TRIGGER IF NOT EXISTS lifecycle_transitions_no_update
                BEFORE UPDATE ON lifecycle_transitions
                BEGIN SELECT RAISE(ABORT, 'lifecycle transition ledger is append-only'); END
            """)
            db.execute("""
                CREATE TRIGGER IF NOT EXISTS lifecycle_transitions_no_delete
                BEFORE DELETE ON lifecycle_transitions
                BEGIN SELECT RAISE(ABORT, 'lifecycle transition ledger is append-only'); END
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_lifecycle_transition_scope
                ON lifecycle_transitions(project_id, request_id, route, stage, created_at)
            """)
            # Additive, transactional identity migration. Legacy hashes remain
            # unchanged and continue to be checked using the v1 payload.
            db.execute("BEGIN IMMEDIATE")
            try:
                decision_columns = {row["name"] for row in db.execute("PRAGMA table_info(governance_decisions)")}
                transition_columns = {row["name"] for row in db.execute("PRAGMA table_info(lifecycle_transitions)")}
                for column, declaration in (
                    ("phase_id", "TEXT"), ("sequence_id", "TEXT"),
                    ("digest_version", "INTEGER NOT NULL DEFAULT 1"),
                ):
                    if column not in decision_columns:
                        db.execute(f"ALTER TABLE governance_decisions ADD COLUMN {column} {declaration}")
                    if column not in transition_columns:
                        db.execute(f"ALTER TABLE lifecycle_transitions ADD COLUMN {column} {declaration}")
                for table in ("governance_decisions", "lifecycle_transitions"):
                    db.execute(f"DROP TRIGGER IF EXISTS {table}_no_update")
                    db.execute(f"DROP TRIGGER IF EXISTS {table}_no_delete")
                    rows = db.execute(
                        f"SELECT rowid, route, stage FROM {table} WHERE phase_id IS NULL OR sequence_id IS NULL"
                    ).fetchall()
                    for row in rows:
                        identity = historical_identity(row["route"], row["stage"])
                        db.execute(
                            f"UPDATE {table} SET phase_id=?, sequence_id=?, digest_version=1 WHERE rowid=?",
                            (identity.phase_id, identity.sequence_id, row["rowid"]),
                        )
                db.execute("CREATE INDEX IF NOT EXISTS idx_governance_sequence ON governance_decisions(project_id,request_id,sequence_id,stage)")
                db.execute("CREATE INDEX IF NOT EXISTS idx_transition_sequence ON lifecycle_transitions(project_id,request_id,sequence_id,stage)")
                for table in ("governance_decisions", "lifecycle_transitions"):
                    db.execute(f"CREATE TRIGGER {table}_no_update BEFORE UPDATE ON {table} BEGIN SELECT RAISE(ABORT, 'append-only ledger'); END")
                    db.execute(f"CREATE TRIGGER {table}_no_delete BEFORE DELETE ON {table} BEGIN SELECT RAISE(ABORT, 'append-only ledger'); END")
                if db.execute("PRAGMA foreign_key_check").fetchall():
                    raise GovernanceError("foreign-key validation failed during phase identity migration")
                db.execute("COMMIT")
            except Exception:
                db.execute("ROLLBACK")
                raise

    def record_decision(
        self, *, credential: str, decision_id: str, idempotency_key: str,
        project_id: str, request_id: str, route: str, stage: int,
        dossier_digest_sha256: str, decision: str, rationale: str,
        phase_id: str | None = None, sequence_id: str | None = None,
    ) -> DecisionRecord:
        principal = self._resolve(_required(credential, "credential"))
        if principal is None or principal.principal_type != "HUMAN":
            raise GovernanceError("an authenticated human principal is required")
        if "scc.governance.approve" not in principal.roles:
            raise GovernanceError("principal lacks scc.governance.approve")
        project_id = _required(project_id, "project_id")
        if project_id not in principal.project_ids:
            raise GovernanceError("principal has no grant for this project")
        decision_id = _required(decision_id, "decision_id")
        idempotency_key = _required(idempotency_key, "idempotency_key")
        request_id = _required(request_id, "request_id")
        route = _required(route, "route").upper()
        if route not in {"A", "B", "C"}:
            raise GovernanceError("route must be A, B or C")
        route_limit = {"A": 12, "B": 7, "C": 12}[route]
        if isinstance(stage, bool) or not isinstance(stage, int) or not 1 <= stage <= route_limit:
            raise GovernanceError("stage is outside the selected lifecycle route")
        digest = _required(dossier_digest_sha256, "dossier_digest_sha256")
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise GovernanceError("dossier_digest_sha256 must be a lowercase SHA-256 digest")
        decision = _required(decision, "decision").upper()
        if decision not in {"APPROVED", "REJECTED", "RETURNED"}:
            raise GovernanceError("unsupported governance decision")
        rationale = _required(rationale, "rationale")
        identity = historical_identity(route, stage) if phase_id is None and sequence_id is None else validate_identity(
            route=route, stage=stage, phase_id=phase_id or "", sequence_id=sequence_id or "",
        )
        created_at = datetime.now(UTC).isoformat()
        body = {
            "decision_id": decision_id, "idempotency_key": idempotency_key,
            "project_id": project_id, "request_id": request_id, "route": route,
            "stage": stage, "dossier_digest_sha256": digest, "decision": decision,
            "rationale": rationale, "actor_id": principal.principal_id,
            "actor_type": "HUMAN", "created_at": created_at,
            "phase_id": identity.phase_id, "sequence_id": identity.sequence_id,
            "digest_version": 2,
        }
        record_digest = _digest(body)
        values = (*body.values(), record_digest)
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT * FROM governance_decisions WHERE idempotency_key=?",
                (idempotency_key,),
            ).fetchone()
            if existing:
                stable_fields = (
                    "decision_id", "idempotency_key", "project_id", "request_id",
                    "route", "stage", "dossier_digest_sha256", "decision",
                    "rationale", "actor_id", "actor_type", "phase_id", "sequence_id",
                )
                same = all(existing[key] == body[key] for key in stable_fields)
                if int(existing["digest_version"]) >= 2:
                    same = same and existing["digest_version"] == body["digest_version"]
                if not same:
                    raise GovernanceError("idempotency key was already used for a different decision")
                return DecisionRecord(**dict(existing))
            db.execute("""
                INSERT INTO governance_decisions (
                    decision_id,idempotency_key,project_id,request_id,route,stage,
                    dossier_digest_sha256,decision,rationale,actor_id,actor_type,
                    created_at,phase_id,sequence_id,digest_version,record_digest_sha256
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, values)
            db.execute("COMMIT")
        return DecisionRecord(**body, record_digest_sha256=record_digest)

    def authorize_transition(
        self, *, credential: str, decision_id: str, project_id: str,
        request_id: str, route: str, stage: int, dossier_digest_sha256: str,
        phase_id: str | None = None, sequence_id: str | None = None,
    ) -> DecisionRecord:
        principal = self._resolve(_required(credential, "credential"))
        if principal is None or principal.principal_type != "HUMAN":
            raise GovernanceError("an authenticated human principal is required")
        if "scc.governance.transition" not in principal.roles:
            raise GovernanceError("principal lacks scc.governance.transition")
        project_id = _required(project_id, "project_id")
        request_id = _required(request_id, "request_id")
        route = _required(route, "route").upper()
        if route not in {"A", "B", "C"}:
            raise GovernanceError("route must be A, B or C")
        route_limit = {"A": 12, "B": 7, "C": 12}[route]
        if isinstance(stage, bool) or not isinstance(stage, int) or not 1 <= stage <= route_limit:
            raise GovernanceError("stage is outside the selected lifecycle route")
        dossier_digest_sha256 = _required(dossier_digest_sha256, "dossier_digest_sha256")
        expected_identity = historical_identity(route, stage) if phase_id is None and sequence_id is None else validate_identity(
            route=route, stage=stage, phase_id=phase_id or "", sequence_id=sequence_id or "",
        )
        if len(dossier_digest_sha256) != 64 or any(c not in "0123456789abcdef" for c in dossier_digest_sha256):
            raise GovernanceError("dossier_digest_sha256 must be a lowercase SHA-256 digest")
        if project_id not in principal.project_ids:
            raise GovernanceError("principal has no grant for this project")
        with self._connection() as db:
            row = db.execute(
                "SELECT * FROM governance_decisions WHERE decision_id=?",
                (_required(decision_id, "decision_id"),),
            ).fetchone()
        if row is None:
            raise GovernanceError("governance decision does not exist")
        record = DecisionRecord(**dict(row))
        record_body = {
            "decision_id": record.decision_id,
            "idempotency_key": record.idempotency_key,
            "project_id": record.project_id,
            "request_id": record.request_id,
            "route": record.route,
            "stage": record.stage,
            "dossier_digest_sha256": record.dossier_digest_sha256,
            "decision": record.decision,
            "rationale": record.rationale,
            "actor_id": record.actor_id,
            "actor_type": record.actor_type,
            "created_at": record.created_at,
        }
        if record.digest_version >= 2:
            record_body.update(phase_id=record.phase_id, sequence_id=record.sequence_id, digest_version=record.digest_version)
        if _digest(record_body) != record.record_digest_sha256:
            raise GovernanceError("stored governance record digest is invalid")
        expected = (project_id, request_id, route, stage, dossier_digest_sha256)
        actual = (record.project_id, record.request_id, record.route, record.stage,
                  record.dossier_digest_sha256)
        if actual != expected:
            raise GovernanceError("decision scope or dossier digest mismatch")
        if (record.phase_id, record.sequence_id) != (expected_identity.phase_id, expected_identity.sequence_id):
            raise GovernanceError("decision phase identity or sequence mismatch")
        if record.decision != "APPROVED":
            raise GovernanceError("only an APPROVED decision authorizes a transition")
        return record

    def list_decisions(self, *, credential: str, project_id: str) -> tuple[DecisionRecord, ...]:
        principal = self._resolve(_required(credential, "credential"))
        if principal is None or principal.principal_type != "HUMAN":
            raise GovernanceError("an authenticated human principal is required")
        if not ({"scc.governance.audit", "scc.governance.approve"} & principal.roles):
            raise GovernanceError("principal lacks governance audit access")
        project_id = _required(project_id, "project_id")
        if project_id not in principal.project_ids:
            raise GovernanceError("principal has no grant for this project")
        with self._connection() as db:
            rows = db.execute(
                "SELECT * FROM governance_decisions WHERE project_id=? ORDER BY created_at, decision_id",
                (project_id,),
            ).fetchall()
        records = []
        for row in rows:
            record = DecisionRecord(**dict(row))
            body = {
                "decision_id": record.decision_id,
                "idempotency_key": record.idempotency_key,
                "project_id": record.project_id,
                "request_id": record.request_id,
                "route": record.route,
                "stage": record.stage,
                "dossier_digest_sha256": record.dossier_digest_sha256,
                "decision": record.decision,
                "rationale": record.rationale,
                "actor_id": record.actor_id,
                "actor_type": record.actor_type,
                "created_at": record.created_at,
            }
            if record.digest_version >= 2:
                body.update(phase_id=record.phase_id, sequence_id=record.sequence_id, digest_version=record.digest_version)
            if _digest(body) != record.record_digest_sha256:
                raise GovernanceError("stored governance record digest is invalid")
            records.append(record)
        return tuple(records)


    def commit_transition(
        self, *, credential: str, transition_id: str, idempotency_key: str,
        decision_id: str, project_id: str, request_id: str, route: str,
        stage: int, dossier_digest_sha256: str,
        phase_id: str | None = None, sequence_id: str | None = None,
    ) -> dict:
        """Persist a lifecycle transition only after an exact approved decision."""
        principal = self._resolve(_required(credential, "credential"))
        if principal is None or principal.principal_type != "HUMAN":
            raise GovernanceError("an authenticated human principal is required")
        if "scc.governance.transition" not in principal.roles:
            raise GovernanceError("principal lacks scc.governance.transition")
        transition_id = _required(transition_id, "transition_id")
        idempotency_key = _required(idempotency_key, "idempotency_key")
        identity = historical_identity(route, stage) if phase_id is None and sequence_id is None else validate_identity(
            route=route, stage=stage, phase_id=phase_id or "", sequence_id=sequence_id or "",
        )
        project_id = _required(project_id, "project_id")
        request_id = _required(request_id, "request_id")
        route = _required(route, "route").upper()
        approval = self.authorize_transition(
            credential=credential, decision_id=decision_id, project_id=project_id,
            request_id=request_id, route=route, stage=stage,
            dossier_digest_sha256=dossier_digest_sha256,
            phase_id=identity.phase_id, sequence_id=identity.sequence_id,
        )
        created_at = datetime.now(UTC).isoformat()
        body = {
            "transition_id": transition_id, "idempotency_key": idempotency_key,
            "decision_id": approval.decision_id, "project_id": project_id,
            "request_id": request_id, "route": route, "stage": stage,
            "dossier_digest_sha256": dossier_digest_sha256,
            "approval_record_digest_sha256": approval.record_digest_sha256,
            "actor_id": principal.principal_id, "created_at": created_at,
            "phase_id": approval.phase_id, "sequence_id": approval.sequence_id,
            "digest_version": 2,
        }
        transition_digest = _digest(body)
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT * FROM lifecycle_transitions WHERE idempotency_key=?",
                (idempotency_key,),
            ).fetchone()
            if existing:
                stable_fields = (
                    "transition_id", "idempotency_key", "decision_id", "project_id",
                    "request_id", "route", "stage", "dossier_digest_sha256",
                    "approval_record_digest_sha256", "actor_id", "phase_id", "sequence_id",
                )
                existing_item = dict(existing)
                existing_body = {key: existing_item[key] for key in (
                    "transition_id", "idempotency_key", "decision_id", "project_id",
                    "request_id", "route", "stage", "dossier_digest_sha256",
                    "approval_record_digest_sha256", "actor_id", "created_at",
                )}
                if existing_item.get("digest_version", 1) >= 2:
                    existing_body.update(
                        phase_id=existing_item["phase_id"],
                        sequence_id=existing_item["sequence_id"],
                        digest_version=existing_item["digest_version"],
                    )
                if _digest(existing_body) != existing_item["transition_digest_sha256"]:
                    raise GovernanceError("stored lifecycle transition digest is invalid")
                same = all(existing[key] == body[key] for key in stable_fields)
                if existing_item.get("digest_version", 1) >= 2:
                    same = same and existing_item["digest_version"] == body["digest_version"]
                if not same:
                    raise GovernanceError("transition idempotency key was reused with different content")
                db.execute("COMMIT")
                return existing_item
            # A request is bound to one lifecycle route. Switching A/B/C
            # requires a separately governed replanification event; an ordinary
            # stage transition must never silently start a second route.
            route_rows = db.execute(
                """
                SELECT DISTINCT route FROM lifecycle_transitions
                WHERE project_id=? AND request_id=?
                """,
                (project_id, request_id),
            ).fetchall()
            established_routes = {str(row["route"]) for row in route_rows}
            if established_routes and established_routes != {route}:
                raise GovernanceError(
                    "lifecycle route is already established; route changes require governed replanification"
                )

            # Enforce the lifecycle order inside the same write transaction.
            # The append-only ledger is the source of truth; callers cannot bypass
            # this check by invoking the store directly or racing another writer.
            prior_rows = db.execute(
                """
                SELECT stage FROM lifecycle_transitions
                WHERE project_id=? AND request_id=? AND route=? AND sequence_id=?
                ORDER BY stage
                """,
                (project_id, request_id, route, identity.sequence_id),
            ).fetchall()
            prior_stages = [int(row["stage"]) for row in prior_rows]
            if stage == 1:
                if prior_stages:
                    raise GovernanceError(
                        "stage 1 cannot be committed after a lifecycle transition already exists"
                    )
            else:
                required_predecessors = set(range(1, stage))
                if not required_predecessors.issubset(set(prior_stages)):
                    missing = sorted(required_predecessors - set(prior_stages))
                    raise GovernanceError(
                        f"stage {stage} requires all earlier accepted transitions; missing stages {missing}"
                    )
                if stage in prior_stages:
                    raise GovernanceError(
                        f"stage {stage} already has a committed transition"
                    )
                if any(existing_stage > stage for existing_stage in prior_stages):
                    raise GovernanceError(
                        "lifecycle transition cannot move backwards after a later stage"
                    )
            db.execute("""
                INSERT INTO lifecycle_transitions (
                    transition_id,idempotency_key,decision_id,project_id,request_id,
                    route,stage,dossier_digest_sha256,approval_record_digest_sha256,
                    actor_id,created_at,phase_id,sequence_id,digest_version,transition_digest_sha256
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (*body.values(), transition_digest))
            db.execute("COMMIT")
        return {**body, "transition_digest_sha256": transition_digest}

    def list_transitions(self, *, credential: str, project_id: str) -> tuple[dict, ...]:
        principal = self._resolve(_required(credential, "credential"))
        if principal is None or principal.principal_type != "HUMAN":
            raise GovernanceError("an authenticated human principal is required")
        if not ({"scc.governance.audit", "scc.governance.transition"} & principal.roles):
            raise GovernanceError("principal lacks lifecycle audit access")
        if project_id not in principal.project_ids:
            raise GovernanceError("principal has no grant for this project")
        with self._connection() as db:
            rows = db.execute(
                "SELECT * FROM lifecycle_transitions WHERE project_id=? ORDER BY created_at, transition_id",
                (project_id,),
            ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            body = {key: item[key] for key in (
                "transition_id", "idempotency_key", "decision_id", "project_id",
                "request_id", "route", "stage", "dossier_digest_sha256",
                "approval_record_digest_sha256", "actor_id", "created_at",
            )}
            if item.get("digest_version", 1) >= 2:
                body.update(
                    phase_id=item["phase_id"], sequence_id=item["sequence_id"],
                    digest_version=item["digest_version"],
                )
            if _digest(body) != item["transition_digest_sha256"]:
                raise GovernanceError("stored lifecycle transition digest is invalid")
            result.append(item)
        return tuple(result)
