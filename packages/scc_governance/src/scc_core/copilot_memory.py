"""Persistent, principal-scoped conversation memory for SCC Copilot.

Messages are append-only. Only user/assistant messages are persisted; trusted
system instructions and tool protocol messages are reconstructed at runtime.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from .errors import ConflictError, NotFoundError, ValidationError
from .models import new_id, utc_now

_MAX_CONTENT_CHARS = 12_000
_MAX_HISTORY = 20
_MAX_PAGE = 100


@dataclass(frozen=True, slots=True)
class CopilotSession:
    session_id: str
    principal_id: str
    project_id: str | None
    request_id: str | None
    title: str
    status: str
    created_at: str
    updated_at: str


@dataclass(frozen=True, slots=True)
class StoredCopilotMessage:
    message_id: str
    session_id: str
    sequence: int
    role: str
    content: str
    created_at: str


class CopilotMemoryStore:
    """SQLite persistence for private Copilot sessions and append-only messages.

    principal_id must come from trusted authentication middleware. This store
    does not authenticate callers and never accepts identity from message text.
    """

    SCHEMA_VERSION = 1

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
                CREATE TABLE IF NOT EXISTS copilot_memory_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS copilot_sessions (
                    session_id TEXT PRIMARY KEY,
                    principal_id TEXT NOT NULL,
                    project_id TEXT REFERENCES projects(project_id),
                    request_id TEXT,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('ACTIVE','ARCHIVED')),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_copilot_sessions_owner
                    ON copilot_sessions(principal_id, updated_at DESC, session_id);
                CREATE TABLE IF NOT EXISTS copilot_messages (
                    message_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL REFERENCES copilot_sessions(session_id),
                    sequence INTEGER NOT NULL CHECK(sequence > 0),
                    role TEXT NOT NULL CHECK(role IN ('user','assistant')),
                    content TEXT NOT NULL,
                    idempotency_key TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE(session_id, sequence),
                    UNIQUE(session_id, idempotency_key)
                );
                CREATE INDEX IF NOT EXISTS idx_copilot_messages_history
                    ON copilot_messages(session_id, sequence);
                CREATE TABLE IF NOT EXISTS copilot_turns (
                    session_id TEXT NOT NULL REFERENCES copilot_sessions(session_id),
                    idempotency_key TEXT NOT NULL,
                    user_message TEXT NOT NULL,
                    state TEXT NOT NULL CHECK(state IN ('RUNNING','COMPLETED')),
                    response_content TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY(session_id,idempotency_key),
                    CHECK((state='RUNNING' AND response_content IS NULL) OR
                          (state='COMPLETED' AND response_content IS NOT NULL))
                );
                CREATE TRIGGER IF NOT EXISTS copilot_messages_no_update
                BEFORE UPDATE ON copilot_messages BEGIN
                    SELECT RAISE(ABORT, 'Copilot messages are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS copilot_messages_no_delete
                BEFORE DELETE ON copilot_messages BEGIN
                    SELECT RAISE(ABORT, 'Copilot messages are append-only');
                END;
            """)
            columns = {row["name"] for row in conn.execute("PRAGMA table_info(copilot_sessions)")}
            if "request_id" not in columns:
                conn.execute("ALTER TABLE copilot_sessions ADD COLUMN request_id TEXT")
            conn.execute(
                "INSERT OR IGNORE INTO copilot_memory_meta(key,value) VALUES('schema_version',?)",
                (str(self.SCHEMA_VERSION),),
            )
            version = int(conn.execute(
                "SELECT value FROM copilot_memory_meta WHERE key='schema_version'"
            ).fetchone()["value"])
            if version != self.SCHEMA_VERSION:
                raise RuntimeError(
                    f"Unsupported Copilot memory schema {version}; "
                    f"expected {self.SCHEMA_VERSION}"
                )

    @staticmethod
    def _principal(principal_id: str) -> str:
        if not isinstance(principal_id, str) or not principal_id.strip() or len(principal_id) > 256:
            raise ValidationError("principal_id must be a non-empty trusted identity")
        return principal_id.strip()

    @staticmethod
    def _session(row: sqlite3.Row) -> CopilotSession:
        return CopilotSession(
            row["session_id"], row["principal_id"], row["project_id"],
            row["request_id"], row["title"], row["status"], row["created_at"], row["updated_at"],
        )

    def create_session(
        self, *, principal_id: str, title: str, project_id: str | None = None,
        request_id: str | None = None,
    ) -> CopilotSession:
        owner = self._principal(principal_id)
        if not isinstance(title, str) or not title.strip() or len(title) > 256:
            raise ValidationError("title must contain 1..256 characters")
        if project_id is not None and (
            not isinstance(project_id, str) or not project_id.strip()
        ):
            raise ValidationError("project_id must be None or a non-empty string")
        if request_id is not None and (
            not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 128
        ):
            raise ValidationError("request_id must be None or a non-empty string")
        if request_id is not None and project_id is None:
            raise ValidationError("request_id requires project_id")
        now = utc_now()
        session = CopilotSession(
            new_id("cps"), owner, project_id, request_id.strip() if request_id else None,
            title.strip(), "ACTIVE", now, now
        )
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            if project_id is not None and conn.execute(
                "SELECT 1 FROM projects WHERE project_id=?", (project_id,)
            ).fetchone() is None:
                raise NotFoundError("SCC project not found")
            if request_id is not None:
                try:
                    row = conn.execute(
                        """SELECT lifecycle_route,status,content_json,content_digest_sha256
                           FROM scc_project_intakes WHERE project_id=? AND request_id=?""",
                        (project_id, request_id.strip()),
                    ).fetchall()
                except sqlite3.OperationalError as exc:
                    if "no such table: scc_project_intakes" in str(exc):
                        raise NotFoundError("selected SCC project request not found") from None
                    raise
                if len(row) != 1:
                    raise NotFoundError("selected SCC project request not found")
                try:
                    intake = json.loads(row[0]["content_json"])
                    digest = hashlib.sha256(json.dumps(
                        intake, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                    ).encode("utf-8")).hexdigest()
                except (TypeError, json.JSONDecodeError):
                    raise ValidationError("persisted SCC project request is malformed") from None
                if (
                    digest != row[0]["content_digest_sha256"]
                    or row[0]["status"] != "ROUTE_SELECTED"
                    or row[0]["lifecycle_route"] not in {"A", "B", "C"}
                    or intake.get("project_id") != project_id
                    or intake.get("request_id") != request_id.strip()
                    or intake.get("status") != "ROUTE_SELECTED"
                    or intake.get("lifecycle_route") != row[0]["lifecycle_route"]
                ):
                    raise ValidationError("selected SCC project request failed integrity or scope validation")
            conn.execute(
                """INSERT INTO copilot_sessions
                   (session_id,principal_id,project_id,request_id,title,status,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (session.session_id, session.principal_id, session.project_id, session.request_id,
                 session.title, session.status, session.created_at, session.updated_at),
            )
            conn.commit()
        return session

    def get_session(self, *, session_id: str, principal_id: str) -> CopilotSession:
        owner = self._principal(principal_id)
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM copilot_sessions WHERE session_id=? AND principal_id=?",
                (session_id, owner),
            ).fetchone()
        if row is None:
            raise NotFoundError("Copilot session not found")
        return self._session(row)

    def list_sessions(
        self, *, principal_id: str, project_id: str | None = None,
        limit: int = 50, offset: int = 0,
    ) -> list[CopilotSession]:
        owner = self._principal(principal_id)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= _MAX_PAGE:
            raise ValidationError("limit must be between 1 and 100")
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            raise ValidationError("offset must be a non-negative integer")
        if project_id is not None and not isinstance(project_id, str):
            raise ValidationError("project_id must be a string or None")
        with closing(self._connect()) as conn:
            if project_id is None:
                rows = conn.execute(
                    """SELECT * FROM copilot_sessions WHERE principal_id=?
                       ORDER BY updated_at DESC,session_id LIMIT ? OFFSET ?""",
                    (owner, limit, offset),
                ).fetchall()
            else:
                rows = conn.execute(
                    """SELECT * FROM copilot_sessions
                       WHERE principal_id=? AND project_id=?
                       ORDER BY updated_at DESC,session_id LIMIT ? OFFSET ?""",
                    (owner, project_id, limit, offset),
                ).fetchall()
        return [self._session(row) for row in rows]

    def append_message(
        self, *, session_id: str, principal_id: str, role: str,
        content: str, idempotency_key: str | None = None,
    ) -> StoredCopilotMessage:
        owner = self._principal(principal_id)
        if not isinstance(role, str) or role not in {"user", "assistant"}:
            raise ValidationError("only user and assistant messages can be persisted")
        if not isinstance(content, str) or not content.strip() or len(content) > _MAX_CONTENT_CHARS:
            raise ValidationError("message content must contain 1..12000 characters")
        if idempotency_key is not None and (
            not isinstance(idempotency_key, str) or not idempotency_key.strip()
            or len(idempotency_key) > 128
        ):
            raise ValidationError("idempotency_key must contain 1..128 characters")
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            session = conn.execute(
                "SELECT status FROM copilot_sessions WHERE session_id=? AND principal_id=?",
                (session_id, owner),
            ).fetchone()
            if session is None:
                raise NotFoundError("Copilot session not found")
            if session["status"] != "ACTIVE":
                raise ConflictError("Copilot session is archived")
            if idempotency_key is not None:
                existing = conn.execute(
                    """SELECT * FROM copilot_messages
                       WHERE session_id=? AND idempotency_key=?""",
                    (session_id, idempotency_key),
                ).fetchone()
                if existing is not None:
                    if existing["role"] != role or existing["content"] != content:
                        raise ConflictError("idempotency key reused with different message")
                    conn.commit()
                    return self._message(existing)
            sequence = conn.execute(
                "SELECT COALESCE(MAX(sequence),0)+1 AS next FROM copilot_messages WHERE session_id=?",
                (session_id,),
            ).fetchone()["next"]
            now = utc_now()
            message = StoredCopilotMessage(
                new_id("cpm"), session_id, sequence, role, content, now
            )
            conn.execute(
                "INSERT INTO copilot_messages VALUES(?,?,?,?,?,?,?)",
                (message.message_id, session_id, sequence, role, content,
                 idempotency_key, now),
            )
            conn.execute(
                "UPDATE copilot_sessions SET updated_at=? WHERE session_id=?",
                (now, session_id),
            )
            conn.commit()
            return message

    def begin_turn(self, *, session_id: str, principal_id: str, idempotency_key: str, user_message: str) -> dict[str, Any]:
        owner = self._principal(principal_id)
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 128:
            raise ValidationError("idempotency_key must contain 1..128 characters")
        if not isinstance(user_message, str) or not user_message.strip() or len(user_message) > _MAX_CONTENT_CHARS:
            raise ValidationError("user_message must contain 1..12000 characters")
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            session = conn.execute("SELECT status FROM copilot_sessions WHERE session_id=? AND principal_id=?", (session_id, owner)).fetchone()
            if session is None: raise NotFoundError("Copilot session not found")
            if session["status"] != "ACTIVE": raise ConflictError("Copilot session is archived")
            key = idempotency_key.strip()
            existing = conn.execute("SELECT * FROM copilot_turns WHERE session_id=? AND idempotency_key=?", (session_id, key)).fetchone()
            if existing is not None:
                if existing["user_message"] != user_message: raise ConflictError("idempotency key reused with different Copilot turn")
                conn.commit()
                if existing["state"] == "COMPLETED": return {"state": "COMPLETED", "response_content": existing["response_content"], "replayed": True}
                raise ConflictError("Copilot turn is already processing; duplicate execution refused")
            now = utc_now()
            sequence = conn.execute("SELECT COALESCE(MAX(sequence),0)+1 AS next FROM copilot_messages WHERE session_id=?", (session_id,)).fetchone()["next"]
            conn.execute("INSERT INTO copilot_messages VALUES(?,?,?,?,?,?,?)", (new_id("cpm"), session_id, sequence, "user", user_message, key, now))
            conn.execute("INSERT INTO copilot_turns(session_id,idempotency_key,user_message,state,response_content,created_at,updated_at) VALUES(?,?,?,'RUNNING',NULL,?,?)", (session_id, key, user_message, now, now))
            conn.execute("UPDATE copilot_sessions SET updated_at=? WHERE session_id=?", (now, session_id))
            conn.commit()
            return {"state": "RUNNING", "response_content": None, "replayed": False}

    def complete_turn(self, *, session_id: str, principal_id: str, idempotency_key: str, response_content: str) -> None:
        owner = self._principal(principal_id)
        if not isinstance(response_content, str) or not response_content.strip() or len(response_content) > _MAX_CONTENT_CHARS:
            raise ValidationError("response_content must contain 1..12000 characters")
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            turn = conn.execute("SELECT t.state FROM copilot_turns t JOIN copilot_sessions s ON s.session_id=t.session_id WHERE t.session_id=? AND t.idempotency_key=? AND s.principal_id=?", (session_id, idempotency_key, owner)).fetchone()
            if turn is None: raise NotFoundError("Copilot turn not found")
            if turn["state"] == "COMPLETED":
                existing = conn.execute(
                    "SELECT response_content FROM copilot_turns WHERE session_id=? AND idempotency_key=?",
                    (session_id, idempotency_key),
                ).fetchone()["response_content"]
                if existing != response_content:
                    raise ConflictError("completed Copilot turn cannot be completed with different content")
                conn.commit()
                return
            sequence = conn.execute("SELECT COALESCE(MAX(sequence),0)+1 AS next FROM copilot_messages WHERE session_id=?", (session_id,)).fetchone()["next"]
            now = utc_now()
            conn.execute("INSERT INTO copilot_messages VALUES(?,?,?,?,?,?,?)", (new_id("cpm"), session_id, sequence, "assistant", response_content, None, now))
            conn.execute("UPDATE copilot_turns SET state='COMPLETED',response_content=?,updated_at=? WHERE session_id=? AND idempotency_key=? AND state='RUNNING'", (response_content, now, session_id, idempotency_key))
            conn.execute("UPDATE copilot_sessions SET updated_at=? WHERE session_id=?", (now, session_id))
            conn.commit()

    def get_turn(self, *, session_id: str, principal_id: str, idempotency_key: str) -> dict[str, Any]:
        """Read one durable turn for its owning principal; never reclaims execution."""
        owner = self._principal(principal_id)
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 128:
            raise ValidationError("idempotency_key must contain 1..128 characters")
        with closing(self._connect()) as conn:
            row = conn.execute(
                """SELECT t.idempotency_key,t.user_message,t.state,t.response_content,
                          t.created_at,t.updated_at
                   FROM copilot_turns t
                   JOIN copilot_sessions s ON s.session_id=t.session_id
                   WHERE t.session_id=? AND t.idempotency_key=? AND s.principal_id=?""",
                (session_id, idempotency_key.strip(), owner),
            ).fetchone()
        if row is None:
            raise NotFoundError("Copilot turn not found")
        return dict(row)

    @staticmethod
    def _message(row: sqlite3.Row) -> StoredCopilotMessage:
        return StoredCopilotMessage(
            row["message_id"], row["session_id"], row["sequence"],
            row["role"], row["content"], row["created_at"],
        )

    def get_history(
        self, *, session_id: str, principal_id: str, limit: int = _MAX_HISTORY
    ):
        owner = self._principal(principal_id)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= _MAX_HISTORY:
            raise ValidationError("history limit must be between 1 and 20")
        with closing(self._connect()) as conn:
            session = conn.execute(
                "SELECT 1 FROM copilot_sessions WHERE session_id=? AND principal_id=?",
                (session_id, owner),
            ).fetchone()
            if session is None:
                raise NotFoundError("Copilot session not found")
            rows = conn.execute(
                """SELECT role,content FROM (
                       SELECT sequence,role,content FROM copilot_messages
                       WHERE session_id=? ORDER BY sequence DESC LIMIT ?
                   ) ORDER BY sequence""",
                (session_id, limit),
            ).fetchall()
        from .copilot import CopilotMessage
        return tuple(CopilotMessage(row["role"], row["content"]) for row in rows)

    def archive_session(self, *, session_id: str, principal_id: str) -> CopilotSession:
        owner = self._principal(principal_id)
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT * FROM copilot_sessions WHERE session_id=? AND principal_id=?",
                (session_id, owner),
            ).fetchone()
            if row is None:
                raise NotFoundError("Copilot session not found")
            if row["status"] == "ARCHIVED":
                conn.commit()
                return self._session(row)
            now = utc_now()
            conn.execute(
                "UPDATE copilot_sessions SET status='ARCHIVED',updated_at=? WHERE session_id=?",
                (now, session_id),
            )
            updated = conn.execute(
                "SELECT * FROM copilot_sessions WHERE session_id=?", (session_id,)
            ).fetchone()
            conn.commit()
        return self._session(updated)



class SCCCopilotSessionService:
    """Binds one Copilot turn to a principal-owned persistent session."""

    def __init__(self, *, copilot, memory: CopilotMemoryStore) -> None:
        if not callable(getattr(copilot, "respond", None)):
            raise ValidationError("copilot must implement respond()")
        if not isinstance(memory, CopilotMemoryStore):
            raise ValidationError("memory must be a CopilotMemoryStore")
        self._copilot = copilot
        self._memory = memory

    def create_session(
        self, *, principal_id: str, title: str, project_id: str | None = None,
        request_id: str | None = None,
    ):
        return self._memory.create_session(
            principal_id=principal_id, title=title, project_id=project_id,
            request_id=request_id,
        )

    def list_sessions(
        self, *, principal_id: str, project_id: str | None = None,
        limit: int = 50, offset: int = 0
    ):
        return self._memory.list_sessions(
            principal_id=principal_id, project_id=project_id,
            limit=limit, offset=offset
        )

    def archive_session(self, *, session_id: str, principal_id: str):
        return self._memory.archive_session(
            session_id=session_id, principal_id=principal_id
        )

    def respond(
        self, *, session_id: str, principal_id: str, user_message: str,
        idempotency_key: str | None = None,
    ):
        # Session ownership and persisted project scope are authoritative.
        session = self._memory.get_session(session_id=session_id, principal_id=principal_id)
        if idempotency_key is not None:
            turn = self._memory.begin_turn(
                session_id=session_id, principal_id=principal_id,
                idempotency_key=idempotency_key, user_message=user_message,
            )
            if turn["state"] == "COMPLETED":
                from .copilot import CopilotResponse
                return CopilotResponse(turn["response_content"], (), 0)
            history = self._memory.get_history(session_id=session_id, principal_id=principal_id)
            history = history[:-1]  # exclude this turn's just-persisted user message
        else:
            history = self._memory.get_history(session_id=session_id, principal_id=principal_id)
            self._memory.append_message(session_id=session_id, principal_id=principal_id, role="user", content=user_message)
        if session.project_id is None:
            response = self._copilot.respond(user_message, history=history)
        else:
            response = self._copilot.respond(user_message, history=history, project_id=session.project_id)
        if response.content:
            if idempotency_key is not None:
                self._memory.complete_turn(
                    session_id=session_id, principal_id=principal_id,
                    idempotency_key=idempotency_key, response_content=response.content,
                )
            else:
                self._memory.append_message(session_id=session_id, principal_id=principal_id, role="assistant", content=response.content)
        return response
