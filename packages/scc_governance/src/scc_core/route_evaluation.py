"""Route evaluation tables for SCC (Sub-fase 2).

Tables:
  - route_decisions: A/B/C classification with justification
  - discovery_reports: problem, users, market, sources, alternatives
  - prefactibility_reports: commercial, technical, financial, legal, operational filters
  - feasibility_reports: scenarios, costs, resources, risks, sensitivity
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import ConflictError, NotFoundError, ValidationError
from .models import new_id, utc_now


@dataclass(frozen=True, slots=True)
class RouteDecision:
    decision_id: str
    project_id: str
    route: str
    justification: str
    evidence_ref: str | None
    created_at: str


@dataclass(frozen=True, slots=True)
class DiscoveryReport:
    report_id: str
    project_id: str
    problem: str
    users: str
    market: str
    sources: str
    alternatives: str
    created_at: str


@dataclass(frozen=True, slots=True)
class PrefactibilityReport:
    report_id: str
    project_id: str
    commercial: str
    technical: str
    financial: str
    legal: str
    operational: str
    verdict: str
    created_at: str


@dataclass(frozen=True, slots=True)
class FeasibilityReport:
    report_id: str
    project_id: str
    scenarios: str
    costs: str
    resources: str
    risks: str
    sensitivity: str
    verdict: str
    created_at: str


class RouteEvaluationStore:
    """SQLite persistence for Route A/B/C evaluation reports."""

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database == ":memory:":
            raise ValidationError("RouteEvaluationStore requires file-backed SCC database")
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
                CREATE TABLE IF NOT EXISTS route_decisions (
                    decision_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    route TEXT NOT NULL CHECK(route IN ('A','B','C')),
                    justification TEXT NOT NULL,
                    evidence_ref TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_route_decisions_project
                    ON route_decisions(project_id, created_at);
                CREATE TABLE IF NOT EXISTS discovery_reports (
                    report_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    problem TEXT NOT NULL,
                    users TEXT NOT NULL,
                    market TEXT NOT NULL,
                    sources TEXT NOT NULL,
                    alternatives TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_discovery_reports_project
                    ON discovery_reports(project_id, created_at);
                CREATE TABLE IF NOT EXISTS prefactibility_reports (
                    report_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    commercial TEXT NOT NULL,
                    technical TEXT NOT NULL,
                    financial TEXT NOT NULL,
                    legal TEXT NOT NULL,
                    operational TEXT NOT NULL,
                    verdict TEXT NOT NULL CHECK(verdict IN ('VIABLE','NOT_VIABLE','CONDITIONAL')),
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_prefactibility_reports_project
                    ON prefactibility_reports(project_id, created_at);
                CREATE TABLE IF NOT EXISTS feasibility_reports (
                    report_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    scenarios TEXT NOT NULL,
                    costs TEXT NOT NULL,
                    resources TEXT NOT NULL,
                    risks TEXT NOT NULL,
                    sensitivity TEXT NOT NULL,
                    verdict TEXT NOT NULL CHECK(verdict IN ('VIABLE','NOT_VIABLE','CONDITIONAL')),
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_feasibility_reports_project
                    ON feasibility_reports(project_id, created_at);
            """)

    @staticmethod
    def _require_text(value: Any, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"{field} must be a non-empty string")
        return value.strip()

    def record_route_decision(self, *, project_id: str, route: str,
                              justification: str, evidence_ref: str | None = None) -> RouteDecision:
        project_id = self._require_text(project_id, "project_id")
        route = self._require_text(route, "route")
        if route not in {"A", "B", "C"}:
            raise ValidationError("route must be A, B, or C")
        justification = self._require_text(justification, "justification")
        decision = RouteDecision(new_id("rdec"), project_id, route, justification,
                                 evidence_ref, utc_now())
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "INSERT INTO route_decisions VALUES(?,?,?,?,?,?)",
                (decision.decision_id, decision.project_id, decision.route,
                 decision.justification, decision.evidence_ref, decision.created_at),
            )
            conn.commit()
        return decision

    def record_discovery(self, *, project_id: str, problem: str, users: str,
                         market: str, sources: str, alternatives: str) -> DiscoveryReport:
        report = DiscoveryReport(
            new_id("disc"), self._require_text(project_id, "project_id"),
            self._require_text(problem, "problem"), self._require_text(users, "users"),
            self._require_text(market, "market"), self._require_text(sources, "sources"),
            self._require_text(alternatives, "alternatives"), utc_now(),
        )
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "INSERT INTO discovery_reports VALUES(?,?,?,?,?,?,?,?)",
                (report.report_id, report.project_id, report.problem, report.users,
                 report.market, report.sources, report.alternatives, report.created_at),
            )
            conn.commit()
        return report

    def record_prefactibility(self, *, project_id: str, commercial: str, technical: str,
                              financial: str, legal: str, operational: str,
                              verdict: str) -> PrefactibilityReport:
        if verdict not in {"VIABLE", "NOT_VIABLE", "CONDITIONAL"}:
            raise ValidationError("verdict must be VIABLE, NOT_VIABLE, or CONDITIONAL")
        report = PrefactibilityReport(
            new_id("pref"), self._require_text(project_id, "project_id"),
            self._require_text(commercial, "commercial"),
            self._require_text(technical, "technical"),
            self._require_text(financial, "financial"),
            self._require_text(legal, "legal"),
            self._require_text(operational, "operational"),
            verdict, utc_now(),
        )
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "INSERT INTO prefactibility_reports VALUES(?,?,?,?,?,?,?,?,?)",
                (report.report_id, report.project_id, report.commercial, report.technical,
                 report.financial, report.legal, report.operational, report.verdict,
                 report.created_at),
            )
            conn.commit()
        return report

    def record_feasibility(self, *, project_id: str, scenarios: str, costs: str,
                           resources: str, risks: str, sensitivity: str,
                           verdict: str) -> FeasibilityReport:
        if verdict not in {"VIABLE", "NOT_VIABLE", "CONDITIONAL"}:
            raise ValidationError("verdict must be VIABLE, NOT_VIABLE, or CONDITIONAL")
        report = FeasibilityReport(
            new_id("feas"), self._require_text(project_id, "project_id"),
            self._require_text(scenarios, "scenarios"),
            self._require_text(costs, "costs"),
            self._require_text(resources, "resources"),
            self._require_text(risks, "risks"),
            self._require_text(sensitivity, "sensitivity"),
            verdict, utc_now(),
        )
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "INSERT INTO feasibility_reports VALUES(?,?,?,?,?,?,?,?,?)",
                (report.report_id, report.project_id, report.scenarios, report.costs,
                 report.resources, report.risks, report.sensitivity, report.verdict,
                 report.created_at),
            )
            conn.commit()
        return report

    def latest_route_decision(self, project_id: str) -> RouteDecision | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM route_decisions WHERE project_id=? ORDER BY created_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
        if row is None:
            return None
        return RouteDecision(row["decision_id"], row["project_id"], row["route"],
                             row["justification"], row["evidence_ref"], row["created_at"])

    def latest_discovery(self, project_id: str) -> DiscoveryReport | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM discovery_reports WHERE project_id=? ORDER BY created_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
        if row is None:
            return None
        return DiscoveryReport(row["report_id"], row["project_id"], row["problem"],
                               row["users"], row["market"], row["sources"],
                               row["alternatives"], row["created_at"])

    def latest_prefactibility(self, project_id: str) -> PrefactibilityReport | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM prefactibility_reports WHERE project_id=? ORDER BY created_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
        if row is None:
            return None
        return PrefactibilityReport(row["report_id"], row["project_id"], row["commercial"],
                                    row["technical"], row["financial"], row["legal"],
                                    row["operational"], row["verdict"], row["created_at"])

    def latest_feasibility(self, project_id: str) -> FeasibilityReport | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM feasibility_reports WHERE project_id=? ORDER BY created_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
        if row is None:
            return None
        return FeasibilityReport(row["report_id"], row["project_id"], row["scenarios"],
                                 row["costs"], row["resources"], row["risks"],
                                 row["sensitivity"], row["verdict"], row["created_at"])
