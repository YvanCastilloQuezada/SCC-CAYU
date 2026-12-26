"""Structured technical specification and pre-approval review for OPC agents.

This module designs and reviews agent roles. It does not authenticate reviewers,
approve agents under SCC governance, grant tools, or activate runtime identities.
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
from typing import Iterable


class AgentSpecificationError(ValueError):
    pass


def _required(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AgentSpecificationError(f"{field} must be non-empty")
    return value.strip()


def _tuple(values: Iterable[str], field: str, *, required: bool = True) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise AgentSpecificationError(f"{field} must be a collection")
    result = tuple(_required(value, field) for value in values)
    if len(result) != len(set(result)):
        raise AgentSpecificationError(f"{field} must not contain duplicates")
    if required and not result:
        raise AgentSpecificationError(f"{field} must not be empty")
    return result


def _sha(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class KnowledgeSource:
    title: str
    source_type: str
    jurisdiction: str
    version: str
    publication_date: str
    provenance: str
    verification_status: str
    applicability: str

    def __post_init__(self):
        for field in ("title", "source_type", "jurisdiction", "version",
                      "publication_date", "provenance", "verification_status", "applicability"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        if self.verification_status not in {"VERIFIED", "UNVERIFIED", "EXPIRED", "DISPUTED"}:
            raise AgentSpecificationError("invalid knowledge source verification_status")


@dataclass(frozen=True)
class KnowledgeRequirement:
    domain: str
    required_depth: str
    competency_outcome: str
    sources: tuple[KnowledgeSource, ...]

    def __post_init__(self):
        for field in ("domain", "required_depth", "competency_outcome"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        if self.required_depth not in {"AWARENESS", "WORKING", "ADVANCED", "EXPERT"}:
            raise AgentSpecificationError("invalid knowledge required_depth")
        if not self.sources:
            raise AgentSpecificationError("each knowledge domain requires at least one source")


@dataclass(frozen=True)
class MethodRequirement:
    name: str
    purpose: str
    procedure: tuple[str, ...]
    expected_evidence: str

    def __post_init__(self):
        for field in ("name", "purpose", "expected_evidence"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        object.__setattr__(self, "procedure", _tuple(self.procedure, "procedure"))


@dataclass(frozen=True)
class ToolRequirement:
    name: str
    purpose: str
    required_operations: tuple[str, ...]
    data_scope: str
    alternative: str

    def __post_init__(self):
        for field in ("name", "purpose", "data_scope", "alternative"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        object.__setattr__(self, "required_operations",
                           _tuple(self.required_operations, "required_operations"))


@dataclass(frozen=True)
class IntegrationRequirement:
    system: str
    interaction_purpose: str
    direction: str
    interface_contract: str
    failure_behavior: str

    def __post_init__(self):
        for field in ("system", "interaction_purpose", "direction",
                      "interface_contract", "failure_behavior"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        if self.direction not in {"INPUT", "OUTPUT", "BIDIRECTIONAL"}:
            raise AgentSpecificationError("invalid integration direction")


@dataclass(frozen=True)
class DataContract:
    name: str
    description: str
    schema_ref: str
    validation_rules: tuple[str, ...]
    sensitivity: str

    def __post_init__(self):
        for field in ("name", "description", "schema_ref", "sensitivity"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        object.__setattr__(self, "validation_rules",
                           _tuple(self.validation_rules, "validation_rules"))


@dataclass(frozen=True)
class QualityMetric:
    name: str
    definition: str
    target: str
    measurement_method: str
    evaluation_window: str

    def __post_init__(self):
        for field in ("name", "definition", "target", "measurement_method", "evaluation_window"):
            object.__setattr__(self, field, _required(getattr(self, field), field))


@dataclass(frozen=True)
class AgentTestCase:
    test_id: str
    scenario: str
    input_fixture_ref: str
    expected_behavior: str
    pass_criteria: str
    risk_class: str

    def __post_init__(self):
        for field in ("test_id", "scenario", "input_fixture_ref",
                      "expected_behavior", "pass_criteria", "risk_class"):
            object.__setattr__(self, field, _required(getattr(self, field), field))


@dataclass(frozen=True)
class AgentTechnicalSpecification:
    agent_id: str
    agent_version: str
    project_id: str
    intake_id: str
    agent_definition_digest: str
    professional_identity: str
    discipline: str
    specialization: str
    purpose: str
    scope: str
    knowledge: tuple[KnowledgeRequirement, ...]
    methods: tuple[MethodRequirement, ...]
    tools: tuple[ToolRequirement, ...]
    integrations: tuple[IntegrationRequirement, ...]
    inputs: tuple[DataContract, ...]
    outputs: tuple[DataContract, ...]
    responsibilities: tuple[str, ...]
    exclusions: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    quality_metrics: tuple[QualityMetric, ...]
    dependencies: tuple[str, ...]
    responsibility_boundaries: tuple[str, ...]
    competence_tests: tuple[AgentTestCase, ...]
    version: str = "1.0.0"

    def __post_init__(self):
        for field in ("agent_id", "agent_version", "project_id", "intake_id",
                      "agent_definition_digest", "professional_identity", "discipline", "specialization",
                      "purpose", "scope", "version"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        if not re.fullmatch(r"opc\.specialist\.[a-z0-9]+(?:[._-][a-z0-9]+)*", self.agent_id):
            raise AgentSpecificationError("agent_id must use opc.specialist.<slug>")
        if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", self.agent_version):
            raise AgentSpecificationError("agent_version must use canonical MAJOR.MINOR.PATCH")
        if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", self.version):
            raise AgentSpecificationError("specification version must use canonical MAJOR.MINOR.PATCH")
        for field in ("knowledge", "methods", "tools", "integrations", "inputs", "outputs",
                      "quality_metrics", "competence_tests"):
            values = tuple(getattr(self, field))
            if not values:
                raise AgentSpecificationError(f"{field} must not be empty")
            object.__setattr__(self, field, values)
        for field in ("responsibilities", "exclusions", "acceptance_criteria",
                      "responsibility_boundaries"):
            object.__setattr__(self, field, _tuple(getattr(self, field), field))
        object.__setattr__(self, "dependencies", _tuple(self.dependencies, "dependencies", required=False))
        if not any(metric.name for metric in self.quality_metrics):
            raise AgentSpecificationError("at least one measurable quality metric is required")
        test_ids = [test.test_id for test in self.competence_tests]
        if len(test_ids) != len(set(test_ids)):
            raise AgentSpecificationError("competence test IDs must be unique")

    def canonical_payload(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class SpecificationRecord:
    specification: AgentTechnicalSpecification
    status: str
    digest: str
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class SpecificationReview:
    review_id: str
    agent_id: str
    agent_version: str
    specification_version: str
    decision: str
    reviewer: str
    findings: tuple[str, ...]
    required_changes: tuple[str, ...]
    reviewed_at: str
    reviewed_digest: str


def _restore_spec(payload: dict) -> AgentTechnicalSpecification:
    data = dict(payload)
    data["knowledge"] = tuple(KnowledgeRequirement(
        item["domain"], item["required_depth"], item["competency_outcome"],
        tuple(KnowledgeSource(**source) for source in item["sources"])
    ) for item in data["knowledge"])
    data["methods"] = tuple(MethodRequirement(**{**item, "procedure": tuple(item["procedure"])})
                            for item in data["methods"])
    data["tools"] = tuple(ToolRequirement(**{**item, "required_operations": tuple(item["required_operations"])})
                          for item in data["tools"])
    data["integrations"] = tuple(IntegrationRequirement(**item) for item in data["integrations"])
    data["inputs"] = tuple(DataContract(**{**item, "validation_rules": tuple(item["validation_rules"])})
                           for item in data["inputs"])
    data["outputs"] = tuple(DataContract(**{**item, "validation_rules": tuple(item["validation_rules"])})
                            for item in data["outputs"])
    data["quality_metrics"] = tuple(QualityMetric(**item) for item in data["quality_metrics"])
    data["competence_tests"] = tuple(AgentTestCase(**item) for item in data["competence_tests"])
    for field in ("responsibilities", "exclusions", "acceptance_criteria",
                  "dependencies", "responsibility_boundaries"):
        data[field] = tuple(data[field])
    return AgentTechnicalSpecification(**data)


class AgentSpecificationDesigner:
    """Builds a validated technical specification from an agent definition and intake."""

    def design(self, definition, intake, *, knowledge, methods, tools, integrations,
               inputs, outputs, quality_metrics, competence_tests,
               dependencies=(), responsibility_boundaries=(), scope=None):
        if definition.project_id != intake.project_id:
            raise AgentSpecificationError("definition and intake project mismatch")
        if definition.requested_by != intake.requested_by:
            raise AgentSpecificationError("definition and intake requester mismatch")
        if definition.request_origin != intake.request_origin:
            raise AgentSpecificationError("definition and intake origin mismatch")
        return AgentTechnicalSpecification(
            agent_id=definition.agent_id, agent_version=definition.version,
            project_id=definition.project_id, intake_id=intake.intake_id,
            agent_definition_digest=_sha(definition.canonical_payload()),
            professional_identity=definition.name, discipline=definition.discipline,
            specialization=definition.specialization, purpose=definition.purpose,
            scope=scope or "Project-scoped responsibilities defined by this specification.",
            knowledge=tuple(knowledge), methods=tuple(methods), tools=tuple(tools),
            integrations=tuple(integrations), inputs=tuple(inputs), outputs=tuple(outputs),
            responsibilities=tuple(definition.responsibilities),
            exclusions=tuple(definition.exclusions),
            acceptance_criteria=tuple(definition.acceptance_criteria),
            quality_metrics=tuple(quality_metrics), dependencies=tuple(dependencies),
            responsibility_boundaries=tuple(responsibility_boundaries),
            competence_tests=tuple(competence_tests),
        )


class SQLiteAgentSpecificationStore:
    """Immutable specification versions with append-only technical review events."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS agent_specifications (
                    agent_id TEXT NOT NULL, agent_version TEXT NOT NULL,
                    specification_version TEXT NOT NULL, project_id TEXT NOT NULL,
                    intake_id TEXT NOT NULL, payload_json TEXT NOT NULL,
                    digest TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN
                      ('DRAFT','REVISION_REQUIRED','TECHNICALLY_READY')),
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                    PRIMARY KEY(agent_id,agent_version,specification_version)
                );
                CREATE TABLE IF NOT EXISTS agent_specification_reviews (
                    review_id TEXT PRIMARY KEY, agent_id TEXT NOT NULL,
                    agent_version TEXT NOT NULL, specification_version TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN ('ACCEPT','REVISION_REQUIRED')),
                    reviewer TEXT NOT NULL, findings_json TEXT NOT NULL,
                    required_changes_json TEXT NOT NULL, reviewed_at TEXT NOT NULL,
                    reviewed_digest TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS agent_specifications_no_delete
                BEFORE DELETE ON agent_specifications BEGIN
                    SELECT RAISE(ABORT,'specification versions are immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS agent_specification_reviews_no_update
                BEFORE UPDATE ON agent_specification_reviews BEGIN
                    SELECT RAISE(ABORT,'specification reviews are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS agent_specification_reviews_no_delete
                BEFORE DELETE ON agent_specification_reviews BEGIN
                    SELECT RAISE(ABORT,'specification reviews are append-only');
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

    def save(self, specification: AgentTechnicalSpecification) -> SpecificationRecord:
        payload = specification.canonical_payload()
        digest = _sha(payload)
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            row = db.execute(
                """SELECT digest FROM agent_specifications WHERE agent_id=?
                AND agent_version=? AND specification_version=?""",
                (specification.agent_id, specification.agent_version, specification.version),
            ).fetchone()
            if row:
                if row["digest"] == digest:
                    return self.get(specification.agent_id, specification.agent_version, specification.version)
                raise AgentSpecificationError("specification version already exists with different content")
            if specification.version != "1.0.0":
                previous = db.execute(
                    """SELECT specification_version FROM agent_specifications
                    WHERE agent_id=? AND agent_version=?""",
                    (specification.agent_id, specification.agent_version),
                ).fetchall()
                versions = [tuple(int(part) for part in item["specification_version"].split("."))
                            for item in previous]
                candidate = tuple(int(part) for part in specification.version.split("."))
                if not versions or candidate <= max(versions):
                    raise AgentSpecificationError("revision must increase from an existing specification")
            db.execute(
                """INSERT INTO agent_specifications VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (specification.agent_id, specification.agent_version, specification.version,
                 specification.project_id, specification.intake_id,
                 json.dumps(payload, ensure_ascii=False, sort_keys=True), digest,
                 "DRAFT", now, now),
            )
        return self.get(specification.agent_id, specification.agent_version, specification.version)

    def get(self, agent_id: str, agent_version: str, specification_version: str) -> SpecificationRecord:
        with self._connect() as db:
            row = db.execute(
                """SELECT * FROM agent_specifications WHERE agent_id=? AND agent_version=?
                AND specification_version=?""",
                (agent_id, agent_version, specification_version),
            ).fetchone()
        if row is None:
            raise AgentSpecificationError("specification not found")
        specification = _restore_spec(json.loads(row["payload_json"]))
        if _sha(specification.canonical_payload()) != row["digest"]:
            raise AgentSpecificationError("specification digest mismatch")
        return SpecificationRecord(specification, row["status"], row["digest"],
                                   row["created_at"], row["updated_at"])

    def review(self, agent_id: str, agent_version: str, specification_version: str, *,
               reviewer: str, decision: str, findings=(), required_changes=()) -> SpecificationReview:
        reviewer = _required(reviewer, "reviewer")
        if decision not in {"ACCEPT", "REVISION_REQUIRED"}:
            raise AgentSpecificationError("decision must be ACCEPT or REVISION_REQUIRED")
        findings = _tuple(findings, "findings", required=False)
        required_changes = _tuple(required_changes, "required_changes", required=False)
        if decision == "REVISION_REQUIRED" and not required_changes:
            raise AgentSpecificationError("revision review must state required_changes")
        if decision == "ACCEPT" and required_changes:
            raise AgentSpecificationError("accepted review cannot contain required_changes")
        record = self.get(agent_id, agent_version, specification_version)
        if record.status != "DRAFT":
            raise AgentSpecificationError("specification was already reviewed; only DRAFT specifications can be reviewed, create a new version after revision")
        now = datetime.now(timezone.utc).isoformat()
        review_id = "asr-" + hashlib.sha256(
            f"{agent_id}|{agent_version}|{specification_version}|{reviewer}|{now}".encode()
        ).hexdigest()[:20]
        new_status = "TECHNICALLY_READY" if decision == "ACCEPT" else "REVISION_REQUIRED"
        with self._connect() as db:
            changed = db.execute(
                """UPDATE agent_specifications SET status=?,updated_at=?
                WHERE agent_id=? AND agent_version=? AND specification_version=? AND status='DRAFT'""",
                (new_status, now, agent_id, agent_version, specification_version),
            ).rowcount
            if changed != 1:
                raise AgentSpecificationError("specification review state changed concurrently")
            db.execute(
                """INSERT INTO agent_specification_reviews VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (review_id, agent_id, agent_version, specification_version, decision,
                 reviewer, json.dumps(findings, ensure_ascii=False),
                 json.dumps(required_changes, ensure_ascii=False), now, record.digest),
            )
        return SpecificationReview(review_id, agent_id, agent_version, specification_version,
                                    decision, reviewer, findings, required_changes, now, record.digest)

    def reviews(self, agent_id: str, agent_version: str, specification_version: str):
        with self._connect() as db:
            rows = db.execute(
                """SELECT * FROM agent_specification_reviews WHERE agent_id=?
                AND agent_version=? AND specification_version=? ORDER BY reviewed_at,review_id""",
                (agent_id, agent_version, specification_version),
            ).fetchall()
        return tuple(SpecificationReview(
            row["review_id"], row["agent_id"], row["agent_version"],
            row["specification_version"], row["decision"], row["reviewer"],
            tuple(json.loads(row["findings_json"])),
            tuple(json.loads(row["required_changes_json"])),
            row["reviewed_at"], row["reviewed_digest"],
        ) for row in rows)


class AgentProposalWorkflow:
    """Canonical path: technical design -> review -> PROPOSED definition record."""

    def __init__(self, intake_store, definition_factory, specification_store):
        self.intakes = intake_store
        self.factory = definition_factory
        self.specifications = specification_store
        self.designer = AgentSpecificationDesigner()

    def draft(self, intake_id: str, definition, **specification_inputs) -> SpecificationRecord:
        intake_record = self.intakes.get(intake_id)
        if intake_record.status != "READY_FOR_DESIGN":
            raise AgentSpecificationError("intake must be READY_FOR_DESIGN")
        if definition.agent_id in getattr(self.factory, "known_agent_ids", set()):
            raise AgentSpecificationError("base catalog roles cannot be re-created as specialists")
        spec = self.designer.design(definition, intake_record.intake, **specification_inputs)
        return self.specifications.save(spec)

    def review(self, agent_id: str, agent_version: str, specification_version: str, **review):
        return self.specifications.review(agent_id, agent_version, specification_version, **review)

    def submit(self, definition, specification_version: str):
        record = self.specifications.get(definition.agent_id, definition.version, specification_version)
        if record.status != "TECHNICALLY_READY":
            raise AgentSpecificationError("technical specification must be reviewed ACCEPT before proposal")
        if record.specification.agent_definition_digest != _sha(definition.canonical_payload()):
            raise AgentSpecificationError("definition changed after technical specification review")
        if record.specification.project_id != definition.project_id:
            raise AgentSpecificationError("definition project does not match reviewed specification")
        proposed = self.factory.create_specialist(definition)
        self.intakes.link_definition(record.specification.intake_id, proposed)
        return proposed
