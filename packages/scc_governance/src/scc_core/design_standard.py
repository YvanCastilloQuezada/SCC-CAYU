"""Executable SCC design-standard enforcement.

This module adds design governance to SCC's existing SQLite database. It is not
an execution engine: CAYU 0.28.0 remains the only task/worker runtime.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import ConflictError, NotFoundError, ValidationError
from .models import new_id, utc_now

DESIGN_PHASES = (
    "INTAKE", "DISCOVERY", "PREFEASIBILITY", "FEASIBILITY",
    "INVESTMENT_DECISION", "PRODUCT_DEFINITION", "UX_UI_ARCHITECTURE",
    "SECURITY_INTEGRATION_TESTS", "FORMAL_DESIGN_REVIEW",
    "TECHNICAL_SPECIFICATION_BASELINE", "SCC_AUTHORIZATION_CAYU_EXECUTION",
    "VERIFICATION_ACCEPTANCE_OPERATION",
)
DESIGN_ARTIFACTS = (
    "PRODUCT_BRIEF", "REQUIREMENTS_SPECIFICATION", "UX_UI_DESIGN",
    "ARCHITECTURE_DESIGN", "ADR_REGISTER", "THREAT_MODEL",
    "INTEGRATION_CONTRACTS", "TEST_STRATEGY", "OPERATIONAL_DESIGN",
    "DESIGN_REVIEW_RECORD", "IMPLEMENTATION_BASELINE",
)
CRITICAL_CONTROLS = (
    "PRODUCT_DISCOVERY_UX", "MEASURABLE_NFR", "ADR",
    "THREAT_MODEL", "INTEGRATION_CONTRACTS", "TEST_STRATEGY",
    "OPERABILITY_BY_DESIGN", "FORMAL_APPROVAL", "END_TO_END_TRACEABILITY",
)
ROUTES = {"A", "B", "C", "Q"}
ROUTE_PHASES = {route: DESIGN_PHASES for route in ROUTES}
PHASE_REQUIRED_FIELDS = {
    0: {"mandate", "sponsor", "problem_statement", "evidence_refs"},
    1: {"research_findings", "user_segments", "alternatives", "research_sources",
        "sample_size", "confidence", "limitations", "evidence_refs"},
    2: {"options", "constraints", "preliminary_cost", "preliminary_risk",
        "cost_range", "benefit_hypothesis", "option_comparison", "evidence_refs"},
    3: {"technical_assessment", "economic_assessment", "schedule", "risk_assessment",
        "total_cost_of_ownership", "dependencies", "sensitivity_analysis", "delivery_capacity", "evidence_refs"},
    4: {"decision_ref", "decision", "rationale", "decision_criteria",
        "rejected_options", "conditions", "decision_owner", "evidence_refs"},
    5: {"requirements", "scope", "success_metrics", "out_of_scope",
        "acceptance_criteria", "prioritization", "traceability", "evidence_refs"},
    6: {"ux", "ui", "architecture", "adr_refs", "accessibility",
        "usability_validation", "architecture_quality_attributes", "design_system_refs", "evidence_refs"},
    7: {"threat_model", "integration_contracts", "test_strategy",
        "data_classification", "security_controls", "privacy_assessment",
        "failure_modes", "observability", "evidence_refs"},
    8: {"review_id", "evidence_refs"},
    9: {"technical_specification", "implementation_plan", "baseline_acceptance_criteria",
        "release_strategy", "rollback_strategy", "resource_baseline", "change_control", "evidence_refs"},
}
ROUTE_INTAKE_FIELDS = {"A": "new_product_case", "B": "existing_product_assessment", "C": "hybrid_workstreams", "Q": "quality_signal"}
PHASE_ENUMS = {
    (4, "decision"): {"GO", "NO_GO", "CONDITIONAL_GO", "DEFER"},
}
PHASE_LIST_FIELDS = {
    "user_segments", "alternatives", "research_sources", "options", "constraints", "evidence_refs",
    "dependencies", "decision_criteria", "rejected_options", "conditions",
    "requirements", "success_metrics", "out_of_scope", "acceptance_criteria",
    "prioritization", "traceability", "adr_refs", "design_system_refs",
    "integration_contracts", "security_controls", "failure_modes",
    "baseline_acceptance_criteria",
}
PHASE_TEXT_FIELDS = {
    "mandate", "sponsor", "problem_statement", "research_findings", "limitations", "review_id",
    "preliminary_risk", "benefit_hypothesis", "technical_assessment",
    "economic_assessment", "schedule", "risk_assessment", "decision_ref",
    "rationale", "decision_owner", "scope", "ux", "ui", "architecture",
    "accessibility", "usability_validation", "threat_model", "test_strategy",
    "data_classification", "privacy_assessment", "observability",
    "technical_specification", "implementation_plan", "release_strategy",
    "rollback_strategy", "change_control",
}
PHASE_NUMERIC_FIELDS = {
    "sample_size", "confidence", "preliminary_cost", "cost_range",
    "total_cost_of_ownership", "delivery_capacity",
}
PHASE_OBJECT_FIELDS = {
    "new_product_case", "existing_product_assessment", "hybrid_workstreams",
    "quality_signal", "option_comparison", "architecture_quality_attributes",
    "resource_baseline",
}
Q_PHASE_FIELDS = {
    1: {"defect_taxonomy", "affected_population", "quality_baseline", "target_quality"},
    2: {"containment_options", "quality_risk_register"},
    3: {"root_cause_analysis", "corrective_cost_model", "recurrence_probability"},
    4: {"quality_decision_owner", "residual_risk_acceptance"},
    5: {"corrective_requirements", "regression_acceptance_criteria"},
    6: {"quality_user_journeys", "accessibility_regression"},
    7: {"regression_test_matrix", "security_regression", "quality_observability"},
    8: {"independent_quality_assessor"},
    9: {"quality_exit_thresholds", "monitoring_window", "reopen_triggers"},
}
Q_LIST_FIELDS = {"defect_taxonomy", "affected_population", "containment_options",
                 "quality_risk_register", "corrective_requirements",
                 "regression_acceptance_criteria", "quality_user_journeys",
                 "regression_test_matrix", "security_regression", "reopen_triggers"}
Q_TEXT_FIELDS = {"root_cause_analysis", "corrective_cost_model",
                 "quality_decision_owner", "residual_risk_acceptance",
                 "accessibility_regression", "quality_observability",
                 "independent_quality_assessor", "quality_exit_thresholds",
                 "monitoring_window"}
Q_NUMERIC_FIELDS = {"quality_baseline", "target_quality", "recurrence_probability"}


def _json(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValidationError("design evidence must be finite JSON data") from exc


def _digest(value: Any) -> str:
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _required(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} is required")
    return value.strip()


@dataclass(frozen=True, slots=True)
class DesignSnapshot:
    snapshot_id: str
    project_id: str
    route: str
    revision: int
    digest: str
    status: str
    created_at: str


class DesignStandardStore:
    """Append-only design package, controls, reviews and snapshot governance."""

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database != ":memory:":
            Path(self.database).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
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
            CREATE TABLE IF NOT EXISTS design_phase_evidence(
                evidence_id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(project_id),
                route TEXT NOT NULL CHECK(route IN ('A','B','C','Q')),
                phase INTEGER NOT NULL CHECK(phase BETWEEN 0 AND 11),
                status TEXT NOT NULL CHECK(status IN ('READY','BLOCKED','NOT_APPLICABLE')),
                evidence_json TEXT NOT NULL, evidence_digest TEXT NOT NULL,
                recorded_by TEXT NOT NULL, created_at TEXT NOT NULL,
                UNIQUE(project_id, route, phase)
            );
            CREATE TABLE IF NOT EXISTS design_artifacts(
                artifact_id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(project_id),
                artifact_type TEXT NOT NULL, version INTEGER NOT NULL CHECK(version > 0),
                content_json TEXT NOT NULL, content_digest TEXT NOT NULL,
                owner_id TEXT NOT NULL, evidence_refs_json TEXT NOT NULL,
                review_status TEXT NOT NULL CHECK(review_status IN ('DRAFT','REVIEWED','APPROVED','REJECTED')),
                created_at TEXT NOT NULL, UNIQUE(project_id, artifact_type, version)
            );
            CREATE TABLE IF NOT EXISTS design_artifact_reviews(
                artifact_review_id TEXT PRIMARY KEY, artifact_id TEXT NOT NULL REFERENCES design_artifacts(artifact_id),
                reviewer_id TEXT NOT NULL, decision TEXT NOT NULL CHECK(decision IN ('REVIEWED','APPROVED','REJECTED')),
                rationale TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS design_controls(
                control_id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(project_id),
                control_key TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('PASS','FAIL','NA')),
                rationale TEXT NOT NULL, evidence_refs_json TEXT NOT NULL,
                reviewer_id TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS design_reviews(
                review_id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(project_id),
                route TEXT NOT NULL DEFAULT 'A' CHECK(route IN ('A','B','C','Q')),
                decision TEXT NOT NULL CHECK(decision IN ('APPROVED','CONDITIONAL','REWORK','REJECTED','DEFERRED')),
                reviewer_id TEXT NOT NULL, artifact_manifest_digest TEXT NOT NULL,
                findings_json TEXT NOT NULL, conditions_json TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS design_snapshots(
                snapshot_id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(project_id),
                route TEXT NOT NULL, revision INTEGER NOT NULL, digest TEXT NOT NULL,
                manifest_json TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('FROZEN','AUTHORIZED','EXECUTING','VERIFIED','ACCEPTED')),
                created_by TEXT NOT NULL, created_at TEXT NOT NULL,
                UNIQUE(project_id, revision)
            );
            CREATE TABLE IF NOT EXISTS design_verifications(
                verification_id TEXT PRIMARY KEY, snapshot_id TEXT NOT NULL REFERENCES design_snapshots(snapshot_id),
                snapshot_digest TEXT NOT NULL, authorization_id TEXT NOT NULL, intent_id TEXT NOT NULL,
                evidence_json TEXT NOT NULL, verified_by TEXT NOT NULL, created_at TEXT NOT NULL,
                UNIQUE(snapshot_id, intent_id)
            );
            CREATE TABLE IF NOT EXISTS design_acceptance(
                acceptance_id TEXT PRIMARY KEY, snapshot_id TEXT NOT NULL REFERENCES design_snapshots(snapshot_id),
                snapshot_digest TEXT NOT NULL, result TEXT NOT NULL CHECK(result IN ('ACCEPTED','REJECTED')),
                evidence_json TEXT NOT NULL, accepted_by TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS specification_verification_receipts(
                receipt_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL REFERENCES projects(project_id),
                request_id TEXT NOT NULL,
                route TEXT NOT NULL CHECK(route IN ('A','B','C')),
                specification_artifact_id TEXT NOT NULL REFERENCES design_artifacts(artifact_id),
                verification_plan_digest_sha256 TEXT NOT NULL,
                receipt_digest_sha256 TEXT NOT NULL,
                receipt_json TEXT NOT NULL,
                submitted_by TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(project_id, request_id, route, specification_artifact_id, verification_plan_digest_sha256)
            );
            CREATE INDEX IF NOT EXISTS idx_spec_verification_receipts_project_request
                ON specification_verification_receipts(project_id, request_id, created_at);
            CREATE TRIGGER IF NOT EXISTS specification_verification_receipts_no_update
            BEFORE UPDATE ON specification_verification_receipts
            BEGIN SELECT RAISE(ABORT, 'specification verification receipts are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS specification_verification_receipts_no_delete
            BEFORE DELETE ON specification_verification_receipts
            BEGIN SELECT RAISE(ABORT, 'specification verification receipts cannot be deleted'); END;
            CREATE TRIGGER IF NOT EXISTS design_artifacts_no_update BEFORE UPDATE ON design_artifacts
            BEGIN SELECT RAISE(ABORT, 'design artifacts are append-only; create a new version'); END;
            CREATE TRIGGER IF NOT EXISTS design_artifacts_no_delete BEFORE DELETE ON design_artifacts
            BEGIN SELECT RAISE(ABORT, 'design artifacts cannot be deleted'); END;
            CREATE TRIGGER IF NOT EXISTS design_controls_no_update BEFORE UPDATE ON design_controls
            BEGIN SELECT RAISE(ABORT, 'design controls are append-only'); END;
            CREATE TRIGGER IF NOT EXISTS design_controls_no_delete BEFORE DELETE ON design_controls
            BEGIN SELECT RAISE(ABORT, 'design controls cannot be deleted'); END;
            CREATE TRIGGER IF NOT EXISTS design_reviews_no_update BEFORE UPDATE ON design_reviews
            BEGIN SELECT RAISE(ABORT, 'design reviews are append-only'); END;
            CREATE TRIGGER IF NOT EXISTS design_reviews_no_delete BEFORE DELETE ON design_reviews
            BEGIN SELECT RAISE(ABORT, 'design reviews cannot be deleted'); END;
            CREATE TRIGGER IF NOT EXISTS design_snapshots_no_delete BEFORE DELETE ON design_snapshots
            BEGIN SELECT RAISE(ABORT, 'design snapshots cannot be deleted'); END;
            """)
            review_columns = {row["name"] for row in conn.execute("PRAGMA table_info(design_reviews)")}
            if "route" not in review_columns:
                conn.execute("ALTER TABLE design_reviews ADD COLUMN route TEXT NOT NULL DEFAULT 'A'")
    
    def record_phase(
        self,
        *,
        project_id: str,
        route: str,
        phase: int,
        status: str,
        evidence: dict,
        recorded_by: str,
        a12_governance_finalization: bool = False,
    ) -> str:
        route = _required(route, "route").upper()
        if route not in ROUTES: raise ValidationError("route must be A, B, C or Q")
        if not isinstance(phase, int) or isinstance(phase, bool) or not 0 <= phase <= 11:
            raise ValidationError("phase must be an integer from 0 to 11")
        if status not in {"READY", "BLOCKED", "NOT_APPLICABLE"}:
            raise ValidationError("invalid phase status")
        if route == "A" and phase == 11 and a12_governance_finalization is not True:
            raise ConflictError(
                "Route A A12 must be recorded through the evidence-bound A12 governance finalizer"
            )
        if not isinstance(evidence, dict) or not evidence:
            raise ValidationError("phase evidence must be a non-empty object")
        required_fields = set(PHASE_REQUIRED_FIELDS.get(phase, set()))
        # Route A's canonical phase ledger is request-scoped. Keep that scope
        # inside the immutable evidence payload so a project-level DesignStandard
        # row cannot be replayed to accept a different request for the same project.
        if route == "A":
            required_fields.add("request_id")
        if phase == 0:
            required_fields.add(ROUTE_INTAKE_FIELDS[route])
        if phase == 10:
            required_fields.update({"snapshot_id", "snapshot_digest", "authorization_id"})
        if phase == 11:
            required_fields.update({"snapshot_id", "snapshot_digest", "acceptance_id"})
        if route == "Q" and 1 <= phase <= 9:
            required_fields.update(Q_PHASE_FIELDS.get(phase, set()))
        missing_fields = sorted(required_fields - set(evidence))
        if missing_fields:
            raise ValidationError(f"phase {phase} evidence missing required fields: {missing_fields}")
        allowed_fields = set(required_fields)
        allowed_fields.update({"confidence", "sample_size", "cost_range", "sensitivity_analysis",
                               "evidence_refs", "quality_signal", "new_product_case",
                               "existing_product_assessment", "hybrid_workstreams"})
        if phase == 10:
            allowed_fields.update({"snapshot_id", "snapshot_digest", "authorization_id"})
        if phase == 11:
            allowed_fields.update({"snapshot_id", "snapshot_digest", "acceptance_id"})
        unsupported_fields = sorted(set(evidence) - allowed_fields)
        if unsupported_fields:
            raise ValidationError(f"phase {phase} evidence contains unsupported fields: {unsupported_fields}")
        if phase == 4 and evidence.get("decision") == "CONDITIONAL_GO" and not evidence.get("conditions"):
            raise ValidationError("CONDITIONAL_GO requires explicit decision conditions")
        if phase == 4 and evidence.get("decision") == "NO_GO" and not evidence.get("rejected_options"):
            raise ValidationError("NO_GO requires documented rejected options")
        for field in PHASE_TEXT_FIELDS | Q_TEXT_FIELDS:
            if field in evidence:
                _required(evidence[field], field)
        for field in PHASE_LIST_FIELDS | Q_LIST_FIELDS:
            if field in evidence:
                value = evidence[field]
                if not isinstance(value, list) or not value:
                    raise ValidationError(f"{field} must be a non-empty array")
                if field == "evidence_refs":
                    if not all(isinstance(item, str) and item.strip() for item in value):
                        raise ValidationError("evidence_refs must contain non-empty string references")
                elif not all(isinstance(item, (str, dict)) and (not isinstance(item, str) or item.strip()) for item in value):
                    raise ValidationError(f"{field} contains an invalid item")
        for field in PHASE_NUMERIC_FIELDS | Q_NUMERIC_FIELDS:
            if field in evidence:
                value = evidence[field]
                if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
                    raise ValidationError(f"{field} must be a non-negative number")
        if "sample_size" in evidence and (
            isinstance(evidence["sample_size"], bool)
            or not isinstance(evidence["sample_size"], int)
            or evidence["sample_size"] < 1
        ):
            raise ValidationError("sample_size must be a positive integer")
        if "confidence" in evidence and evidence["confidence"] > 1:
            raise ValidationError("confidence must be between 0 and 1")
        if "recurrence_probability" in evidence and evidence["recurrence_probability"] > 1:
            raise ValidationError("recurrence_probability must be between 0 and 1")
        for field in ("quality_baseline", "target_quality"):
            if field in evidence and evidence[field] > 1:
                raise ValidationError(f"{field} must be between 0 and 1")
        if route == "Q" and phase == 1 and evidence["target_quality"] <= evidence["quality_baseline"]:
            raise ValidationError("Route Q target_quality must exceed the measured quality_baseline")
        if phase == 4 and evidence["decision"] == "CONDITIONAL_GO" and not evidence["conditions"]:
            raise ValidationError("CONDITIONAL_GO requires explicit decision conditions")
        if phase == 4 and evidence["decision"] == "NO_GO" and not evidence["rejected_options"]:
            raise ValidationError("NO_GO requires documented rejected options")
        for field in PHASE_OBJECT_FIELDS:
            if field in evidence and (not isinstance(evidence[field], dict) or not evidence[field]):
                raise ValidationError(f"{field} must be a non-empty object")
        if "decision" in evidence and evidence["decision"] not in PHASE_ENUMS[(4, "decision")]:
            raise ValidationError("decision must be GO, NO_GO, CONDITIONAL_GO or DEFER")
        actor = _required(recorded_by, "recorded_by")
        project_id = _required(project_id, "project_id")
        evidence_json = _json(evidence)
        with closing(self._connect()) as conn:
            # Phase 10 delegates to the existing authorization store on another
            # connection; do not hold a SQLite write lock across that call.
            if phase < 10:
                conn.execute("BEGIN IMMEDIATE")
            prior = conn.execute("SELECT * FROM design_phase_evidence WHERE project_id=? AND route=? AND phase=?",
                                 (project_id, route, phase)).fetchone()
            if prior:
                if prior["evidence_digest"] == _digest(evidence) and prior["status"] == status:
                    return prior["evidence_id"]
                raise ConflictError("phase evidence is immutable; create a governed new project revision")

            if phase > 0 and not (route == "A" and phase == 11 and a12_governance_finalization is True):
                predecessor = conn.execute("SELECT status FROM design_phase_evidence WHERE project_id=? AND route=? AND phase=?",
                                           (project_id, route, phase-1)).fetchone()
                if predecessor is None or predecessor["status"] != "READY":
                    raise ConflictError(f"phase {phase} requires READY evidence for phase {phase-1}")
            if phase == 8:
                review = conn.execute(
                    "SELECT decision,reviewer_id FROM design_reviews WHERE review_id=? AND project_id=? AND route=?",
                    (evidence["review_id"], project_id, route),
                ).fetchone()
                if review is None or review["decision"] != "APPROVED":
                    raise ConflictError("phase 8 requires an APPROVED formal review for this project")
                if route == "Q" and evidence["independent_quality_assessor"] == review["reviewer_id"]:
                    raise ConflictError("Route Q quality assessor must be independent from the formal reviewer")
            if phase in {10, 11} and status != "READY":
                raise ConflictError("authorization and acceptance phases must be READY to advance")
            if phase == 10:
                required = {"snapshot_id", "snapshot_digest", "authorization_id"}
                if not required.issubset(evidence):
                    raise ValidationError("phase 10 requires exact Snapshot ID, digest and existing SCC authorization ID")
                snapshot = conn.execute(
                    "SELECT project_id,route,digest,status FROM design_snapshots WHERE snapshot_id=?",
                    (evidence["snapshot_id"],),
                ).fetchone()
                if snapshot is None:
                    raise NotFoundError("A11 Snapshot not found")
                if (snapshot["project_id"] != project_id or snapshot["route"] != route
                        or snapshot["digest"] != evidence["snapshot_digest"]):
                    raise ConflictError("A11 authorization must bind the exact Snapshot for this project and route")
                self.authorize_execution(snapshot_id=evidence["snapshot_id"],
                                         snapshot_digest=evidence["snapshot_digest"],
                                         authorization_id=evidence["authorization_id"])
            if phase == 11:
                required = {"snapshot_id", "snapshot_digest", "acceptance_id"}
                if not required.issubset(evidence):
                    raise ValidationError("phase 11 requires Snapshot ID, digest and SCC acceptance reference")
                accepted = conn.execute(
                    """SELECT 1
                       FROM design_acceptance a
                       JOIN design_snapshots s ON s.snapshot_id=a.snapshot_id
                       WHERE a.acceptance_id=? AND a.snapshot_id=? AND a.snapshot_digest=?
                         AND a.result='ACCEPTED' AND s.project_id=? AND s.route=?
                         AND s.digest=? AND s.status='ACCEPTED'""",
                    (evidence["acceptance_id"], evidence["snapshot_id"],
                     evidence["snapshot_digest"], project_id, route,
                     evidence["snapshot_digest"]),
                ).fetchone()
                if accepted is None:
                    raise ConflictError(
                        "phase 11 requires accepted evidence for the exact Snapshot, project and route"
                    )
            evidence_id = new_id("phase_evidence")
            conn.execute("INSERT INTO design_phase_evidence VALUES(?,?,?,?,?,?,?,?,?)",
                         (evidence_id, project_id, route, phase, status, evidence_json,
                          _digest(evidence), actor, utc_now()))
            conn.commit()
            return evidence_id

    def record_artifact(self, *, project_id: str, artifact_type: str, content: dict,
                        owner_id: str, evidence_refs: list[str], review_status: str = "DRAFT") -> str:
        kind = _required(artifact_type, "artifact_type").upper()
        if kind not in DESIGN_ARTIFACTS: raise ValidationError("unknown Design Package artifact")
        if not isinstance(content, dict) or not content: raise ValidationError("artifact content is required")
        refs = sorted({_required(x, "evidence_ref") for x in evidence_refs})
        if not refs: raise ValidationError("artifact requires evidence references")
        if review_status != "DRAFT":
            raise ValidationError("artifact authors can only create DRAFT; reviewers must use review_artifact")
        content_json = _json(content)
        content_digest = hashlib.sha256(content_json.encode("utf-8")).hexdigest()
        owner = _required(owner_id, "owner_id")
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            # Exact-content retries are idempotent. A changed specification digest
            # creates a new append-only version; an identical retry reuses its ID.
            existing = conn.execute(
                "SELECT artifact_id, evidence_refs_json FROM design_artifacts "
                "WHERE project_id=? AND artifact_type=? AND content_digest=? "
                "ORDER BY version DESC LIMIT 1",
                (project_id, kind, content_digest),
            ).fetchone()
            if existing is not None:
                if existing["evidence_refs_json"] != _json(refs):
                    raise ConflictError(
                        "identical design artifact content was submitted with different evidence references"
                    )
                conn.commit()
                return str(existing["artifact_id"])
            row = conn.execute("SELECT COALESCE(MAX(version),0) AS v FROM design_artifacts WHERE project_id=? AND artifact_type=?",
                               (project_id, kind)).fetchone()
            version = int(row["v"]) + 1
            artifact_id = new_id("design_artifact")
            conn.execute("INSERT INTO design_artifacts VALUES(?,?,?,?,?,?,?,?,?,?)",
                         (artifact_id, project_id, kind, version, content_json, content_digest,
                          owner, _json(refs), review_status, utc_now()))
            conn.commit()
            return artifact_id

    def get_artifact(self, *, artifact_id: str) -> dict[str, Any]:
        """Read one persisted artifact and independently verify its canonical digest."""
        artifact_id = _required(artifact_id, "artifact_id")
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT artifact_id, project_id, artifact_type, version, content_json, "
                "content_digest, owner_id, evidence_refs_json, review_status, created_at "
                "FROM design_artifacts WHERE artifact_id=?",
                (artifact_id,),
            ).fetchone()
        if row is None:
            raise NotFoundError("design artifact not found")
        try:
            content = json.loads(row["content_json"])
            evidence_refs = json.loads(row["evidence_refs_json"])
        except (TypeError, json.JSONDecodeError) as exc:
            raise ConflictError("design artifact persisted JSON is invalid") from exc
        actual_digest = hashlib.sha256(row["content_json"].encode("utf-8")).hexdigest()
        if actual_digest != row["content_digest"]:
            raise ConflictError("design artifact content digest verification failed")
        if not isinstance(content, dict) or not isinstance(evidence_refs, list):
            raise ConflictError("design artifact persisted shape is invalid")
        return {
            "artifact_id": row["artifact_id"],
            "project_id": row["project_id"],
            "artifact_type": row["artifact_type"],
            "version": row["version"],
            "content": content,
            "content_digest_sha256": actual_digest,
            "owner_id": row["owner_id"],
            "evidence_refs": evidence_refs,
            "review_status": row["review_status"],
            "created_at": row["created_at"],
        }

    def review_artifact(self, *, artifact_id: str, reviewer_id: str,
                        decision: str, rationale: str) -> str:
        if decision not in {"REVIEWED", "APPROVED", "REJECTED"}:
            raise ValidationError("invalid artifact review decision")
        reason = _required(rationale, "rationale")
        with closing(self._connect()) as conn:
            artifact = conn.execute("SELECT owner_id FROM design_artifacts WHERE artifact_id=?", (artifact_id,)).fetchone()
            if artifact is None:
                raise NotFoundError("design artifact not found")
            reviewer = _required(reviewer_id, "reviewer_id")
            if reviewer == artifact["owner_id"]:
                raise ConflictError("artifact review must be independent from its author")
            review_id = new_id("artifact_review")
            conn.execute("INSERT INTO design_artifact_reviews VALUES(?,?,?,?,?,?)", (review_id, artifact_id, reviewer, decision, reason, utc_now()))
            return review_id

    def record_control(self, *, project_id: str, control_key: str, status: str,
                       rationale: str, evidence_refs: list[str], reviewer_id: str) -> str:
        key = _required(control_key, "control_key").upper()
        if key not in CRITICAL_CONTROLS: raise ValidationError("unknown critical control")
        if status not in {"PASS", "FAIL", "NA"}: raise ValidationError("control status must be PASS, FAIL or NA")
        reason = _required(rationale, "rationale")
        refs = sorted({_required(x, "evidence_ref") for x in evidence_refs})
        if status == "NA" and len(reason) < 30:
            raise ValidationError("N/A requires a substantive justification and reviewer disposition")
        if status == "PASS" and not refs:
            raise ValidationError("PASS requires evidence references")
        with closing(self._connect()) as conn:
            control_id = new_id("design_control")
            conn.execute("INSERT INTO design_controls VALUES(?,?,?,?,?,?,?,?)",
                         (control_id, project_id, key, status, reason, _json(refs),
                          _required(reviewer_id, "reviewer_id"), utc_now()))
            return control_id

    def record_formal_review(self, *, project_id: str, route: str, decision: str, reviewer_id: str,
                             findings: list[str], conditions: list[str]) -> str:
        if decision not in {"APPROVED", "CONDITIONAL", "REWORK", "REJECTED", "DEFERRED"}:
            raise ValidationError("invalid formal design review decision")
        if decision == "APPROVED" and findings:
            raise ConflictError("APPROVED review cannot retain unresolved findings")
        project_id = _required(project_id, "project_id")
        route = _required(route, "route").upper()
        if route not in ROUTES:
            raise ValidationError("route must be A, B, C or Q")
        reviewer = _required(reviewer_id, "reviewer_id")
        if not isinstance(findings, list) or not all(isinstance(x, str) and x.strip() for x in findings):
            raise ValidationError("findings must be a list of non-empty strings")
        if not isinstance(conditions, list) or not all(isinstance(x, str) and x.strip() for x in conditions):
            raise ValidationError("conditions must be a list of non-empty strings")
        if decision == "APPROVED" and conditions:
            raise ConflictError("APPROVED review cannot retain unresolved conditions")
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            phases = conn.execute(
                "SELECT phase,status FROM design_phase_evidence WHERE project_id=? AND route=?",
                (project_id, route),
            ).fetchall()
            phase_map = {row["phase"]: row["status"] for row in phases}
            missing = [phase for phase in range(8) if phase_map.get(phase) != "READY"]
            if missing:
                raise ConflictError(f"formal review requires phases 0-7 READY for route {route}: {missing}")
            artifacts = conn.execute("SELECT artifact_id,artifact_type,version,content_digest,owner_id FROM design_artifacts WHERE project_id=?",
                                     (project_id,)).fetchall()
            latest = {}
            for a in artifacts:
                if a["artifact_type"] not in latest or a["version"] > latest[a["artifact_type"]]["version"]:
                    latest[a["artifact_type"]] = dict(a)
            manifest = {
                key: {"artifact_id": item["artifact_id"], "artifact_type": item["artifact_type"],
                      "version": item["version"], "content_digest": item["content_digest"]}
                for key, item in sorted(latest.items())
            }
            if set(manifest) != set(DESIGN_ARTIFACTS):
                raise ConflictError("formal review requires all eleven Design Package artifacts")
            owners = {item["owner_id"] for item in latest.values()}
            if reviewer in owners:
                raise ConflictError("formal design reviewer must be independent from all artifact owners")
            artifact_reviewers = set()
            for artifact in manifest.values():
                review = conn.execute("SELECT reviewer_id,decision FROM design_artifact_reviews WHERE artifact_id=? ORDER BY created_at DESC,rowid DESC LIMIT 1",
                                      (artifact["artifact_id"],)).fetchone()
                if review is None or review["decision"] not in {"REVIEWED", "APPROVED"}:
                    raise ConflictError("all Design Package artifacts require independent review")
                artifact_reviewers.add(review["reviewer_id"])
            if reviewer in artifact_reviewers:
                raise ConflictError("formal design reviewer must be independent from all artifact reviewers")
            if decision == "APPROVED" and len(manifest) != 11:
                raise ConflictError("complete Design Package required")
            review_id = new_id("design_review")
            conn.execute("INSERT INTO design_reviews(review_id,project_id,route,decision,reviewer_id,artifact_manifest_digest,findings_json,conditions_json,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                         (review_id, project_id, route, decision, reviewer,
                          _digest(manifest), _json(findings), _json(conditions), utc_now()))
            conn.commit()
            return review_id

    def freeze_baseline(self, *, project_id: str, route: str, created_by: str) -> DesignSnapshot:
        route = _required(route, "route").upper()
        if route not in ROUTES: raise ValidationError("route must be A, B, C or Q")
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            phases = conn.execute("SELECT phase,status,evidence_digest,evidence_json,recorded_by FROM design_phase_evidence WHERE project_id=? AND route=?",
                                  (project_id, route)).fetchall()
            phase_map = {r["phase"]: r["status"] for r in phases}
            phase_evidence = {
                str(r["phase"]): {
                    "status": r["status"], "evidence_digest": r["evidence_digest"],
                    "evidence": json.loads(r["evidence_json"]), "recorded_by": r["recorded_by"],
                } for r in phases
            }
            missing_phases = [p for p in range(10) if phase_map.get(p) != "READY"]
            if missing_phases: raise ConflictError(f"baseline blocked; phases not READY: {missing_phases}")
            artifacts = conn.execute("SELECT artifact_id,artifact_type,version,content_digest FROM design_artifacts WHERE project_id=?",
                                     (project_id,)).fetchall()
            latest = {}
            for a in artifacts:
                if a["artifact_type"] not in latest or a["version"] > latest[a["artifact_type"]]["version"]:
                    latest[a["artifact_type"]] = dict(a)
            if set(latest) != set(DESIGN_ARTIFACTS):
                raise ConflictError("baseline requires all eleven Design Package artifacts")
            for artifact in latest.values():
                review = conn.execute("SELECT decision FROM design_artifact_reviews WHERE artifact_id=? ORDER BY created_at DESC,rowid DESC LIMIT 1",
                                      (artifact["artifact_id"],)).fetchone()
                if review is None or review["decision"] not in {"REVIEWED", "APPROVED"}:
                    raise ConflictError("baseline requires independently reviewed artifacts")
            controls = conn.execute("SELECT rowid AS seq,control_key,status,rationale,evidence_refs_json FROM design_controls WHERE project_id=? ORDER BY rowid",
                                    (project_id,)).fetchall()
            latest_controls = {}
            for c in controls: latest_controls[c["control_key"]] = dict(c)
            if set(latest_controls) != set(CRITICAL_CONTROLS):
                raise ConflictError("baseline requires all nine critical controls")
            if any(c["status"] == "FAIL" for c in latest_controls.values()):
                raise ConflictError("failed critical control blocks baseline")
            review = conn.execute("SELECT * FROM design_reviews WHERE project_id=? AND route=? ORDER BY created_at DESC,rowid DESC LIMIT 1",
                                  (project_id, route)).fetchone()
            if review is None or review["decision"] != "APPROVED":
                raise ConflictError("formal design review APPROVED is required")
            if review["artifact_manifest_digest"] != _digest({
                key: {"artifact_id": item["artifact_id"], "artifact_type": item["artifact_type"],
                      "version": item["version"], "content_digest": item["content_digest"]}
                for key, item in sorted(latest.items())
            }):
                raise ConflictError("formal review does not match the latest Design Package versions")
            manifest = {"route": route, "phases": phase_map, "phase_evidence": phase_evidence, "artifacts": latest,
                        "controls": latest_controls, "review_id": review["review_id"],
                        "review_manifest_digest": review["artifact_manifest_digest"]}
            digest = _digest(manifest)
            row = conn.execute("SELECT COALESCE(MAX(revision),0) AS v FROM design_snapshots WHERE project_id=?",
                               (project_id,)).fetchone()
            revision = int(row["v"]) + 1
            snapshot_id = new_id("design_snapshot")
            conn.execute("INSERT INTO design_snapshots VALUES(?,?,?,?,?,?,?,?,?)",
                         (snapshot_id, project_id, route, revision, digest, _json(manifest),
                          "FROZEN", _required(created_by, "created_by"), utc_now()))
            conn.commit()
            return DesignSnapshot(snapshot_id, project_id, route, revision, digest, "FROZEN",
                                  conn.execute("SELECT created_at FROM design_snapshots WHERE snapshot_id=?",
                                               (snapshot_id,)).fetchone()["created_at"])

    def get_snapshot(self, *, snapshot_id: str, project_id: str) -> DesignSnapshot:
        """Read back a frozen design Snapshot and verify its canonical manifest digest."""
        snapshot_id = _required(snapshot_id, "snapshot_id")
        project_id = _required(project_id, "project_id")
        with closing(self._connect()) as conn:
            row = conn.execute(
                """SELECT snapshot_id,project_id,route,revision,digest,manifest_json,status,created_at
                   FROM design_snapshots WHERE snapshot_id=? AND project_id=?""",
                (snapshot_id, project_id),
            ).fetchone()
        if row is None:
            raise NotFoundError("design snapshot not found for project")
        try:
            manifest = json.loads(row["manifest_json"])
        except (TypeError, ValueError, json.JSONDecodeError):
            raise ValidationError("persisted design Snapshot manifest is malformed") from None
        if not isinstance(manifest, dict):
            raise ConflictError("persisted design Snapshot manifest is not an object")
        if manifest.get("snapshot_source") == "scc.project_context_snapshot":
            if manifest.get("snapshot_id") != row["snapshot_id"] or manifest.get("snapshot_digest") != "sha256:" + row["digest"]:
                raise ConflictError("project context Snapshot projection identity or digest mismatch")
        elif _digest(manifest) != row["digest"]:
            raise ConflictError("persisted design Snapshot manifest digest verification failed")
        if row["status"] not in {"FROZEN", "AUTHORIZED", "EXECUTING", "VERIFIED", "ACCEPTED"}:
            raise ValidationError("persisted design Snapshot status is invalid")
        return DesignSnapshot(
            row["snapshot_id"], row["project_id"], row["route"], row["revision"],
            row["digest"], row["status"], row["created_at"],
        )

    def register_project_context_snapshot(self, *, snapshot: dict[str, Any], created_by: str) -> str:
        """Register a compact, read-only DesignStandard projection of the canonical SCC Snapshot.

        ProjectContextSnapshotStore remains the source of truth. This projection
        exists only to preserve the existing DesignStandard verification/acceptance
        foreign-key contract; it stores the source ID and digest, not a second copy
        of the Snapshot payload.
        """
        from .project_context_snapshot import verify_snapshot_digest

        if not isinstance(snapshot, dict) or not verify_snapshot_digest(snapshot):
            raise ValidationError("cannot project an invalid Project Context Snapshot")
        project = snapshot.get("project")
        if not isinstance(project, dict) or not isinstance(project.get("project_id"), str):
            raise ValidationError("Project Context Snapshot has no project identity")
        snapshot_id = snapshot.get("snapshot_id")
        digest_value = snapshot.get("snapshot_digest")
        if not isinstance(snapshot_id, str) or not snapshot_id.strip():
            raise ValidationError("Project Context Snapshot ID is required")
        if not isinstance(digest_value, str) or not digest_value.startswith("sha256:"):
            raise ValidationError("Project Context Snapshot digest is invalid")
        if not isinstance(created_by, str) or not created_by.strip():
            raise ValidationError("Snapshot projection creator is required")
        project_id = project["project_id"]
        digest = digest_value.removeprefix("sha256:")
        manifest = {
            "snapshot_source": "scc.project_context_snapshot",
            "snapshot_id": snapshot_id,
            "snapshot_digest": digest_value,
        }
        manifest_json = json.dumps(manifest, ensure_ascii=False, sort_keys=True,
                                   separators=(",", ":"), allow_nan=False)
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute(
                "SELECT project_id,route,digest,manifest_json,status FROM design_snapshots WHERE snapshot_id=?",
                (snapshot_id,),
            ).fetchone()
            if existing is not None:
                if (
                    existing["project_id"] != project_id or existing["route"] != "A"
                    or existing["digest"] != digest or existing["manifest_json"] != manifest_json
                ):
                    raise ConflictError("DesignStandard Snapshot projection conflicts with the canonical Project Context Snapshot")
                conn.commit()
                return snapshot_id
            revision = conn.execute(
                "SELECT COALESCE(MAX(revision),0)+1 FROM design_snapshots WHERE project_id=?",
                (project_id,),
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO design_snapshots "
                "(snapshot_id,project_id,route,revision,digest,manifest_json,status,created_by,created_at) "
                "VALUES(?,?,'A',?,?,?,'FROZEN',?,?)",
                (snapshot_id, project_id, revision, digest, manifest_json, created_by, utc_now()),
            )
            conn.commit()
        return snapshot_id

    def authorize_execution(self, *, snapshot_id: str, snapshot_digest: str,
                            authorization_id: str) -> str:
        """Validate and bind the existing SCC execution authorization; never mint one."""
        from datetime import datetime, timezone
        from .execution_governance import ExecutionGovernanceStore

        governance = ExecutionGovernanceStore(self.database)
        authorization = governance.get_authorization(_required(authorization_id, "authorization_id"))
        if authorization.decision != "ALLOW":
            raise ConflictError("existing SCC execution authorization is not ALLOW")
        if authorization.revoked_at is not None:
            raise ConflictError("existing SCC execution authorization has been revoked")
        expiry = datetime.fromisoformat(authorization.expires_at.replace("Z", "+00:00"))
        if expiry.tzinfo is None or expiry <= datetime.now(timezone.utc):
            raise ConflictError("existing SCC execution authorization is expired or invalid")
        if authorization.snapshot_id != snapshot_id:
            raise ConflictError("existing SCC authorization references a different Snapshot ID")
        if authorization.snapshot_digest_sha256 != snapshot_digest:
            raise ConflictError("existing SCC authorization references a different Snapshot digest")
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            snapshot = conn.execute("SELECT digest,status FROM design_snapshots WHERE snapshot_id=?", (snapshot_id,)).fetchone()
            if snapshot is None: raise NotFoundError("design snapshot not found")
            if snapshot["digest"] != snapshot_digest: raise ConflictError("snapshot digest mismatch")
            if snapshot["status"] == "FROZEN":
                changed = conn.execute(
                    "UPDATE design_snapshots SET status='AUTHORIZED' WHERE snapshot_id=? AND digest=? AND status='FROZEN'",
                    (snapshot_id, snapshot_digest),
                ).rowcount
                if changed != 1:
                    raise ConflictError("Snapshot authorization was concurrently consumed or changed")
            elif snapshot["status"] not in {"AUTHORIZED", "EXECUTING", "VERIFIED", "ACCEPTED"}:
                raise ConflictError("Snapshot is not available for this exact existing authorization")
            conn.commit()
        return authorization.authorization_id
    def verify_execution(self, *, snapshot_id: str, snapshot_digest: str,
                         authorization_id: str, intent_id: str,
                         evidence: dict, verified_by: str) -> str:
        """Verify the exact successful CAYU dispatch authorized by SCC."""
        from .execution_governance import ExecutionGovernanceStore
        snapshot_id = _required(snapshot_id, "snapshot_id")
        snapshot_digest = _required(snapshot_digest, "snapshot_digest")
        if len(snapshot_digest) != 64 or any(c not in "0123456789abcdef" for c in snapshot_digest):
            raise ValidationError("snapshot_digest must be a lowercase SHA-256 hex digest")
        if not isinstance(evidence, dict) or not evidence:
            raise ValidationError("verification evidence is required")
        verifier = _required(verified_by, "verified_by")
        governance = ExecutionGovernanceStore(self.database)
        authorization = governance.get_authorization(_required(authorization_id, "authorization_id"))
        intent = governance.get_intent(_required(intent_id, "intent_id"))
        from .budget_ledger import BudgetLedger
        execution_proof = BudgetLedger(self.database).get_verified_execution_proof(intent.intent_id)
        from datetime import datetime, timezone
        if authorization.decision != "ALLOW" or authorization.revoked_at is not None:
            raise ConflictError("verification requires an active ALLOW authorization")
        expiry = datetime.fromisoformat(authorization.expires_at.replace("Z", "+00:00"))
        if expiry.tzinfo is None or expiry <= datetime.now(timezone.utc):
            raise ConflictError("verification requires an unexpired authorization")
        if intent.state != "SUCCEEDED":
            raise ConflictError("CAYU dispatch intent must be SUCCEEDED before verification")
        if intent.authorization_id != authorization.authorization_id:
            raise ConflictError("dispatch intent does not consume the supplied SCC authorization")
        if authorization.project_id != intent.project_id:
            raise ConflictError("SCC authorization and CAYU intent belong to different projects")
        if authorization.plan_id != intent.plan_id or authorization.task_id != intent.task_id:
            raise ConflictError("SCC authorization and CAYU intent have different plan/task scope")
        if authorization.request_digest != intent.request_digest:
            raise ConflictError("SCC authorization and CAYU intent request digests differ")
        if authorization.snapshot_id != snapshot_id or authorization.snapshot_digest_sha256 != snapshot_digest:
            raise ConflictError("SCC authorization does not match the exact design Snapshot")
        if intent.snapshot_id != snapshot_id or intent.approved_snapshot_digest != snapshot_digest:
            raise ConflictError("CAYU dispatch intent does not match the exact design Snapshot")
        if (execution_proof["project_id"] != intent.project_id
                or execution_proof["authorization_id"] != authorization_id
                or execution_proof["snapshot_id"] != snapshot_id
                or execution_proof["snapshot_digest"] != snapshot_digest
                or execution_proof["runtime_execution_id"] != intent.runtime_execution_id
                or execution_proof["terminal_status"] != "SUCCEEDED"):
            raise ConflictError("Durable reconciliation proof does not match the exact authorized execution")
        # Validate the authorization and intent before requiring downstream QCID
        # evidence. This preserves deterministic not-found and scope errors for
        # invalid dispatch references without weakening the independent QCID gate.
        qcid = evidence.get("qcid")
        if not isinstance(qcid, dict):
            raise ValidationError("verification requires an exact independent QCID record")
        qcid_fields = ("assessment_id", "artifact_digest", "verifier_id")
        if any(not isinstance(qcid.get(field), str) or not qcid[field].strip()
               for field in qcid_fields):
            raise ValidationError("verification QCID reference is incomplete")
        qcid_verifier = qcid["verifier_id"].strip()
        if qcid_verifier == verifier:
            raise ConflictError("Design verifier must differ from the independent QCID verifier")
        with closing(self._connect()) as conn:
            # Serialize the unique (Snapshot, intent) verification decision so
            # concurrent exact replays cannot race between read and insert.
            conn.execute("BEGIN IMMEDIATE")
            snapshot = conn.execute("SELECT status,digest,project_id FROM design_snapshots WHERE snapshot_id=?", (snapshot_id,)).fetchone()
            if snapshot is None: raise NotFoundError("design snapshot not found")
            if snapshot["digest"] != snapshot_digest: raise ConflictError("verification Snapshot digest mismatch")
            if snapshot["project_id"] != intent.project_id:
                raise ConflictError("design Snapshot and CAYU intent belong to different projects")
            if snapshot["project_id"] != authorization.project_id:
                raise ConflictError("design Snapshot and SCC authorization belong to different projects")
            if snapshot["status"] not in {"AUTHORIZED", "EXECUTING", "VERIFIED", "ACCEPTED"}:
                raise ConflictError("Snapshot is not in an executable state")
            project_row = conn.execute(
                "SELECT project_id FROM design_snapshots WHERE snapshot_id=?",
                (snapshot_id,),
            ).fetchone()
            if project_row is None:
                raise NotFoundError("design snapshot not found")
            expected_artifact_ref = f"cayu-evidence:{intent_id}"
            if qcid.get("artifact_ref") != expected_artifact_ref:
                raise ConflictError("QCID assessment does not reference this CAYU dispatch intent")
            authoritative_digest = execution_proof["evidence_digest"].removeprefix("sha256:")
            if qcid.get("artifact_digest") != authoritative_digest:
                raise ConflictError("QCID digest does not match the durable reconciled execution evidence")
            from .quality_director import QualityDirectorStore
            QualityDirectorStore(self.database).require_independent_pass(
                assessment_id=qcid["assessment_id"],
                project_id=project_row["project_id"],
                artifact_ref=expected_artifact_ref,
                artifact_digest=qcid["artifact_digest"],
                verifier_id=qcid_verifier,
            )
            # Reuse an exact prior verification after restart; reject changed evidence.
            evidence_json = _json(evidence)
            prior = conn.execute(
                "SELECT verification_id,snapshot_digest,authorization_id,intent_id,evidence_json,verified_by "
                "FROM design_verifications WHERE snapshot_id=? AND intent_id=?",
                (snapshot_id, intent_id),
            ).fetchone()
            if prior is not None:
                if (prior["snapshot_digest"] != snapshot_digest
                        or prior["authorization_id"] != authorization_id
                        or prior["evidence_json"] != evidence_json
                        or prior["verified_by"] != verifier):
                    raise ConflictError("existing execution verification conflicts with the A12 replay")
                conn.commit()
                return prior["verification_id"]
            if snapshot["status"] == "ACCEPTED":
                raise ConflictError("accepted Snapshot has no matching persisted verification to replay")
            verification_id = new_id("design_verification")
            conn.execute("INSERT INTO design_verifications VALUES(?,?,?,?,?,?,?,?)",
                         (verification_id, snapshot_id, snapshot_digest, authorization_id, intent_id,
                          _json(evidence), _required(verified_by, "verified_by"), utc_now()))
            conn.execute("UPDATE design_snapshots SET status='VERIFIED' WHERE snapshot_id=?", (snapshot_id,))
            conn.commit()
            return verification_id

    def record_specification_verification_receipt(
        self, *, receipt: dict[str, Any], submitted_by: str
    ) -> dict[str, Any]:
        """Persist an immutable, idempotent SCC verification receipt."""
        from .specification_verification_receipt import (
            compute_receipt_digest_sha256, compute_receipt_idempotency_key,
            validate_specification_verification_receipt,
        )
        principal = _required(submitted_by, "submitted_by")
        if not isinstance(receipt, dict):
            raise ValidationError("specification verification receipt must be an object")
        artifact_id = receipt.get("specification_artifact_id")
        if not isinstance(artifact_id, str) or not artifact_id.strip():
            raise ValidationError("specification_artifact_id is required")
        artifact = self.get_artifact(artifact_id=artifact_id.strip())
        try:
            normalized = validate_specification_verification_receipt(receipt, artifact=artifact)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        key = compute_receipt_idempotency_key(normalized)
        receipt_id = "svr_" + key[:32]
        digest = compute_receipt_digest_sha256(normalized, submitted_by=principal)
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute(
                "SELECT receipt_id, receipt_digest_sha256, receipt_json, submitted_by, created_at "
                "FROM specification_verification_receipts WHERE project_id=? AND request_id=? "
                "AND route=? AND specification_artifact_id=? AND verification_plan_digest_sha256=?",
                (normalized["project_id"], normalized["request_id"], normalized["route"],
                 normalized["specification_artifact_id"], normalized["verification_plan_digest_sha256"]),
            ).fetchone()
            if existing is not None:
                if existing["receipt_digest_sha256"] != digest or existing["submitted_by"] != principal:
                    conn.rollback()
                    raise ConflictError("verification receipt idempotency key reused with different content or identity")
                stored = json.loads(existing["receipt_json"])
                conn.commit()
                return {
                    "receipt_id": existing["receipt_id"], "receipt_digest_sha256": existing["receipt_digest_sha256"],
                    "submitted_by": existing["submitted_by"], "created_at": existing["created_at"],
                    "idempotent_replay": True, "receipt": stored,
                }
            created_at = utc_now()
            stored = {
                **normalized, "receipt_id": receipt_id, "submitted_by": principal,
                "created_at": created_at, "receipt_digest_sha256": digest,
            }
            conn.execute(
                "INSERT INTO specification_verification_receipts("
                "receipt_id, project_id, request_id, route, specification_artifact_id, "
                "verification_plan_digest_sha256, receipt_digest_sha256, receipt_json, submitted_by, created_at"
                ") VALUES(?,?,?,?,?,?,?,?,?,?)",
                (receipt_id, normalized["project_id"], normalized["request_id"], normalized["route"],
                 normalized["specification_artifact_id"], normalized["verification_plan_digest_sha256"],
                 digest, _json(stored), principal, created_at),
            )
            conn.commit()
        return {
            "receipt_id": receipt_id, "receipt_digest_sha256": digest, "submitted_by": principal,
            "created_at": created_at, "idempotent_replay": False, "receipt": stored,
        }

    def get_specification_verification_receipt(self, *, receipt_id: str) -> dict[str, Any]:
        """Read back and revalidate one immutable receipt."""
        from .specification_verification_receipt import (
            compute_receipt_digest_sha256, validate_specification_verification_receipt,
        )
        identifier = _required(receipt_id, "receipt_id")
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT receipt_digest_sha256, receipt_json, submitted_by, created_at "
                "FROM specification_verification_receipts WHERE receipt_id=?", (identifier,)
            ).fetchone()
        if row is None:
            raise NotFoundError("specification verification receipt not found")
        stored = json.loads(row["receipt_json"])
        artifact = self.get_artifact(artifact_id=stored.get("specification_artifact_id", ""))
        server_fields = {"receipt_id", "submitted_by", "created_at", "receipt_digest_sha256"}
        body = {key: value for key, value in stored.items() if key not in server_fields}
        try:
            normalized = validate_specification_verification_receipt(body, artifact=artifact)
        except ValueError as exc:
            raise ValidationError("persisted specification verification receipt failed validation") from exc
        digest = compute_receipt_digest_sha256(normalized, submitted_by=row["submitted_by"])
        if digest != row["receipt_digest_sha256"] or stored.get("receipt_digest_sha256") != digest:
            raise ValidationError("persisted specification verification receipt digest mismatch")
        if stored.get("submitted_by") != row["submitted_by"] or stored.get("created_at") != row["created_at"]:
            raise ValidationError("persisted specification verification receipt metadata mismatch")
        return stored

    def get_execution_verification(self, *, verification_id: str) -> dict[str, Any]:
        """Read back one immutable execution verification from canonical SQLite."""
        verification_id = _required(verification_id, "verification_id")
        with closing(self._connect()) as conn:
            row = conn.execute(
                """SELECT verification_id,snapshot_id,snapshot_digest,authorization_id,
                          intent_id,evidence_json,verified_by,created_at
                   FROM design_verifications WHERE verification_id=?""",
                (verification_id,),
            ).fetchone()
        if row is None:
            raise NotFoundError("design execution verification not found")
        try:
            evidence = json.loads(row["evidence_json"])
        except (TypeError, json.JSONDecodeError) as exc:
            raise ConflictError("persisted execution verification evidence is invalid") from exc
        if not isinstance(evidence, dict):
            raise ConflictError("persisted execution verification evidence has invalid shape")
        return {
            "verification_id": row["verification_id"],
            "snapshot_id": row["snapshot_id"],
            "snapshot_digest": row["snapshot_digest"],
            "authorization_id": row["authorization_id"],
            "intent_id": row["intent_id"],
            "evidence": evidence,
            "verified_by": row["verified_by"],
            "created_at": row["created_at"],
        }

    def get_acceptance(self, *, acceptance_id: str) -> dict[str, Any]:
        """Read back one immutable acceptance decision from canonical SQLite."""
        acceptance_id = _required(acceptance_id, "acceptance_id")
        with closing(self._connect()) as conn:
            row = conn.execute(
                """SELECT acceptance_id,snapshot_id,snapshot_digest,result,
                          evidence_json,accepted_by,created_at
                   FROM design_acceptance WHERE acceptance_id=?""",
                (acceptance_id,),
            ).fetchone()
        if row is None:
            raise NotFoundError("design acceptance record not found")
        try:
            evidence = json.loads(row["evidence_json"])
        except (TypeError, json.JSONDecodeError) as exc:
            raise ConflictError("persisted acceptance evidence is invalid") from exc
        if not isinstance(evidence, dict):
            raise ConflictError("persisted acceptance evidence has invalid shape")
        return {
            "acceptance_id": row["acceptance_id"],
            "snapshot_id": row["snapshot_id"],
            "snapshot_digest": row["snapshot_digest"],
            "result": row["result"],
            "evidence": evidence,
            "accepted_by": row["accepted_by"],
            "created_at": row["created_at"],
        }

    def accept(self, *, snapshot_id: str, snapshot_digest: str, result: str,
               evidence: dict, accepted_by: str) -> str:
        if result not in {"ACCEPTED", "REJECTED"}: raise ValidationError("invalid acceptance result")
        snapshot_id = _required(snapshot_id, "snapshot_id")
        snapshot_digest = _required(snapshot_digest, "snapshot_digest")
        if len(snapshot_digest) != 64 or any(c not in "0123456789abcdef" for c in snapshot_digest):
            raise ValidationError("snapshot_digest must be a lowercase SHA-256 hex digest")
        if not isinstance(evidence, dict) or not evidence: raise ValidationError("acceptance evidence is required")
        accepted_by = _required(accepted_by, "accepted_by")
        verification_id = _required(evidence.get("verification_id"), "acceptance evidence verification_id")
        evidence_snapshot_id = _required(evidence.get("snapshot_id"), "acceptance evidence snapshot_id")
        evidence_snapshot_digest = _required(
            evidence.get("snapshot_digest"), "acceptance evidence snapshot_digest"
        )
        evidence_authorization_id = _required(
            evidence.get("authorization_id"), "acceptance evidence authorization_id"
        )
        evidence_intent_id = _required(evidence.get("intent_id"), "acceptance evidence intent_id")
        if evidence_snapshot_id != snapshot_id or evidence_snapshot_digest != snapshot_digest:
            raise ConflictError("acceptance evidence does not bind the exact Snapshot")
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            snapshot = conn.execute("SELECT * FROM design_snapshots WHERE snapshot_id=?", (snapshot_id,)).fetchone()
            if snapshot is None: raise NotFoundError("design snapshot not found")
            if snapshot["digest"] != snapshot_digest: raise ConflictError("acceptance snapshot digest mismatch")
            evidence_json = _json(evidence)
            prior_acceptance = conn.execute(
                """SELECT acceptance_id,snapshot_digest,result,evidence_json,accepted_by
                   FROM design_acceptance
                   WHERE snapshot_id=? ORDER BY created_at DESC,rowid DESC LIMIT 1""",
                (snapshot_id,),
            ).fetchone()
            if prior_acceptance is not None:
                same_decision = (
                    prior_acceptance["snapshot_digest"] == snapshot_digest
                    and prior_acceptance["result"] == result
                    and prior_acceptance["evidence_json"] == evidence_json
                    and prior_acceptance["accepted_by"] == accepted_by
                )
                if same_decision:
                    conn.commit()
                    return prior_acceptance["acceptance_id"]
                raise ConflictError(
                    f"Snapshot already has a terminal acceptance decision: {prior_acceptance['result']}"
                )
            if snapshot["status"] != "VERIFIED":
                raise ConflictError("snapshot requires verified successful CAYU execution before acceptance")
            latest_verification = conn.execute(
                """SELECT verification_id,snapshot_digest,authorization_id,intent_id,verified_by
                   FROM design_verifications WHERE snapshot_id=? AND verification_id=?""",
                (snapshot_id, verification_id),
            ).fetchone()
            if latest_verification is None:
                raise ConflictError("acceptance evidence does not reference a persisted Snapshot verification")
            if (latest_verification["snapshot_digest"] != snapshot_digest
                    or latest_verification["authorization_id"] != evidence_authorization_id
                    or latest_verification["intent_id"] != evidence_intent_id):
                raise ConflictError("acceptance evidence does not match the persisted execution verification")
            if latest_verification["verified_by"] == accepted_by:
                raise ConflictError("Acceptance principal must differ from the execution verifier")
            acceptance_id = new_id("design_acceptance")
            conn.execute("INSERT INTO design_acceptance VALUES(?,?,?,?,?,?,?)",
                         (acceptance_id, snapshot_id, snapshot_digest, result, evidence_json,
                          accepted_by, utc_now()))
            conn.execute("UPDATE design_snapshots SET status=? WHERE snapshot_id=?",
                         ("ACCEPTED" if result == "ACCEPTED" else "VERIFIED", snapshot_id))
            conn.commit()
            return acceptance_id
