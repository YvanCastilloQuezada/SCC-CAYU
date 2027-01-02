"""Durable Route A Stage 2 dossier/review registry in SCC's canonical SQLite database.

This registry stores the complete typed PreinvestmentDossier and its SCC review.
It is not a second database, approval service, or execution authority.
"""
from __future__ import annotations

from dataclasses import asdict
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from .preinvestment import (
    PreinvestmentDossier,
    PreinvestmentReview,
    verify_preinvestment_dossier,
    verify_preinvestment_review,
)


class PreinvestmentStoreError(ValueError):
    """Raised when a Stage 2 record is invalid, missing, or conflicts."""


class SQLitePreinvestmentStore:
    """Persist immutable Stage 2 dossiers and reviews on the canonical SCC DB."""

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database == ":memory:":
            raise ValueError("Stage 2 persistence requires the canonical file-backed SCC database")
        Path(self.database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS route_a_stage2_dossiers (
                    dossier_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    stage INTEGER NOT NULL CHECK(stage=2),
                    digest_sha256 TEXT NOT NULL CHECK(length(digest_sha256)=64),
                    content_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(project_id, request_id, stage, digest_sha256)
                );
                CREATE INDEX IF NOT EXISTS idx_route_a_stage2_dossier_scope
                    ON route_a_stage2_dossiers(project_id, request_id, stage, created_at);
                CREATE TABLE IF NOT EXISTS route_a_stage2_reviews (
                    review_id TEXT PRIMARY KEY,
                    dossier_id TEXT NOT NULL REFERENCES route_a_stage2_dossiers(dossier_id),
                    project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    dossier_digest_sha256 TEXT NOT NULL CHECK(length(dossier_digest_sha256)=64),
                    review_digest_sha256 TEXT NOT NULL CHECK(length(review_digest_sha256)=64),
                    content_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_route_a_stage2_review_dossier
                    ON route_a_stage2_reviews(dossier_id, created_at);
                CREATE TABLE IF NOT EXISTS route_a_stage2_review_decision_bindings (
                    review_id TEXT PRIMARY KEY REFERENCES route_a_stage2_reviews(review_id),
                    decision_id TEXT NOT NULL UNIQUE,
                    decision_record_digest_sha256 TEXT NOT NULL
                        CHECK(length(decision_record_digest_sha256)=64),
                    created_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS route_a_stage2_dossiers_no_update
                    BEFORE UPDATE ON route_a_stage2_dossiers
                    BEGIN SELECT RAISE(ABORT, 'Stage 2 dossier registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage2_dossiers_no_delete
                    BEFORE DELETE ON route_a_stage2_dossiers
                    BEGIN SELECT RAISE(ABORT, 'Stage 2 dossier registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage2_reviews_no_update
                    BEFORE UPDATE ON route_a_stage2_reviews
                    BEGIN SELECT RAISE(ABORT, 'Stage 2 review registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage2_reviews_no_delete
                    BEFORE DELETE ON route_a_stage2_reviews
                    BEGIN SELECT RAISE(ABORT, 'Stage 2 review registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage2_bindings_no_update
                    BEFORE UPDATE ON route_a_stage2_review_decision_bindings
                    BEGIN SELECT RAISE(ABORT, 'Stage 2 decision bindings are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage2_bindings_no_delete
                    BEFORE DELETE ON route_a_stage2_review_decision_bindings
                    BEGIN SELECT RAISE(ABORT, 'Stage 2 decision bindings are append-only'); END;
            """)

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA synchronous=FULL")
        return db

    @staticmethod
    def _canonical(value: object) -> str:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        )

    def put_dossier(self, dossier_id: str, dossier: PreinvestmentDossier) -> str:
        if not isinstance(dossier_id, str) or not dossier_id.strip():
            raise PreinvestmentStoreError("dossier_id is required")
        if not isinstance(dossier, PreinvestmentDossier) or dossier.stage != 2:
            raise PreinvestmentStoreError("a typed Route A Stage 2 dossier is required")
        if not verify_preinvestment_dossier(dossier):
            raise PreinvestmentStoreError("Stage 2 dossier failed integrity verification")
        encoded = self._canonical(asdict(dossier))
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                """SELECT * FROM route_a_stage2_dossiers
                   WHERE dossier_id=? OR
                     (project_id=? AND request_id=? AND stage=2 AND digest_sha256=?)""",
                (dossier_id.strip(), dossier.project_id, dossier.request_id, dossier.digest_sha256),
            ).fetchone()
            if existing is not None:
                same = (
                    existing["dossier_id"] == dossier_id.strip()
                    and existing["content_json"] == encoded
                    and existing["digest_sha256"] == dossier.digest_sha256
                )
                if not same:
                    raise PreinvestmentStoreError(
                        "dossier identity or project/request/digest is already bound to different content"
                    )
                db.execute("COMMIT")
                return dossier_id.strip()
            db.execute(
                """INSERT INTO route_a_stage2_dossiers
                   (dossier_id,project_id,request_id,stage,digest_sha256,content_json,created_at)
                   VALUES(?,?,?,?,?,?,?)""",
                (dossier_id.strip(), dossier.project_id, dossier.request_id, 2,
                 dossier.digest_sha256, encoded, dossier.created_at),
            )
            db.execute("COMMIT")
        return dossier_id.strip()

    def get_dossier(self, dossier_id: str) -> PreinvestmentDossier:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT content_json,digest_sha256 FROM route_a_stage2_dossiers WHERE dossier_id=?",
                (dossier_id,),
            ).fetchone()
        if row is None:
            raise PreinvestmentStoreError("Stage 2 dossier not found")
        try:
            dossier = PreinvestmentDossier(**json.loads(row["content_json"]))
        except (TypeError, ValueError, json.JSONDecodeError):
            raise PreinvestmentStoreError("persisted Stage 2 dossier is malformed") from None
        if dossier.digest_sha256 != row["digest_sha256"] or not verify_preinvestment_dossier(dossier):
            raise PreinvestmentStoreError("persisted Stage 2 dossier digest is invalid")
        return dossier

    def put_review(self, dossier_id: str, review: PreinvestmentReview) -> str:
        dossier = self.get_dossier(dossier_id)
        if not isinstance(review, PreinvestmentReview) or not verify_preinvestment_review(review, dossier):
            raise PreinvestmentStoreError("Stage 2 review does not match the persisted dossier")
        encoded = self._canonical(asdict(review))
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT content_json,dossier_id FROM route_a_stage2_reviews WHERE review_id=?",
                (review.review_id,),
            ).fetchone()
            if existing is not None:
                if existing["content_json"] != encoded or existing["dossier_id"] != dossier_id:
                    raise PreinvestmentStoreError("review_id is already bound to different content")
                db.execute("COMMIT")
                return review.review_id
            db.execute(
                """INSERT INTO route_a_stage2_reviews
                   (review_id,dossier_id,project_id,request_id,dossier_digest_sha256,
                    review_digest_sha256,content_json,created_at)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (review.review_id, dossier_id, review.project_id, review.request_id,
                 review.dossier_digest_sha256, review.digest_sha256, encoded, review.reviewed_at),
            )
            db.execute("COMMIT")
        return review.review_id

    def get_dossier_for_review(self, review_id: str) -> PreinvestmentDossier:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT dossier_id FROM route_a_stage2_reviews WHERE review_id=?",
                (review_id,),
            ).fetchone()
        if row is None:
            raise PreinvestmentStoreError("Stage 2 review not found")
        return self.get_dossier(row["dossier_id"])

    def get_review(self, review_id: str) -> PreinvestmentReview:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT content_json,dossier_id FROM route_a_stage2_reviews WHERE review_id=?",
                (review_id,),
            ).fetchone()
        if row is None:
            raise PreinvestmentStoreError("Stage 2 review not found")
        try:
            review = PreinvestmentReview(**json.loads(row["content_json"]))
        except (TypeError, ValueError, json.JSONDecodeError):
            raise PreinvestmentStoreError("persisted Stage 2 review is malformed") from None
        dossier = self.get_dossier(row["dossier_id"])
        if not verify_preinvestment_review(review, dossier):
            raise PreinvestmentStoreError("persisted Stage 2 review integrity verification failed")
        return review

    def get_dossier_by_scope(
        self, *, project_id: str, request_id: str, digest_sha256: str | None = None,
    ) -> PreinvestmentDossier:
        query = """SELECT dossier_id FROM route_a_stage2_dossiers
                   WHERE project_id=? AND request_id=? AND stage=2"""
        params: list[str] = [project_id, request_id]
        if digest_sha256 is not None:
            query += " AND digest_sha256=?"
            params.append(digest_sha256)
        query += " ORDER BY created_at DESC,dossier_id DESC LIMIT 2"
        with closing(self._connect()) as db:
            rows = db.execute(query, params).fetchall()
        if not rows:
            raise PreinvestmentStoreError("Stage 2 dossier not found for requested scope")
        if len(rows) > 1:
            raise PreinvestmentStoreError("Stage 2 dossier scope is ambiguous; exact digest or dossier_id is required")
        return self.get_dossier(rows[0]["dossier_id"])

    def bind_review_decision(
        self, *, review_id: str, decision_id: str,
        decision_record_digest_sha256: str, created_at: str,
    ) -> None:
        for value, field in (
            (review_id, "review_id"), (decision_id, "decision_id"), (created_at, "created_at"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise PreinvestmentStoreError(f"{field} is required")
        digest = decision_record_digest_sha256
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise PreinvestmentStoreError("decision record digest must be lowercase SHA-256")
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute(
                "SELECT 1 FROM route_a_stage2_reviews WHERE review_id=?", (review_id,)
            ).fetchone() is None:
                raise PreinvestmentStoreError("review must be persisted before decision binding")
            existing = db.execute(
                """SELECT * FROM route_a_stage2_review_decision_bindings
                   WHERE review_id=? OR decision_id=?""",
                (review_id, decision_id),
            ).fetchone()
            if existing is not None:
                same = (
                    existing["review_id"] == review_id
                    and existing["decision_id"] == decision_id
                    and existing["decision_record_digest_sha256"] == digest
                )
                if not same:
                    raise PreinvestmentStoreError("review or decision is already bound to different evidence")
                db.execute("COMMIT")
                return
            db.execute(
                """INSERT INTO route_a_stage2_review_decision_bindings
                   (review_id,decision_id,decision_record_digest_sha256,created_at)
                   VALUES(?,?,?,?)""",
                (review_id, decision_id, digest, created_at),
            )
            db.execute("COMMIT")

    def get_review_decision_binding(self, review_id: str) -> dict[str, str]:
        with closing(self._connect()) as db:
            row = db.execute(
                """SELECT review_id,decision_id,decision_record_digest_sha256,created_at
                   FROM route_a_stage2_review_decision_bindings WHERE review_id=?""",
                (review_id,),
            ).fetchone()
        if row is None:
            raise PreinvestmentStoreError("Stage 2 review has no persisted governance decision binding")
        return dict(row)
