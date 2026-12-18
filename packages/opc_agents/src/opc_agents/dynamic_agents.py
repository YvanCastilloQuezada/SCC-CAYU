"""Governed lifecycle for highly specialized OPC agents.

A proposed agent is a role definition, not a running process. Activation requires an
independent SCC approval reference. Runtime identity, tools and permissions are resolved
by SCC/CAYU policy and are never granted by this module.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import re
import sqlite3
from pathlib import Path
from typing import Iterable


class AgentDefinitionError(ValueError):
    pass


def _text(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AgentDefinitionError(f"{name} must be non-empty")
    return value.strip()


def _items(values: Iterable[str], name: str, *, required: bool = True) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise AgentDefinitionError(f"{name} must be a collection")
    result = tuple(_text(value, name) for value in values)
    if len(result) != len(set(result)):
        raise AgentDefinitionError(f"{name} must not contain duplicates")
    if required and not result:
        raise AgentDefinitionError(f"{name} must not be empty")
    return result


def _digest(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class AgentDefinition:
    agent_id: str
    name: str
    discipline: str
    specialization: str
    purpose: str
    project_id: str
    competencies: tuple[str, ...]
    responsibilities: tuple[str, ...]
    deliverables: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    exclusions: tuple[str, ...]
    knowledge_sources: tuple[str, ...]
    requested_by: str
    request_origin: str
    version: str = "1.0.0"

    def __post_init__(self):
        for name in ("agent_id", "name", "discipline", "specialization", "purpose",
                     "project_id", "requested_by", "request_origin", "version"):
            object.__setattr__(self, name, _text(getattr(self, name), name))
        if not re.fullmatch(r"opc\.specialist\.[a-z0-9]+(?:[._-][a-z0-9]+)*", self.agent_id):
            raise AgentDefinitionError("agent_id must use opc.specialist.<slug>")
        if self.request_origin not in {"OWNER", "PO", "DIRECTOR"}:
            raise AgentDefinitionError("request_origin must be OWNER, PO or DIRECTOR")
        if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", self.version):
            raise AgentDefinitionError("version must be semantic X.Y.Z")
        for name in ("competencies", "responsibilities", "deliverables",
                     "acceptance_criteria", "exclusions"):
            object.__setattr__(self, name, _items(getattr(self, name), name))
        object.__setattr__(self, "knowledge_sources",
                           _items(self.knowledge_sources, "knowledge_sources", required=False))

    def canonical_payload(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class AgentDefinitionRecord:
    definition: AgentDefinition
    status: str
    definition_digest: str
    approval_ref: str | None
    created_at: str
    updated_at: str


class SQLiteAgentDefinitionStore:
    """Append-only definition versions; status changes are separately audited events."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS agent_definitions (
                    agent_id TEXT NOT NULL,
                    version TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    definition_digest TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('PROPOSED','APPROVED','REJECTED','DEPRECATED')),
                    approval_ref TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY(agent_id, version)
                );
                CREATE TABLE IF NOT EXISTS agent_definition_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id TEXT NOT NULL,
                    version TEXT NOT NULL,
                    from_status TEXT,
                    to_status TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    approval_ref TEXT,
                    occurred_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS agent_definitions_no_delete
                BEFORE DELETE ON agent_definitions BEGIN
                    SELECT RAISE(ABORT, 'agent definitions are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS agent_definition_events_no_update
                BEFORE UPDATE ON agent_definition_events BEGIN
                    SELECT RAISE(ABORT, 'agent definition events are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS agent_definition_events_no_delete
                BEFORE DELETE ON agent_definition_events BEGIN
                    SELECT RAISE(ABORT, 'agent definition events are append-only');
                END;
            """)

    @contextmanager
    def _connect(self):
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

    def propose(self, definition: AgentDefinition) -> AgentDefinitionRecord:
        payload = definition.canonical_payload()
        digest = _digest(payload)
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            existing = db.execute(
                "SELECT definition_digest FROM agent_definitions WHERE agent_id=? AND version=?",
                (definition.agent_id, definition.version),
            ).fetchone()
            if existing:
                if existing["definition_digest"] == digest:
                    return self.get(definition.agent_id, definition.version)
                raise AgentDefinitionError("agent_id/version already exists with different content")
            db.execute(
                """INSERT INTO agent_definitions
                (agent_id,version,project_id,payload_json,definition_digest,status,approval_ref,created_at,updated_at)
                VALUES (?,?,?,?,?,'PROPOSED',NULL,?,?)""",
                (definition.agent_id, definition.version, definition.project_id,
                 json.dumps(payload, ensure_ascii=False, sort_keys=True), digest, now, now),
            )
            db.execute(
                """INSERT INTO agent_definition_events
                (agent_id,version,from_status,to_status,actor,approval_ref,occurred_at)
                VALUES (?,?,NULL,'PROPOSED',?,NULL,?)""",
                (definition.agent_id, definition.version, definition.requested_by, now),
            )
        return self.get(definition.agent_id, definition.version)

    def approve(self, agent_id: str, version: str, *, approver: str,
                approval_ref: str, project_id: str) -> AgentDefinitionRecord:
        approver = _text(approver, "approver")
        approval_ref = _text(approval_ref, "approval_ref")
        current = self.get(agent_id, version)
        if current.definition.project_id != project_id:
            raise AgentDefinitionError("approval project scope mismatch")
        if current.status != "PROPOSED":
            raise AgentDefinitionError("only PROPOSED definitions can be approved")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            db.execute(
                """UPDATE agent_definitions SET status='APPROVED',approval_ref=?,updated_at=?
                WHERE agent_id=? AND version=? AND status='PROPOSED'""",
                (approval_ref, now, agent_id, version),
            )
            db.execute(
                """INSERT INTO agent_definition_events
                (agent_id,version,from_status,to_status,actor,approval_ref,occurred_at)
                VALUES (?,?,'PROPOSED','APPROVED',?,?,?)""",
                (agent_id, version, approver, approval_ref, now),
            )
        return self.get(agent_id, version)

    def reject(self, agent_id: str, version: str, *, reviewer: str,
               decision_ref: str, project_id: str) -> AgentDefinitionRecord:
        reviewer = _text(reviewer, "reviewer")
        decision_ref = _text(decision_ref, "decision_ref")
        current = self.get(agent_id, version)
        if current.definition.project_id != project_id:
            raise AgentDefinitionError("rejection project scope mismatch")
        if current.status != "PROPOSED":
            raise AgentDefinitionError("only PROPOSED definitions can be rejected")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            db.execute(
                """UPDATE agent_definitions SET status='REJECTED',approval_ref=?,updated_at=?
                WHERE agent_id=? AND version=? AND status='PROPOSED'""",
                (decision_ref, now, agent_id, version),
            )
            db.execute(
                """INSERT INTO agent_definition_events
                (agent_id,version,from_status,to_status,actor,approval_ref,occurred_at)
                VALUES (?,?,'PROPOSED','REJECTED',?,?,?)""",
                (agent_id, version, reviewer, decision_ref, now),
            )
        return self.get(agent_id, version)

    def get(self, agent_id: str, version: str) -> AgentDefinitionRecord:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM agent_definitions WHERE agent_id=? AND version=?",
                (agent_id, version),
            ).fetchone()
        if row is None:
            raise AgentDefinitionError("agent definition not found")
        payload = json.loads(row["payload_json"])
        definition = AgentDefinition(**{
            **payload,
            **{key: tuple(value) for key, value in payload.items()
               if isinstance(value, list)},
        })
        if _digest(definition.canonical_payload()) != row["definition_digest"]:
            raise AgentDefinitionError("agent definition digest mismatch")
        return AgentDefinitionRecord(
            definition, row["status"], row["definition_digest"],
            row["approval_ref"], row["created_at"], row["updated_at"],
        )

    def list_project(self, project_id: str, *, approved_only: bool = False) -> tuple[AgentDefinitionRecord, ...]:
        with self._connect() as db:
            query = "SELECT agent_id,version FROM agent_definitions WHERE project_id=?"
            args: list[str] = [project_id]
            if approved_only:
                query += " AND status='APPROVED'"
            query += " ORDER BY agent_id,version"
            rows = db.execute(query, args).fetchall()
        return tuple(self.get(row["agent_id"], row["version"]) for row in rows)


class AgentDefinitionFactory:
    """Creates proposed role definitions; activation is an explicit SCC-governed step."""

    def __init__(self, store: SQLiteAgentDefinitionStore, known_agent_ids: Iterable[str] = ()):
        self.store = store
        self.known_agent_ids = set(known_agent_ids)

    def create_specialist(self, definition: AgentDefinition) -> AgentDefinitionRecord:
        if definition.agent_id in self.known_agent_ids:
            raise AgentDefinitionError("agent already exists in the base OPC catalog")
        # Creation never activates a role or grants model, tools, permissions or runtime access.
        return self.store.propose(definition)

    def create_revision(self, previous_version: str,
                        definition: AgentDefinition) -> AgentDefinitionRecord:
        """Create a new immutable version; never edit the previous approved/proposed record."""
        if definition.agent_id in self.known_agent_ids:
            raise AgentDefinitionError("agent already exists in the base OPC catalog")
        previous = self.store.get(definition.agent_id, previous_version)
        if previous.definition.project_id != definition.project_id:
            raise AgentDefinitionError("revision cannot change project scope")
        if not re.fullmatch(r"(0|[1-9]\d*)\\.(0|[1-9]\d*)\\.(0|[1-9]\d*)", previous_version):
            raise AgentDefinitionError("previous_version must use strict semantic X.Y.Z")
        if definition.version == previous_version:
            raise AgentDefinitionError("revision must use a new semantic version")
        old = tuple(int(part) for part in previous_version.split("."))
        new = tuple(int(part) for part in definition.version.split("."))
        if new <= old:
            raise AgentDefinitionError("revision version must increase monotonically")
        return self.store.propose(definition)
