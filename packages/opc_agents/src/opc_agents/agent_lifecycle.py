"""SCC-governed lifecycle for OPC specialist agents.

This module is an integration boundary, not an identity provider. A production SCC
adapter must validate the referenced decision against authenticated SCC identity,
project scope, agent/version/digest, action and required authority before returning.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Protocol


class AgentLifecycleError(ValueError):
    pass


def _required(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AgentLifecycleError(f"{field} must be non-empty")
    return value.strip()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hash(value: dict) -> str:
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class AgentIntake:
    """Initial formulation: why the agent is needed and what it must solve or integrate."""
    intake_id: str
    project_id: str
    requested_by: str
    request_origin: str
    problem_statement: str
    expected_outcome: str
    required_knowledge: tuple[str, ...]
    required_integrations: tuple[str, ...]
    data_domains: tuple[str, ...]
    constraints: tuple[str, ...]
    out_of_scope: tuple[str, ...]
    success_metrics: tuple[str, ...]

    def __post_init__(self):
        for field in ("intake_id", "project_id", "requested_by", "request_origin",
                      "problem_statement", "expected_outcome"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        if self.request_origin not in {"OWNER", "PO", "DIRECTOR"}:
            raise AgentLifecycleError("request_origin must be OWNER, PO or DIRECTOR")
        for field in ("required_knowledge", "required_integrations", "data_domains",
                      "constraints", "out_of_scope", "success_metrics"):
            values = getattr(self, field)
            if isinstance(values, (str, bytes)):
                raise AgentLifecycleError(f"{field} must be a tuple/list of strings")
            normalized = tuple(_required(v, field) for v in values)
            if len(normalized) != len(set(normalized)):
                raise AgentLifecycleError(f"{field} contains duplicates")
            object.__setattr__(self, field, normalized)
        if not self.problem_statement or not self.expected_outcome:
            raise AgentLifecycleError("problem and expected outcome are mandatory")
        if not self.success_metrics:
            raise AgentLifecycleError("at least one measurable success metric is required")


class SCCDecisionPort(Protocol):
    """Trusted SCC adapter. Must fail closed and validate identity and exact scope."""
    def assert_authorized(self, *, decision_ref: str, action: str, project_id: str,
                          agent_id: str, version: str, definition_digest: str,
                          actor_ref: str) -> None: ...


@dataclass(frozen=True)
class AgentLifecycleRecord:
    project_id: str
    agent_id: str
    version: str
    state: str
    definition_digest: str
    last_decision_ref: str
    updated_at: str


class SQLiteAgentLifecycleLedger:
    """Append-only state-transition journal; current state is derived from its events."""

    STATES = {"APPROVED", "ACTIVE", "SUSPENDED", "RETIRED"}

    def __init__(self, database: str | Path):
        self.database = str(database)
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS agent_lifecycle_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    version TEXT NOT NULL,
                    state TEXT NOT NULL,
                    definition_digest TEXT NOT NULL,
                    decision_ref TEXT NOT NULL,
                    actor_ref TEXT NOT NULL,
                    rationale TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    event_digest TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_agent_lifecycle_scope
                ON agent_lifecycle_events(project_id, agent_id, version, event_id);
                CREATE TRIGGER IF NOT EXISTS agent_lifecycle_no_update
                BEFORE UPDATE ON agent_lifecycle_events BEGIN
                    SELECT RAISE(ABORT, 'agent lifecycle events are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS agent_lifecycle_no_delete
                BEFORE DELETE ON agent_lifecycle_events BEGIN
                    SELECT RAISE(ABORT, 'agent lifecycle events are append-only');
                END;
            """)

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.database)
        db.row_factory = sqlite3.Row
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def current(self, project_id: str, agent_id: str, version: str) -> AgentLifecycleRecord | None:
        with self._db() as db:
            row = db.execute("""
                SELECT * FROM agent_lifecycle_events
                WHERE project_id=? AND agent_id=? AND version=?
                ORDER BY event_id DESC LIMIT 1
            """, (project_id, agent_id, version)).fetchone()
        if row is None:
            return None
        item = dict(row)
        body = {k: item[k] for k in ("project_id", "agent_id", "version", "state",
                "definition_digest", "decision_ref", "actor_ref", "rationale", "occurred_at")}
        if _hash(body) != item["event_digest"]:
            raise AgentLifecycleError("lifecycle event digest mismatch")
        return AgentLifecycleRecord(item["project_id"], item["agent_id"], item["version"],
                                    item["state"], item["definition_digest"],
                                    item["decision_ref"], item["occurred_at"])

    def append(self, *, project_id: str, agent_id: str, version: str, state: str,
               definition_digest: str, decision_ref: str, actor_ref: str,
               rationale: str, allowed_from: set[str]) -> AgentLifecycleRecord:
        values = {k: _required(v, k) for k, v in {
            "project_id": project_id, "agent_id": agent_id, "version": version,
            "definition_digest": definition_digest, "decision_ref": decision_ref,
            "actor_ref": actor_ref, "rationale": rationale}.items()}
        if state not in self.STATES:
            raise AgentLifecycleError("unsupported lifecycle state")
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""
                SELECT state,definition_digest FROM agent_lifecycle_events
                WHERE project_id=? AND agent_id=? AND version=?
                ORDER BY event_id DESC LIMIT 1
            """, (project_id, agent_id, version)).fetchone()
            previous = row["state"] if row else None
            if previous not in allowed_from:
                raise AgentLifecycleError(f"invalid lifecycle transition: {previous} -> {state}")
            if row and row["definition_digest"] != definition_digest:
                raise AgentLifecycleError("definition digest changed within an immutable version")
            body = {**values, "state": state, "occurred_at": _now()}
            digest = _hash(body)
            db.execute("""
                INSERT INTO agent_lifecycle_events
                (project_id,agent_id,version,state,definition_digest,decision_ref,
                 actor_ref,rationale,occurred_at,event_digest)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (body["project_id"], body["agent_id"], body["version"], body["state"],
                  body["definition_digest"], body["decision_ref"], body["actor_ref"],
                  body["rationale"], body["occurred_at"], digest))
        result = self.current(project_id, agent_id, version)
        assert result is not None
        return result


class SCCAgentLifecycleService:
    """Coordinates approved definition records with the authoritative SCC decision port."""

    def __init__(self, definition_store, lifecycle_ledger: SQLiteAgentLifecycleLedger,
                 scc: SCCDecisionPort):
        self.definitions = definition_store
        self.ledger = lifecycle_ledger
        self.scc = scc

    def _definition(self, project_id: str, agent_id: str, version: str):
        record = self.definitions.get(agent_id, version)
        if record.definition.project_id != project_id:
            raise AgentLifecycleError("cross-project agent access denied")
        if record.status != "APPROVED":
            raise AgentLifecycleError("only SCC-approved immutable definitions can enter operations")
        return record

    def _transition(self, *, project_id: str, agent_id: str, version: str,
                    action: str, target: str, decision_ref: str, actor_ref: str,
                    rationale: str, allowed_from: set[str]):
        record = self._definition(project_id, agent_id, version)
        self.scc.assert_authorized(decision_ref=decision_ref, action=action,
            project_id=project_id, agent_id=agent_id, version=version,
            definition_digest=record.definition_digest, actor_ref=actor_ref)
        return self.ledger.append(project_id=project_id, agent_id=agent_id,
            version=version, state=target, definition_digest=record.definition_digest,
            decision_ref=decision_ref, actor_ref=actor_ref, rationale=rationale,
            allowed_from=allowed_from)

    def activate(self, **scope):
        return self._transition(**scope, action="AGENT_ACTIVATE", target="ACTIVE",
                                 allowed_from={"APPROVED", "SUSPENDED"})

    def suspend(self, **scope):
        return self._transition(**scope, action="AGENT_SUSPEND", target="SUSPENDED",
                                 allowed_from={"ACTIVE"})

    def retire(self, **scope):
        return self._transition(**scope, action="AGENT_RETIRE", target="RETIRED",
                                 allowed_from={"APPROVED", "ACTIVE", "SUSPENDED"})

    def approve(self, *, project_id: str, agent_id: str, version: str,
                decision_ref: str, actor_ref: str, rationale: str):
        # Authorize BEFORE mutating the definition store. The SCC decision must be
        # bound to this exact immutable definition digest and project scope.
        proposed = self.definitions.get(agent_id, version)
        if proposed.definition.project_id != project_id or proposed.status != "PROPOSED":
            raise AgentLifecycleError("definition is not a project-scoped proposal")
        self.scc.assert_authorized(decision_ref=decision_ref, action="AGENT_APPROVE",
            project_id=project_id, agent_id=agent_id, version=version,
            definition_digest=proposed.definition_digest, actor_ref=actor_ref)
        approved = self.definitions.approve(agent_id, version, approver=actor_ref,
            approval_ref=decision_ref, project_id=project_id)
        return self.ledger.append(project_id=project_id, agent_id=agent_id,
            version=version, state="APPROVED", definition_digest=approved.definition_digest,
            decision_ref=decision_ref, actor_ref=actor_ref, rationale=rationale,
            allowed_from={None})


@dataclass(frozen=True)
class AgentIntakeRecord:
    intake: AgentIntake
    intake_digest: str
    status: str
    created_at: str


class SQLiteAgentIntakeStore:
    """Persists the initial problem formulation independently from agent definitions."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS agent_intakes (
                    intake_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    intake_digest TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('DRAFT','READY_FOR_DESIGN','CLOSED')),
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS agent_intake_links (
                    intake_id TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    version TEXT NOT NULL,
                    linked_at TEXT NOT NULL,
                    PRIMARY KEY(intake_id, agent_id, version),
                    FOREIGN KEY(intake_id) REFERENCES agent_intakes(intake_id)
                );
                CREATE TRIGGER IF NOT EXISTS agent_intakes_no_delete
                BEFORE DELETE ON agent_intakes BEGIN
                    SELECT RAISE(ABORT, 'agent intakes are retained for audit');
                END;
                CREATE TRIGGER IF NOT EXISTS agent_intake_links_no_update
                BEFORE UPDATE ON agent_intake_links BEGIN
                    SELECT RAISE(ABORT, 'intake links are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS agent_intake_links_no_delete
                BEFORE DELETE ON agent_intake_links BEGIN
                    SELECT RAISE(ABORT, 'intake links are append-only');
                END;
            """)

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.database)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def create(self, intake: AgentIntake, *, ready_for_design: bool = True) -> AgentIntakeRecord:
        payload = {
            key: (list(value) if isinstance(value, tuple) else value)
            for key, value in intake.__dict__.items()
        }
        digest = _hash(payload)
        now = _now()
        status = "READY_FOR_DESIGN" if ready_for_design else "DRAFT"
        with self._db() as db:
            existing = db.execute("SELECT intake_digest FROM agent_intakes WHERE intake_id=?",
                                  (intake.intake_id,)).fetchone()
            if existing:
                if existing["intake_digest"] != digest:
                    raise AgentLifecycleError("intake_id already exists with different content")
                return self.get(intake.intake_id)
            db.execute("INSERT INTO agent_intakes VALUES (?,?,?,?,?,?)",
                       (intake.intake_id, intake.project_id,
                        json.dumps(payload, ensure_ascii=False, sort_keys=True),
                        digest, status, now))
        return self.get(intake.intake_id)

    def get(self, intake_id: str) -> AgentIntakeRecord:
        with self._db() as db:
            row = db.execute("SELECT * FROM agent_intakes WHERE intake_id=?",
                             (intake_id,)).fetchone()
        if row is None:
            raise AgentLifecycleError("agent intake not found")
        payload = json.loads(row["payload_json"])
        for key in ("required_knowledge", "required_integrations", "data_domains",
                    "constraints", "out_of_scope", "success_metrics"):
            payload[key] = tuple(payload[key])
        intake = AgentIntake(**payload)
        if _hash({key: (list(value) if isinstance(value, tuple) else value)
                  for key, value in intake.__dict__.items()}) != row["intake_digest"]:
            raise AgentLifecycleError("agent intake digest mismatch")
        return AgentIntakeRecord(intake, row["intake_digest"], row["status"], row["created_at"])

    def link_definition(self, intake_id: str, definition_record) -> None:
        intake_record = self.get(intake_id)
        definition = definition_record.definition
        if intake_record.status != "READY_FOR_DESIGN":
            raise AgentLifecycleError("intake must be READY_FOR_DESIGN before agent design")
        if intake_record.intake.project_id != definition.project_id:
            raise AgentLifecycleError("intake and agent definition project mismatch")
        if intake_record.intake.request_origin != definition.request_origin:
            raise AgentLifecycleError("intake and definition request origin mismatch")
        if intake_record.intake.requested_by != definition.requested_by:
            raise AgentLifecycleError("intake and definition requester mismatch")
        with self._db() as db:
            db.execute("INSERT OR IGNORE INTO agent_intake_links VALUES (?,?,?,?)",
                       (intake_id, definition.agent_id, definition.version, _now()))
            linked = db.execute(
                "SELECT 1 FROM agent_intake_links WHERE intake_id=? AND agent_id=? AND version=?",
                (intake_id, definition.agent_id, definition.version),
            ).fetchone()
            if linked is None:
                raise AgentLifecycleError("failed to persist intake-to-definition link")

    def linked_definitions(self, intake_id: str) -> tuple[tuple[str, str], ...]:
        self.get(intake_id)
        with self._db() as db:
            rows = db.execute("SELECT agent_id,version FROM agent_intake_links "
                              "WHERE intake_id=? ORDER BY agent_id,version",
                              (intake_id,)).fetchall()
        return tuple((row["agent_id"], row["version"]) for row in rows)


class AgentCreationWorkflow:
    """Creation-stage workflow. Identity and authorization are deliberately deferred."""

    def __init__(self, intake_store: SQLiteAgentIntakeStore, definition_factory):
        self.intakes = intake_store
        self.factory = definition_factory

    def formulate(self, intake: AgentIntake) -> AgentIntakeRecord:
        return self.intakes.create(intake)

    def design_specialist(self, intake_id: str, definition):
        intake = self.intakes.get(intake_id)
        if intake.status != "READY_FOR_DESIGN":
            raise AgentLifecycleError("intake is not ready for specialist design")
        if intake.intake.project_id != definition.project_id:
            raise AgentLifecycleError("cross-project design is not permitted")
        if intake.intake.requested_by != definition.requested_by:
            raise AgentLifecycleError("requester must match the originating intake")
        if intake.intake.request_origin != definition.request_origin:
            raise AgentLifecycleError("request origin must match the originating intake")
        proposed = self.factory.create_specialist(definition)
        self.intakes.link_definition(intake_id, proposed)
        return proposed
