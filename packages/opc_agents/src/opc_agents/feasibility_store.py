"""Durable immutable Route A Stage 4 feasibility dossier/review registry in SCC SQLite."""
from __future__ import annotations

from contextlib import closing
from dataclasses import asdict
import json
from pathlib import Path
import sqlite3

from .feasibility import (
    FeasibilityDossier, FeasibilityReview,
    verify_feasibility_dossier, verify_feasibility_review,
)


class FeasibilityStoreError(ValueError):
    """Raised when Stage 4 evidence is invalid, missing, or conflicts."""


class SQLiteFeasibilityStore:
    """Persist exact Stage 4 feasibility evidence in the canonical SCC database."""

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database == ":memory:":
            raise ValueError("Stage 4 persistence requires the canonical file-backed SCC database")
        Path(self.database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS route_a_stage4_dossiers (
                    dossier_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    stage INTEGER NOT NULL CHECK(stage=4),
                    digest_sha256 TEXT NOT NULL CHECK(length(digest_sha256)=64),
                    content_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(project_id, request_id, stage, digest_sha256)
                );
                CREATE TABLE IF NOT EXISTS route_a_stage4_reviews (
                    review_id TEXT PRIMARY KEY,
                    dossier_id TEXT NOT NULL REFERENCES route_a_stage4_dossiers(dossier_id),
                    project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    dossier_digest_sha256 TEXT NOT NULL CHECK(length(dossier_digest_sha256)=64),
                    review_digest_sha256 TEXT NOT NULL CHECK(length(review_digest_sha256)=64),
                    content_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS route_a_stage4_review_decision_bindings (
                    review_id TEXT PRIMARY KEY REFERENCES route_a_stage4_reviews(review_id),
                    decision_id TEXT NOT NULL UNIQUE,
                    decision_record_digest_sha256 TEXT NOT NULL
                        CHECK(length(decision_record_digest_sha256)=64),
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_route_a_stage4_dossier_scope
                    ON route_a_stage4_dossiers(project_id, request_id, stage);
                CREATE INDEX IF NOT EXISTS idx_route_a_stage4_review_dossier
                    ON route_a_stage4_reviews(dossier_id);
                CREATE TRIGGER IF NOT EXISTS route_a_stage4_dossiers_no_update
                    BEFORE UPDATE ON route_a_stage4_dossiers
                    BEGIN SELECT RAISE(ABORT, 'Stage 4 dossier registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage4_dossiers_no_delete
                    BEFORE DELETE ON route_a_stage4_dossiers
                    BEGIN SELECT RAISE(ABORT, 'Stage 4 dossier registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage4_reviews_no_update
                    BEFORE UPDATE ON route_a_stage4_reviews
                    BEGIN SELECT RAISE(ABORT, 'Stage 4 review registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage4_reviews_no_delete
                    BEFORE DELETE ON route_a_stage4_reviews
                    BEGIN SELECT RAISE(ABORT, 'Stage 4 review registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage4_bindings_no_update
                    BEFORE UPDATE ON route_a_stage4_review_decision_bindings
                    BEGIN SELECT RAISE(ABORT, 'Stage 4 decision bindings are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage4_bindings_no_delete
                    BEFORE DELETE ON route_a_stage4_review_decision_bindings
                    BEGIN SELECT RAISE(ABORT, 'Stage 4 decision bindings are append-only'); END;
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
    def _encode(value: object) -> str:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False)

    def put_dossier(self, dossier_id: str, dossier: FeasibilityDossier) -> str:
        if not isinstance(dossier_id, str) or not dossier_id.strip():
            raise FeasibilityStoreError("dossier_id is required")
        if not isinstance(dossier, FeasibilityDossier) or dossier.stage != 4:
            raise FeasibilityStoreError("a native Route A Stage 4 feasibility dossier is required")
        if not verify_feasibility_dossier(dossier):
            raise FeasibilityStoreError("Stage 4 dossier failed integrity verification")
        if dossier.funding_authorized is not False or dossier.human_decision_required is not True:
            raise FeasibilityStoreError("Stage 4 cannot authorize funding and requires human SCC decision")
        encoded = self._encode(asdict(dossier))
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                """SELECT * FROM route_a_stage4_dossiers
                   WHERE dossier_id=? OR
                     (project_id=? AND request_id=? AND stage=4 AND digest_sha256=?)""",
                (dossier_id.strip(), dossier.project_id, dossier.request_id, dossier.digest_sha256),
            ).fetchone()
            if existing is not None:
                if (existing["dossier_id"] != dossier_id.strip()
                        or existing["content_json"] != encoded):
                    raise FeasibilityStoreError("dossier identity or digest is already bound to different content")
                db.execute("COMMIT")
                return dossier_id.strip()
            db.execute(
                """INSERT INTO route_a_stage4_dossiers
                   (dossier_id,project_id,request_id,stage,digest_sha256,content_json,created_at)
                   VALUES(?,?,?,?,?,?,?)""",
                (dossier_id.strip(), dossier.project_id, dossier.request_id, 4,
                 dossier.digest_sha256, encoded, dossier.created_at),
            )
            db.execute("COMMIT")
        return dossier_id.strip()

    def get_dossier(self, dossier_id: str) -> FeasibilityDossier:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT content_json,digest_sha256 FROM route_a_stage4_dossiers WHERE dossier_id=?",
                (dossier_id,),
            ).fetchone()
        if row is None:
            raise FeasibilityStoreError("Stage 4 dossier not found")
        try:
            dossier = FeasibilityDossier(**json.loads(row["content_json"]))
        except (TypeError, ValueError, json.JSONDecodeError):
            raise FeasibilityStoreError("persisted Stage 4 dossier is malformed") from None
        if dossier.digest_sha256 != row["digest_sha256"] or not verify_feasibility_dossier(dossier):
            raise FeasibilityStoreError("persisted Stage 4 dossier digest is invalid")
        if dossier.funding_authorized is not False or dossier.human_decision_required is not True:
            raise FeasibilityStoreError("persisted Stage 4 authority flags are invalid")
        return dossier

    def put_review(self, dossier_id: str, review: FeasibilityReview) -> str:
        dossier = self.get_dossier(dossier_id)
        if not isinstance(review, FeasibilityReview) or not verify_feasibility_review(review, dossier):
            raise FeasibilityStoreError("Stage 4 review does not match the persisted dossier")
        encoded = self._encode(asdict(review))
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT content_json,dossier_id FROM route_a_stage4_reviews WHERE review_id=?",
                (review.review_id,),
            ).fetchone()
            if existing is not None:
                if existing["content_json"] != encoded or existing["dossier_id"] != dossier_id:
                    raise FeasibilityStoreError("review_id is already bound to different content")
                db.execute("COMMIT")
                return review.review_id
            db.execute(
                """INSERT INTO route_a_stage4_reviews
                   (review_id,dossier_id,project_id,request_id,dossier_digest_sha256,
                    review_digest_sha256,content_json,created_at)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (review.review_id, dossier_id, review.project_id, review.request_id,
                 review.feasibility_digest_sha256, review.digest_sha256, encoded, review.reviewed_at),
            )
            db.execute("COMMIT")
        return review.review_id

    def get_dossier_for_review(self, review_id: str) -> FeasibilityDossier:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT dossier_id FROM route_a_stage4_reviews WHERE review_id=?", (review_id,)
            ).fetchone()
        if row is None:
            raise FeasibilityStoreError("Stage 4 review not found")
        return self.get_dossier(row["dossier_id"])

    def get_review(self, review_id: str) -> FeasibilityReview:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT content_json,dossier_id FROM route_a_stage4_reviews WHERE review_id=?",
                (review_id,),
            ).fetchone()
        if row is None:
            raise FeasibilityStoreError("Stage 4 review not found")
        try:
            review = FeasibilityReview(**json.loads(row["content_json"]))
        except (TypeError, ValueError, json.JSONDecodeError):
            raise FeasibilityStoreError("persisted Stage 4 review is malformed") from None
        dossier = self.get_dossier(row["dossier_id"])
        if not verify_feasibility_review(review, dossier):
            raise FeasibilityStoreError("persisted Stage 4 review integrity verification failed")
        return review

    def bind_review_decision(
        self, *, review_id: str, decision_id: str,
        decision_record_digest_sha256: str, created_at: str,
    ) -> None:
        for value, field in ((review_id, "review_id"), (decision_id, "decision_id"),
                             (created_at, "created_at")):
            if not isinstance(value, str) or not value.strip():
                raise FeasibilityStoreError(f"{field} is required")
        digest = decision_record_digest_sha256
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise FeasibilityStoreError("decision record digest must be lowercase SHA-256")
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute(
                "SELECT 1 FROM route_a_stage4_reviews WHERE review_id=?", (review_id,)
            ).fetchone() is None:
                raise FeasibilityStoreError("review must be persisted before decision binding")
            existing = db.execute(
                """SELECT * FROM route_a_stage4_review_decision_bindings
                   WHERE review_id=? OR decision_id=?""", (review_id, decision_id)
            ).fetchone()
            if existing is not None:
                same = (existing["review_id"] == review_id
                        and existing["decision_id"] == decision_id
                        and existing["decision_record_digest_sha256"] == digest)
                if not same:
                    raise FeasibilityStoreError("review or decision is already bound to different evidence")
                db.execute("COMMIT")
                return
            db.execute(
                """INSERT INTO route_a_stage4_review_decision_bindings
                   (review_id,decision_id,decision_record_digest_sha256,created_at)
                   VALUES(?,?,?,?)""",
                (review_id, decision_id, digest, created_at),
            )
            db.execute("COMMIT")

    def get_review_decision_binding(self, review_id: str) -> dict[str, str]:
        with closing(self._connect()) as db:
            row = db.execute(
                """SELECT review_id,decision_id,decision_record_digest_sha256,created_at
                   FROM route_a_stage4_review_decision_bindings WHERE review_id=?""",
                (review_id,),
            ).fetchone()
        if row is None:
            raise FeasibilityStoreError("Stage 4 review has no persisted governance decision binding")
        return dict(row)
