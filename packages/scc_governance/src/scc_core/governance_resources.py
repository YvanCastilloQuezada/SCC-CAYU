"""Immutable SCC revisions for resources subject to governance decisions.

The registry stores canonical content revisions in the existing SCC SQLite
file. Approval is deliberately not stored here: it is resolved independently
from resource-scoped governance decisions for the exact revision and digest.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from typing import Any

from .errors import NotFoundError, ValidationError
from .models import new_id

_RESOURCE_TYPES = frozenset({
    "project_profile_revision",
    "preparation_bundle_revision",
    "prompt_validation_policy_revision",
})
_MAX_CONTENT_BYTES = 1_048_576


class GovernanceResourceStore:
    """Append-only revision registry sharing the canonical SQLiteStore database."""

    def __init__(self, store: Any) -> None:
        database = getattr(store, "database", None)
        if not isinstance(database, str) or not database:
            raise TypeError("store must expose the canonical SQLite database path")
        if database == ":memory:":
            raise ValueError(
                "GovernanceResourceStore requires a file-backed canonical SQLite database"
            )
        self.database = database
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
                CREATE TABLE IF NOT EXISTS governance_resource_revisions (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    resource_type TEXT NOT NULL CHECK(resource_type IN (
                        'project_profile_revision', 'preparation_bundle_revision',
                        'prompt_validation_policy_revision'
                    )),
                    resource_id TEXT NOT NULL,
                    revision INTEGER NOT NULL CHECK(revision > 0),
                    content_json TEXT NOT NULL,
                    content_digest TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(project_id, resource_type, resource_id, revision)
                );
                CREATE INDEX IF NOT EXISTS idx_governance_resource_current
                    ON governance_resource_revisions(
                        project_id, resource_type, resource_id, revision DESC
                    );
                CREATE TRIGGER IF NOT EXISTS governance_resource_no_update
                    BEFORE UPDATE ON governance_resource_revisions
                    BEGIN
                        SELECT RAISE(ABORT, 'governance resource revisions are immutable');
                    END;
                CREATE TRIGGER IF NOT EXISTS governance_resource_no_delete
                    BEFORE DELETE ON governance_resource_revisions
                    BEGIN
                        SELECT RAISE(ABORT, 'governance resource revisions cannot be deleted');
                    END;
            """)
            # Upgrade the original CHECK constraint without creating a second table
            # or changing existing revision rows. SQLite cannot alter CHECK in place.
            row = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name='governance_resource_revisions'"
            ).fetchone()
            table_sql = "" if row is None else row["sql"]
            if "prompt_validation_policy_revision" not in table_sql:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("""
                    CREATE TABLE governance_resource_revisions_v2 (
                        sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                        project_id TEXT NOT NULL REFERENCES projects(project_id),
                        resource_type TEXT NOT NULL CHECK(resource_type IN (
                            'project_profile_revision', 'preparation_bundle_revision',
                            'prompt_validation_policy_revision'
                        )),
                        resource_id TEXT NOT NULL,
                        revision INTEGER NOT NULL CHECK(revision > 0),
                        content_json TEXT NOT NULL,
                        content_digest TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        UNIQUE(project_id, resource_type, resource_id, revision)
                    )
                """)
                conn.execute("""
                    INSERT INTO governance_resource_revisions_v2(
                        sequence, project_id, resource_type, resource_id, revision,
                        content_json, content_digest, created_at
                    )
                    SELECT sequence, project_id, resource_type, resource_id, revision,
                           content_json, content_digest, created_at
                    FROM governance_resource_revisions
                """)
                conn.execute("DROP TABLE governance_resource_revisions")
                conn.execute(
                    "ALTER TABLE governance_resource_revisions_v2 RENAME TO governance_resource_revisions"
                )
                conn.execute("""
                    CREATE INDEX idx_governance_resource_current
                    ON governance_resource_revisions(
                        project_id, resource_type, resource_id, revision DESC
                    )
                """)
                conn.execute("""
                    CREATE TRIGGER governance_resource_no_update
                    BEFORE UPDATE ON governance_resource_revisions
                    BEGIN
                        SELECT RAISE(ABORT, 'governance resource revisions are immutable');
                    END
                """)
                conn.execute("""
                    CREATE TRIGGER governance_resource_no_delete
                    BEFORE DELETE ON governance_resource_revisions
                    BEGIN
                        SELECT RAISE(ABORT, 'governance resource revisions cannot be deleted');
                    END
                """)
                conn.commit()

    @staticmethod
    def _validate_identity(project_id: str, resource_type: str, resource_id: str) -> None:
        for name, value in (("project_id", project_id), ("resource_id", resource_id)):
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValidationError(f"{name} must be a non-empty bounded string")
        if not isinstance(resource_type, str) or resource_type not in _RESOURCE_TYPES:
            raise ValidationError("unsupported governance resource type")

    @staticmethod
    def _canonical_content(content: dict[str, Any]) -> tuple[str, str]:
        if not isinstance(content, dict):
            raise ValidationError("governance resource content must be an object")
        try:
            encoded = json.dumps(
                content, sort_keys=True, separators=(",", ":"),
                ensure_ascii=False, allow_nan=False,
            )
        except (TypeError, ValueError) as exc:
            raise ValidationError("governance resource content must be valid JSON data") from exc
        if len(encoded.encode("utf-8")) > _MAX_CONTENT_BYTES:
            raise ValidationError("governance resource content exceeds the 1 MiB limit")
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        return encoded, digest

    def create_revision(
        self, *, project_id: str, resource_type: str, resource_id: str,
        content: dict[str, Any],
    ) -> dict[str, Any]:
        """Append a new immutable revision; does not approve or activate it."""
        self._validate_identity(project_id, resource_type, resource_id)
        content_json, content_digest = self._canonical_content(content)
        created_at = datetime.now(timezone.utc).isoformat()
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute(
                "SELECT 1 FROM projects WHERE project_id=?", (project_id,)
            ).fetchone() is None:
                raise NotFoundError(f"Project not found: {project_id}")
            revision = conn.execute(
                """SELECT COALESCE(MAX(revision), 0) + 1 AS next_revision
                   FROM governance_resource_revisions
                   WHERE project_id=? AND resource_type=? AND resource_id=?""",
                (project_id, resource_type, resource_id),
            ).fetchone()["next_revision"]
            conn.execute(
                """INSERT INTO governance_resource_revisions(
                    project_id, resource_type, resource_id, revision,
                    content_json, content_digest, created_at
                ) VALUES(?,?,?,?,?,?,?)""",
                (project_id, resource_type, resource_id, revision,
                 content_json, content_digest, created_at),
            )
            event_id = new_id("evt")
            event_payload = {
                "project_id": project_id, "resource_type": resource_type,
                "resource_id": resource_id, "revision": revision,
                "content_digest": content_digest,
            }
            conn.execute(
                """INSERT INTO audit_events(
                    event_id, aggregate_type, aggregate_id, event_type,
                    occurred_at, payload_json
                ) VALUES(?,?,?,?,?,?)""",
                (
                    event_id,
                    "governance_resource",
                    json.dumps([project_id, resource_type, resource_id], ensure_ascii=False, separators=(",", ":")),
                    "governance.resource_revision.created",
                    created_at,
                 json.dumps(event_payload, sort_keys=True, separators=(",", ":"))),
            )
            conn.commit()
        return {
            **event_payload, "content": json.loads(content_json),
            "created_at": created_at, "event_id": event_id,
        }

    def get_revision(
        self, *, project_id: str, resource_type: str, resource_id: str,
        revision: int,
    ) -> dict[str, Any]:
        self._validate_identity(project_id, resource_type, resource_id)
        if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
            raise ValidationError("revision must be a positive integer")
        with closing(self._connect()) as conn:
            row = conn.execute(
                """SELECT * FROM governance_resource_revisions
                   WHERE project_id=? AND resource_type=? AND resource_id=? AND revision=?""",
                (project_id, resource_type, resource_id, revision),
            ).fetchone()
        if row is None:
            raise NotFoundError("governance resource revision was not found")
        return self._row_binding(row)

    def resolve_current(
        self, project_id: str, resource_type: str, resource_id: str,
    ) -> dict[str, Any] | None:
        """Return the latest canonical binding for GovernanceDecisionService."""
        self._validate_identity(project_id, resource_type, resource_id)
        with closing(self._connect()) as conn:
            row = conn.execute(
                """SELECT * FROM governance_resource_revisions
                   WHERE project_id=? AND resource_type=? AND resource_id=?
                   ORDER BY revision DESC LIMIT 1""",
                (project_id, resource_type, resource_id),
            ).fetchone()
        return None if row is None else self._row_binding(row)

    @classmethod
    def _row_binding(cls, row: sqlite3.Row) -> dict[str, Any]:
        content_json = row["content_json"]
        content = json.loads(content_json)
        encoded, digest = cls._canonical_content(content)
        if encoded != content_json or digest != row["content_digest"]:
            raise ValidationError("persisted governance resource digest is invalid")
        return {
            "project_id": row["project_id"],
            "resource_type": row["resource_type"],
            "resource_id": row["resource_id"],
            "revision": row["revision"],
            "content_digest": row["content_digest"],
            "content": content,
            "created_at": row["created_at"],
        }

    def validate_revision(
        self, *, project_id: str, resource_type: str, resource_id: str,
        revision: int,
    ) -> dict[str, Any]:
        """Read back, verify digest and validate the strict domain schema."""
        from .governance_resource_schemas import validate_governance_resource

        binding = self.get_revision(
            project_id=project_id, resource_type=resource_type,
            resource_id=resource_id, revision=revision,
        )
        validate_governance_resource(
            resource_type, binding["content"], project_id=project_id,
        )
        return binding
