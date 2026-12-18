"""Evidence-backed competence test execution through an injected evaluator.

The runner does not call a model provider itself. A CAYU/runtime adapter must implement
CompetenceEvaluator and return verifiable evidence references for each executed case.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from typing import Protocol

from .agent_specification import AgentTechnicalSpecification, AgentTestCase


class CompetenceEvaluationError(ValueError):
    pass


def _required(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CompetenceEvaluationError(f"{field} must be non-empty")
    return value.strip()


def _digest(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CompetenceExecutionProfile:
    run_id: str
    model_id: str
    model_version: str
    runtime_name: str
    runtime_version: str
    runtime_config_digest: str
    project_id: str

    def __post_init__(self):
        for field in ("run_id", "model_id", "model_version", "runtime_name",
                      "runtime_version", "runtime_config_digest", "project_id"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        if not re.fullmatch(r"[0-9a-f]{64}", self.runtime_config_digest):
            raise CompetenceEvaluationError("runtime_config_digest must be lowercase SHA-256")


@dataclass(frozen=True)
class CompetenceObservation:
    passed: bool
    rationale: str
    output_ref: str
    evidence_ref: str
    measured_metrics: tuple[tuple[str, str], ...] = ()

    def __post_init__(self):
        if type(self.passed) is not bool:
            raise CompetenceEvaluationError("passed must be a boolean")
        for field in ("rationale", "output_ref", "evidence_ref"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        metrics = tuple(( _required(k, "metric name"), _required(v, "metric value"))
                        for k, v in self.measured_metrics)
        if len({key for key, _ in metrics}) != len(metrics):
            raise CompetenceEvaluationError("measured metric names must be unique")
        object.__setattr__(self, "measured_metrics", metrics)


class CompetenceEvaluator(Protocol):
    def evaluate(self, *, specification: AgentTechnicalSpecification,
                 test_case: AgentTestCase,
                 profile: CompetenceExecutionProfile) -> CompetenceObservation: ...


@dataclass(frozen=True)
class CompetenceTestResult:
    test_id: str
    passed: bool
    rationale: str
    output_ref: str
    evidence_ref: str
    measured_metrics: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class CompetenceEvaluationReport:
    run_id: str
    agent_id: str
    agent_version: str
    specification_version: str
    specification_digest: str
    project_id: str
    model_id: str
    model_version: str
    runtime_name: str
    runtime_version: str
    runtime_config_digest: str
    results: tuple[CompetenceTestResult, ...]
    aggregate_metrics: tuple[tuple[str, str], ...]
    status: str
    executed_at: str
    digest: str

    def canonical_payload(self) -> dict:
        payload = asdict(self)
        payload.pop("digest", None)
        return payload


class SQLiteCompetenceReportStore:
    """Append-only reports; a run ID cannot be reused for different evidence."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS competence_reports (
                    run_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    digest TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS competence_reports_no_update
                BEFORE UPDATE ON competence_reports BEGIN
                    SELECT RAISE(ABORT,'competence reports are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS competence_reports_no_delete
                BEFORE DELETE ON competence_reports BEGIN
                    SELECT RAISE(ABORT,'competence reports are append-only');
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

    def save(self, report: CompetenceEvaluationReport) -> CompetenceEvaluationReport:
        payload = report.canonical_payload()
        calculated = _digest(payload)
        if calculated != report.digest:
            raise CompetenceEvaluationError("report digest mismatch")
        encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        with self._connect() as db:
            row = db.execute("SELECT digest FROM competence_reports WHERE run_id=?",
                             (report.run_id,)).fetchone()
            if row:
                if row["digest"] == report.digest:
                    return self.get(report.run_id)
                raise CompetenceEvaluationError("run_id already exists with different report")
            db.execute("INSERT INTO competence_reports VALUES (?,?,?,?)",
                       (report.run_id, encoded, report.digest, report.executed_at))
        return report

    def get(self, run_id: str) -> CompetenceEvaluationReport:
        with self._connect() as db:
            row = db.execute("SELECT * FROM competence_reports WHERE run_id=?",
                             (run_id,)).fetchone()
        if row is None:
            raise CompetenceEvaluationError("competence report not found")
        payload = json.loads(row["payload_json"])
        results = tuple(CompetenceTestResult(
            item["test_id"], item["passed"], item["rationale"], item["output_ref"],
            item["evidence_ref"], tuple(tuple(pair) for pair in item["measured_metrics"])
        ) for item in payload.pop("results"))
        aggregate_metrics = tuple(tuple(pair) for pair in payload.pop("aggregate_metrics"))
        report = CompetenceEvaluationReport(
            **payload, results=results, aggregate_metrics=aggregate_metrics, digest=row["digest"]
        )
        if _digest(report.canonical_payload()) != row["digest"]:
            raise CompetenceEvaluationError("stored competence report digest mismatch")
        return report


class CompetenceEvaluationRunner:
    """Executes declared cases via an injected, auditable runtime evaluator."""

    def __init__(self, evaluator: CompetenceEvaluator, store: SQLiteCompetenceReportStore):
        self.evaluator = evaluator
        self.store = store

    def run(self, specification: AgentTechnicalSpecification,
            profile: CompetenceExecutionProfile) -> CompetenceEvaluationReport:
        if specification.project_id != profile.project_id:
            raise CompetenceEvaluationError("execution profile project scope mismatch")
        results = []
        for case in specification.competence_tests:
            observation = self.evaluator.evaluate(
                specification=specification, test_case=case, profile=profile
            )
            if not isinstance(observation, CompetenceObservation):
                raise CompetenceEvaluationError("evaluator must return CompetenceObservation")
            results.append(CompetenceTestResult(
                case.test_id, observation.passed, observation.rationale,
                observation.output_ref, observation.evidence_ref,
                observation.measured_metrics,
            ))
        if len(results) != len(specification.competence_tests):
            raise CompetenceEvaluationError("not every declared competence test produced a result")
        status = "PASS" if all(item.passed for item in results) else "FAIL"
        total = len(results)
        latencies = [
            float(dict(item.measured_metrics)["latency_ms"])
            for item in results if "latency_ms" in dict(item.measured_metrics)
        ]
        prompt_tokens = sum(
            int(dict(item.measured_metrics)["prompt_tokens"])
            for item in results if dict(item.measured_metrics).get("prompt_tokens", "").isdigit()
        )
        completion_tokens = sum(
            int(dict(item.measured_metrics)["completion_tokens"])
            for item in results if dict(item.measured_metrics).get("completion_tokens", "").isdigit()
        )
        aggregate_metrics = (
            ("tests_total", str(total)),
            ("tests_passed", str(sum(item.passed for item in results))),
            ("tests_failed", str(sum(not item.passed for item in results))),
            ("pass_rate_percent", f"{(sum(item.passed for item in results) / total * 100):.2f}"),
            ("latency_total_ms", f"{sum(latencies):.3f}"),
            ("latency_average_ms", f"{(sum(latencies) / len(latencies)):.3f}" if latencies else "unavailable"),
            ("prompt_tokens_total", str(prompt_tokens)),
            ("completion_tokens_total", str(completion_tokens)),
            ("tokens_total", str(prompt_tokens + completion_tokens)),
        )
        executed_at = datetime.now(timezone.utc).isoformat()
        payload = {
            "run_id": profile.run_id, "agent_id": specification.agent_id,
            "agent_version": specification.agent_version,
            "specification_version": specification.version,
            "specification_digest": _digest(specification.canonical_payload()),
            "project_id": specification.project_id, "model_id": profile.model_id,
            "model_version": profile.model_version, "runtime_name": profile.runtime_name,
            "runtime_version": profile.runtime_version,
            "runtime_config_digest": profile.runtime_config_digest,
            "results": [asdict(item) for item in results],
            "aggregate_metrics": aggregate_metrics, "status": status,
            "executed_at": executed_at,
        }
        report = CompetenceEvaluationReport(
            profile.run_id, specification.agent_id, specification.agent_version,
            specification.version, payload["specification_digest"], specification.project_id,
            profile.model_id, profile.model_version, profile.runtime_name, profile.runtime_version,
            profile.runtime_config_digest, tuple(results), aggregate_metrics, status,
            executed_at, _digest(payload),
        )
        return self.store.save(report)
