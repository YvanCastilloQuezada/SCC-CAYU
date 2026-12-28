"""Durable, immutable Route B dossier/review registry in SCC's canonical SQLite database."""
from __future__ import annotations

from dataclasses import asdict
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from typing import Any

from .route_b import RouteBDossier, RouteBReview, verify_route_b_dossier, verify_route_b_review


class RouteBStoreError(ValueError):
    """Raised when a Route B record is invalid, missing, or conflicts."""


class SQLiteRouteBStore:
    """Persist digest-verified Route B dossiers and reviews without a second database."""

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database == ":memory:":
            raise ValueError("Route B persistence requires the canonical file-backed SCC database")
        Path(self.database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS route_b_dossiers (
                    dossier_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    stage INTEGER NOT NULL CHECK(stage BETWEEN 1 AND 7),
                    digest_sha256 TEXT NOT NULL CHECK(length(digest_sha256)=64),
                    content_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(project_id, request_id, stage, digest_sha256)
                );
                CREATE INDEX IF NOT EXISTS idx_route_b_dossier_scope
                    ON route_b_dossiers(project_id, request_id, stage, created_at);
                CREATE TABLE IF NOT EXISTS route_b_reviews (
                    review_id TEXT PRIMARY KEY,
                    dossier_id TEXT NOT NULL REFERENCES route_b_dossiers(dossier_id),
                    project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    stage INTEGER NOT NULL CHECK(stage BETWEEN 1 AND 7),
                    dossier_digest_sha256 TEXT NOT NULL CHECK(length(dossier_digest_sha256)=64),
                    review_digest_sha256 TEXT NOT NULL CHECK(length(review_digest_sha256)=64),
                    content_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_route_b_review_dossier
                    ON route_b_reviews(dossier_id, created_at);
                CREATE TABLE IF NOT EXISTS route_b_review_decision_bindings (
                    review_id TEXT PRIMARY KEY REFERENCES route_b_reviews(review_id),
                    decision_id TEXT NOT NULL UNIQUE,
                    decision_record_digest_sha256 TEXT NOT NULL CHECK(length(decision_record_digest_sha256)=64),
                    created_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS route_b_review_bindings_no_update
                    BEFORE UPDATE ON route_b_review_decision_bindings
                    BEGIN SELECT RAISE(ABORT, 'Route B review decision bindings are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_b_review_bindings_no_delete
                    BEFORE DELETE ON route_b_review_decision_bindings
                    BEGIN SELECT RAISE(ABORT, 'Route B review decision bindings are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_b_dossiers_no_update
                    BEFORE UPDATE ON route_b_dossiers
                    BEGIN SELECT RAISE(ABORT, 'Route B dossier registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_b_dossiers_no_delete
                    BEFORE DELETE ON route_b_dossiers
                    BEGIN SELECT RAISE(ABORT, 'Route B dossier registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_b_reviews_no_update
                    BEFORE UPDATE ON route_b_reviews
                    BEGIN SELECT RAISE(ABORT, 'Route B review registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_b_reviews_no_delete
                    BEFORE DELETE ON route_b_reviews
                    BEGIN SELECT RAISE(ABORT, 'Route B review registry is append-only'); END;
            """)

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA synchronous=FULL")
        return db

    def put_dossier(self, dossier_id: str, dossier: RouteBDossier) -> str:
        if not isinstance(dossier_id, str) or not dossier_id.strip():
            raise RouteBStoreError("dossier_id is required")
        if not verify_route_b_dossier(dossier):
            raise RouteBStoreError("Route B dossier failed integrity verification")
        encoded = json.dumps(asdict(dossier), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT content_json FROM route_b_dossiers WHERE dossier_id=?", (dossier_id.strip(),)
            ).fetchone()
            if existing is not None:
                if existing["content_json"] != encoded:
                    raise RouteBStoreError("dossier_id is already bound to different content")
                db.execute("COMMIT")
                return dossier_id.strip()
            db.execute(
                """INSERT INTO route_b_dossiers
                   (dossier_id,project_id,request_id,stage,digest_sha256,content_json,created_at)
                   VALUES(?,?,?,?,?,?,?)""",
                (dossier_id.strip(), dossier.project_id, dossier.request_id, dossier.stage,
                 dossier.digest_sha256, encoded, dossier.created_at),
            )
            db.execute("COMMIT")
        return dossier_id.strip()

    def get_dossier(self, dossier_id: str) -> RouteBDossier:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT content_json FROM route_b_dossiers WHERE dossier_id=?", (dossier_id,)
            ).fetchone()
        if row is None:
            raise RouteBStoreError("Route B dossier not found")
        try:
            dossier = RouteBDossier(**json.loads(row["content_json"]))
        except (TypeError, ValueError, json.JSONDecodeError):
            raise RouteBStoreError("Persisted Route B dossier is malformed") from None
        if not verify_route_b_dossier(dossier):
            raise RouteBStoreError("Persisted Route B dossier integrity verification failed")
        return dossier

    def put_review(self, dossier_id: str, review: RouteBReview) -> str:
        dossier = self.get_dossier(dossier_id)
        if not verify_route_b_review(review, dossier):
            raise RouteBStoreError("Route B review does not match the persisted dossier")
        encoded = json.dumps(asdict(review), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT content_json FROM route_b_reviews WHERE review_id=?", (review.review_id,)
            ).fetchone()
            if existing is not None:
                if existing["content_json"] != encoded:
                    raise RouteBStoreError("review_id is already bound to different content")
                db.execute("COMMIT")
                return review.review_id
            db.execute(
                """INSERT INTO route_b_reviews
                   (review_id,dossier_id,project_id,request_id,stage,dossier_digest_sha256,
                    review_digest_sha256,content_json,created_at)
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (review.review_id, dossier_id, review.project_id, review.request_id, review.stage,
                 review.dossier_digest_sha256, review.digest_sha256, encoded, review.reviewed_at),
            )
            db.execute("COMMIT")
        return review.review_id

    def get_dossier_by_scope(
        self, *, project_id: str, request_id: str, stage: int,
    ) -> RouteBDossier:
        """Return one unique digest-verified dossier for an exact route scope."""
        if not isinstance(project_id, str) or not project_id.strip():
            raise RouteBStoreError("project_id is required")
        if not isinstance(request_id, str) or not request_id.strip():
            raise RouteBStoreError("request_id is required")
        if isinstance(stage, bool) or not isinstance(stage, int) or not 1 <= stage <= 7:
            raise RouteBStoreError("stage must be an integer from 1 through 7")
        with closing(self._connect()) as db:
            rows = db.execute(
                """SELECT dossier_id FROM route_b_dossiers
                   WHERE project_id=? AND request_id=? AND stage=?
                   ORDER BY created_at,dossier_id""",
                (project_id.strip(), request_id.strip(), stage),
            ).fetchall()
        if not rows:
            raise RouteBStoreError("Route B dossier not found for exact scope")
        if len(rows) != 1:
            raise RouteBStoreError("Route B scope resolves to multiple dossier versions; explicit digest selection is required")
        return self.get_dossier(rows[0]["dossier_id"])

    def list_reviews_for_dossier(self, dossier_id: str) -> tuple[RouteBReview, ...]:
        """Return all integrity-verified reviews attached to one persisted dossier."""
        dossier = self.get_dossier(dossier_id)
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT review_id FROM route_b_reviews WHERE dossier_id=? ORDER BY created_at,review_id",
                (dossier_id,),
            ).fetchall()
        reviews = tuple(self.get_review(row["review_id"]) for row in rows)
        if any(not verify_route_b_review(review, dossier) for review in reviews):
            raise RouteBStoreError("Route B review set contains evidence for a different dossier")
        return reviews

    def get_dossier_for_review(self, review_id: str) -> RouteBDossier:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT dossier_id FROM route_b_reviews WHERE review_id=?", (review_id,)
            ).fetchone()
        if row is None:
            raise RouteBStoreError("Route B review not found")
        return self.get_dossier(row["dossier_id"])

    def get_review(self, review_id: str) -> RouteBReview:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT content_json,dossier_id FROM route_b_reviews WHERE review_id=?", (review_id,)
            ).fetchone()
        if row is None:
            raise RouteBStoreError("Route B review not found")
        try:
            review = RouteBReview(**json.loads(row["content_json"]))
        except (TypeError, ValueError, json.JSONDecodeError):
            raise RouteBStoreError("Persisted Route B review is malformed") from None
        dossier = self.get_dossier(row["dossier_id"])
        if not verify_route_b_review(review, dossier):
            raise RouteBStoreError("Persisted Route B review integrity verification failed")
        return review

    def bind_review_decision(
        self, *, review_id: str, decision_id: str,
        decision_record_digest_sha256: str, created_at: str,
    ) -> None:
        for value, field in ((review_id, "review_id"), (decision_id, "decision_id"), (created_at, "created_at")):
            if not isinstance(value, str) or not value.strip():
                raise RouteBStoreError(f"{field} is required")
        if (not isinstance(decision_record_digest_sha256, str)
                or len(decision_record_digest_sha256) != 64
                or any(char not in "0123456789abcdef" for char in decision_record_digest_sha256)):
            raise RouteBStoreError("decision record digest must be lowercase SHA-256")
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM route_b_reviews WHERE review_id=?", (review_id,)).fetchone() is None:
                raise RouteBStoreError("review must be persisted before decision binding")
            existing = db.execute(
                "SELECT * FROM route_b_review_decision_bindings WHERE review_id=? OR decision_id=?",
                (review_id, decision_id),
            ).fetchone()
            if existing is not None:
                same = (
                    existing["review_id"] == review_id
                    and existing["decision_id"] == decision_id
                    and existing["decision_record_digest_sha256"] == decision_record_digest_sha256
                )
                if not same:
                    raise RouteBStoreError("review or decision is already bound to different evidence")
                db.execute("COMMIT")
                return
            db.execute(
                """INSERT INTO route_b_review_decision_bindings
                   (review_id,decision_id,decision_record_digest_sha256,created_at)
                   VALUES(?,?,?,?)""",
                (review_id, decision_id, decision_record_digest_sha256, created_at),
            )
            db.execute("COMMIT")

    def get_review_decision_binding(self, review_id: str) -> dict[str, str]:
        with closing(self._connect()) as db:
            row = db.execute(
                """SELECT review_id,decision_id,decision_record_digest_sha256,created_at
                   FROM route_b_review_decision_bindings WHERE review_id=?""", (review_id,)
            ).fetchone()
        if row is None:
            raise RouteBStoreError("Route B review has no persisted governance decision binding")
        return dict(row)
