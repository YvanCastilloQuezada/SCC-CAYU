"""Durable immutable Route A Stage 3 blueprint/review registry in SCC SQLite."""
from __future__ import annotations

from contextlib import closing
from dataclasses import asdict
import json
from pathlib import Path
import sqlite3

from .product_blueprint import (
    BlueprintReview, ProductBlueprint, verify_blueprint_review,
    verify_product_blueprint,
)


class BlueprintStoreError(ValueError):
    """Raised when a Stage 3 blueprint or review is invalid or conflicts."""


class SQLiteBlueprintStore:
    """Persist exact Stage 3 blueprints and reviews in the canonical SCC database."""

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database == ":memory:":
            raise ValueError("Stage 3 persistence requires the canonical file-backed SCC database")
        Path(self.database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS route_a_stage3_blueprints (
                    blueprint_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    stage INTEGER NOT NULL CHECK(stage=3),
                    digest_sha256 TEXT NOT NULL CHECK(length(digest_sha256)=64),
                    content_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(project_id, request_id, stage, digest_sha256)
                );
                CREATE TABLE IF NOT EXISTS route_a_stage3_reviews (
                    review_id TEXT PRIMARY KEY,
                    blueprint_id TEXT NOT NULL REFERENCES route_a_stage3_blueprints(blueprint_id),
                    project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    blueprint_digest_sha256 TEXT NOT NULL CHECK(length(blueprint_digest_sha256)=64),
                    review_digest_sha256 TEXT NOT NULL CHECK(length(review_digest_sha256)=64),
                    content_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS route_a_stage3_review_decision_bindings (
                    review_id TEXT PRIMARY KEY REFERENCES route_a_stage3_reviews(review_id),
                    decision_id TEXT NOT NULL UNIQUE,
                    decision_record_digest_sha256 TEXT NOT NULL
                        CHECK(length(decision_record_digest_sha256)=64),
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_route_a_stage3_blueprint_scope
                    ON route_a_stage3_blueprints(project_id, request_id, stage);
                CREATE INDEX IF NOT EXISTS idx_route_a_stage3_review_blueprint
                    ON route_a_stage3_reviews(blueprint_id);
                CREATE TRIGGER IF NOT EXISTS route_a_stage3_blueprints_no_update
                    BEFORE UPDATE ON route_a_stage3_blueprints
                    BEGIN SELECT RAISE(ABORT, 'Stage 3 blueprint registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage3_blueprints_no_delete
                    BEFORE DELETE ON route_a_stage3_blueprints
                    BEGIN SELECT RAISE(ABORT, 'Stage 3 blueprint registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage3_reviews_no_update
                    BEFORE UPDATE ON route_a_stage3_reviews
                    BEGIN SELECT RAISE(ABORT, 'Stage 3 review registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage3_reviews_no_delete
                    BEFORE DELETE ON route_a_stage3_reviews
                    BEGIN SELECT RAISE(ABORT, 'Stage 3 review registry is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage3_bindings_no_update
                    BEFORE UPDATE ON route_a_stage3_review_decision_bindings
                    BEGIN SELECT RAISE(ABORT, 'Stage 3 decision bindings are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS route_a_stage3_bindings_no_delete
                    BEFORE DELETE ON route_a_stage3_review_decision_bindings
                    BEGIN SELECT RAISE(ABORT, 'Stage 3 decision bindings are append-only'); END;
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

    def put_blueprint(self, blueprint_id: str, blueprint: ProductBlueprint) -> str:
        if not isinstance(blueprint_id, str) or not blueprint_id.strip():
            raise BlueprintStoreError("blueprint_id is required")
        if not isinstance(blueprint, ProductBlueprint) or blueprint.stage != 3:
            raise BlueprintStoreError("a native Route A Stage 3 blueprint is required")
        if not verify_product_blueprint(blueprint):
            raise BlueprintStoreError("Stage 3 blueprint failed integrity verification")
        if blueprint.funding_authorized is not False:
            raise BlueprintStoreError("Stage 3 blueprint cannot authorize funding")
        encoded = self._encode(asdict(blueprint))
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                """SELECT * FROM route_a_stage3_blueprints
                   WHERE blueprint_id=? OR
                     (project_id=? AND request_id=? AND stage=3 AND digest_sha256=?)""",
                (blueprint_id.strip(), blueprint.project_id, blueprint.request_id,
                 blueprint.digest_sha256),
            ).fetchone()
            if existing is not None:
                if (existing["blueprint_id"] != blueprint_id.strip()
                        or existing["content_json"] != encoded):
                    raise BlueprintStoreError("blueprint identity or digest is already bound to different content")
                db.execute("COMMIT")
                return blueprint_id.strip()
            db.execute(
                """INSERT INTO route_a_stage3_blueprints
                   (blueprint_id,project_id,request_id,stage,digest_sha256,content_json,created_at)
                   VALUES(?,?,?,?,?,?,?)""",
                (blueprint_id.strip(), blueprint.project_id, blueprint.request_id, 3,
                 blueprint.digest_sha256, encoded, blueprint.created_at),
            )
            db.execute("COMMIT")
        return blueprint_id.strip()

    def get_blueprint(self, blueprint_id: str) -> ProductBlueprint:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT content_json,digest_sha256 FROM route_a_stage3_blueprints WHERE blueprint_id=?",
                (blueprint_id,),
            ).fetchone()
        if row is None:
            raise BlueprintStoreError("Stage 3 blueprint not found")
        try:
            blueprint = ProductBlueprint(**json.loads(row["content_json"]))
        except (TypeError, ValueError, json.JSONDecodeError):
            raise BlueprintStoreError("persisted Stage 3 blueprint is malformed") from None
        if (blueprint.digest_sha256 != row["digest_sha256"]
                or not verify_product_blueprint(blueprint)):
            raise BlueprintStoreError("persisted Stage 3 blueprint digest is invalid")
        return blueprint

    def put_review(self, blueprint_id: str, review: BlueprintReview) -> str:
        blueprint = self.get_blueprint(blueprint_id)
        if not isinstance(review, BlueprintReview) or not verify_blueprint_review(review, blueprint):
            raise BlueprintStoreError("Stage 3 review does not match the persisted blueprint")
        encoded = self._encode(asdict(review))
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT content_json,blueprint_id FROM route_a_stage3_reviews WHERE review_id=?",
                (review.review_id,),
            ).fetchone()
            if existing is not None:
                if existing["content_json"] != encoded or existing["blueprint_id"] != blueprint_id:
                    raise BlueprintStoreError("review_id is already bound to different content")
                db.execute("COMMIT")
                return review.review_id
            db.execute(
                """INSERT INTO route_a_stage3_reviews
                   (review_id,blueprint_id,project_id,request_id,blueprint_digest_sha256,
                    review_digest_sha256,content_json,created_at)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (review.review_id, blueprint_id, review.project_id, review.request_id,
                 review.blueprint_digest_sha256, review.digest_sha256, encoded, review.reviewed_at),
            )
            db.execute("COMMIT")
        return review.review_id

    def get_blueprint_for_review(self, review_id: str) -> ProductBlueprint:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT blueprint_id FROM route_a_stage3_reviews WHERE review_id=?", (review_id,)
            ).fetchone()
        if row is None:
            raise BlueprintStoreError("Stage 3 review not found")
        return self.get_blueprint(row["blueprint_id"])

    def get_review(self, review_id: str) -> BlueprintReview:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT content_json,blueprint_id FROM route_a_stage3_reviews WHERE review_id=?",
                (review_id,),
            ).fetchone()
        if row is None:
            raise BlueprintStoreError("Stage 3 review not found")
        try:
            review = BlueprintReview(**json.loads(row["content_json"]))
        except (TypeError, ValueError, json.JSONDecodeError):
            raise BlueprintStoreError("persisted Stage 3 review is malformed") from None
        blueprint = self.get_blueprint(row["blueprint_id"])
        if not verify_blueprint_review(review, blueprint):
            raise BlueprintStoreError("persisted Stage 3 review integrity verification failed")
        return review

    def bind_review_decision(
        self, *, review_id: str, decision_id: str,
        decision_record_digest_sha256: str, created_at: str,
    ) -> None:
        for value, field in ((review_id, "review_id"), (decision_id, "decision_id"),
                             (created_at, "created_at")):
            if not isinstance(value, str) or not value.strip():
                raise BlueprintStoreError(f"{field} is required")
        digest = decision_record_digest_sha256
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise BlueprintStoreError("decision record digest must be lowercase SHA-256")
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute(
                "SELECT 1 FROM route_a_stage3_reviews WHERE review_id=?", (review_id,)
            ).fetchone() is None:
                raise BlueprintStoreError("review must be persisted before decision binding")
            existing = db.execute(
                """SELECT * FROM route_a_stage3_review_decision_bindings
                   WHERE review_id=? OR decision_id=?""", (review_id, decision_id)
            ).fetchone()
            if existing is not None:
                same = (existing["review_id"] == review_id
                        and existing["decision_id"] == decision_id
                        and existing["decision_record_digest_sha256"] == digest)
                if not same:
                    raise BlueprintStoreError("review or decision is already bound to different evidence")
                db.execute("COMMIT")
                return
            db.execute(
                """INSERT INTO route_a_stage3_review_decision_bindings
                   (review_id,decision_id,decision_record_digest_sha256,created_at)
                   VALUES(?,?,?,?)""",
                (review_id, decision_id, digest, created_at),
            )
            db.execute("COMMIT")

    def get_review_decision_binding(self, review_id: str) -> dict[str, str]:
        with closing(self._connect()) as db:
            row = db.execute(
                """SELECT review_id,decision_id,decision_record_digest_sha256,created_at
                   FROM route_a_stage3_review_decision_bindings WHERE review_id=?""",
                (review_id,),
            ).fetchone()
        if row is None:
            raise BlueprintStoreError("Stage 3 review has no persisted governance decision binding")
        return dict(row)
