"""Governance decisions tables for SCC (Sub-fase 3).

Tables:
  - qcid_verdicts: independent quality verification
  - human_decisions: persistent human decision with signature
  - replanifications: new revision linked to history without overwriting
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import ValidationError
from .models import new_id, utc_now


@dataclass(frozen=True, slots=True)
class QCIDVerdict:
    verdict_id: str
    project_id: str
    quality_score: float
    compliance_score: float
    evidence_score: float
    verdict: str
    issues: str
    created_at: str


@dataclass(frozen=True, slots=True)
class HumanDecision:
    decision_id: str
    project_id: str
    decision: str
    rationale: str
    signed_by: str
    signed_at: str
    created_at: str


@dataclass(frozen=True, slots=True)
class Replanification:
    replanification_id: str
    project_id: str
    previous_decision_id: str | None
    reason: str
    new_route: str
    created_at: str


class GovernanceDecisionsStore:
    """SQLite persistence for QCID verdicts, human decisions, and replanifications."""

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database == ":memory:":
            raise ValidationError("GovernanceDecisionsStore requires file-backed SCC database")
        Path(self.database).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database, timeout=10.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=10000")
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=FULL")
        return conn

    def _initialize(self) -> None:
        with closing(self._connect()) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS qcid_verdicts (
                    verdict_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    quality_score REAL NOT NULL CHECK(quality_score >= 0 AND quality_score <= 100),
                    compliance_score REAL NOT NULL CHECK(compliance_score >= 0 AND compliance_score <= 100),
                    evidence_score REAL NOT NULL CHECK(evidence_score >= 0 AND evidence_score <= 100),
                    verdict TEXT NOT NULL CHECK(verdict IN ('APPROVED','REJECTED','CONDITIONAL')),
                    issues TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_qcid_verdicts_project
                    ON qcid_verdicts(project_id, created_at);
                CREATE TABLE IF NOT EXISTS human_decisions (
                    decision_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    decision TEXT NOT NULL CHECK(decision IN ('APPROVE','REJECT','CONDITIONAL')),
                    rationale TEXT NOT NULL,
                    signed_by TEXT NOT NULL,
                    signed_at TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_human_decisions_project
                    ON human_decisions(project_id, created_at);
                CREATE TABLE IF NOT EXISTS replanifications (
                    replanification_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    previous_decision_id TEXT,
                    reason TEXT NOT NULL,
                    new_route TEXT NOT NULL CHECK(new_route IN ('A','B','C')),
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_replanifications_project
                    ON replanifications(project_id, created_at);
            """)

    @staticmethod
    def _require_text(value: Any, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"{field} must be a non-empty string")
        return value.strip()

    def record_qcid_verdict(self, *, project_id: str, quality_score: float,
                            compliance_score: float, evidence_score: float,
                            verdict: str, issues: str) -> QCIDVerdict:
        if verdict not in {"APPROVED", "REJECTED", "CONDITIONAL"}:
            raise ValidationError("verdict must be APPROVED, REJECTED, or CONDITIONAL")
        for name, score in (("quality_score", quality_score),
                            ("compliance_score", compliance_score),
                            ("evidence_score", evidence_score)):
            if not isinstance(score, (int, float)) or isinstance(score, bool) or not 0 <= score <= 100:
                raise ValidationError(f"{name} must be a number between 0 and 100")
        qcid = QCIDVerdict(
            new_id("qcid"), self._require_text(project_id, "project_id"),
            float(quality_score), float(compliance_score), float(evidence_score),
            verdict, self._require_text(issues, "issues"), utc_now(),
        )
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "INSERT INTO qcid_verdicts VALUES(?,?,?,?,?,?,?,?)",
                (qcid.verdict_id, qcid.project_id, qcid.quality_score,
                 qcid.compliance_score, qcid.evidence_score, qcid.verdict,
                 qcid.issues, qcid.created_at),
            )
            conn.commit()
        return qcid

    def record_human_decision(self, *, project_id: str, decision: str,
                              rationale: str, signed_by: str) -> HumanDecision:
        if decision not in {"APPROVE", "REJECT", "CONDITIONAL"}:
            raise ValidationError("decision must be APPROVE, REJECT, or CONDITIONAL")
        hdec = HumanDecision(
            new_id("hdec"), self._require_text(project_id, "project_id"),
            decision, self._require_text(rationale, "rationale"),
            self._require_text(signed_by, "signed_by"), utc_now(), utc_now(),
        )
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "INSERT INTO human_decisions VALUES(?,?,?,?,?,?,?)",
                (hdec.decision_id, hdec.project_id, hdec.decision, hdec.rationale,
                 hdec.signed_by, hdec.signed_at, hdec.created_at),
            )
            conn.commit()
        return hdec

    def record_replanification(self, *, project_id: str,
                               previous_decision_id: str | None,
                               reason: str, new_route: str) -> Replanification:
        if new_route not in {"A", "B", "C"}:
            raise ValidationError("new_route must be A, B, or C")
        replan = Replanification(
            new_id("repl"), self._require_text(project_id, "project_id"),
            previous_decision_id, self._require_text(reason, "reason"),
            new_route, utc_now(),
        )
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "INSERT INTO replanifications VALUES(?,?,?,?,?,?)",
                (replan.replanification_id, replan.project_id,
                 replan.previous_decision_id, replan.reason, replan.new_route,
                 replan.created_at),
            )
            conn.commit()
        return replan

    def latest_qcid_verdict(self, project_id: str) -> QCIDVerdict | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM qcid_verdicts WHERE project_id=? ORDER BY created_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
        if row is None:
            return None
        return QCIDVerdict(row["verdict_id"], row["project_id"], row["quality_score"],
                           row["compliance_score"], row["evidence_score"],
                           row["verdict"], row["issues"], row["created_at"])

    def latest_human_decision(self, project_id: str) -> HumanDecision | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM human_decisions WHERE project_id=? ORDER BY created_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
        if row is None:
            return None
        return HumanDecision(row["decision_id"], row["project_id"], row["decision"],
                             row["rationale"], row["signed_by"], row["signed_at"],
                             row["created_at"])

    def latest_replanification(self, project_id: str) -> Replanification | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM replanifications WHERE project_id=? ORDER BY created_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
        if row is None:
            return None
        return Replanification(row["replanification_id"], row["project_id"],
                               row["previous_decision_id"], row["reason"],
                               row["new_route"], row["created_at"])
