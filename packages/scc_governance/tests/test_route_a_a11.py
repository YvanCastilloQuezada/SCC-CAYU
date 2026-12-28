from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from scc_core.execution_governance import ExecutionGovernanceStore, opportunity_request_digest
from scc_core.design_standard import DesignStandardStore
from scc_core.planning import PlannedTask
from scc_core.project_access import ProjectAccessStore
from scc_core.project_context_snapshot import ProjectContextSnapshotBuilder, verify_snapshot_digest
from scc_core.project_context_snapshot_store import ProjectContextSnapshotStore
from scc_core.project_director import ProjectDirectorStore
from scc_core.project_memory import ProjectMemoryStore
from scc_core.project_memory_candidates import ProjectMemoryCandidateStore
from scc_core.project_memory_sources import ProjectMemorySourceStore
from scc_core.route_a_a11 import RouteAA11Error, authorize_route_a_execution
from scc_core.route_a_ledger import ROUTE_A_PHASE_IDS, RouteALedgerError, SQLiteRouteALedger
from scc_core.store import SQLiteStore

# Ruta real dentro del repo. No usar /tmp ni tmp_path.
REAL_DB = Path(__file__).resolve().parents[1] / "data" / "route_a_a11_test.sqlite3"


def _clean():
    REAL_DB.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("", "-shm", "-wal"):
        candidate = Path(str(REAL_DB) + suffix)
        if candidate.exists():
            candidate.unlink()


@pytest.fixture(autouse=True)
def _real_db():
    _clean()
    yield
    _clean()


def _build_snapshot(database: str):
    core = SQLiteStore(database)
    project = core.create_project("Route A A8 fixture")
    task = core.create_task(project.project_id, "Evaluate opportunity")
    access = ProjectAccessStore(database)
    access.grant_access(
        project_id=project.project_id, principal_id="scc-owner",
        role="OWNER", granted_by="scc-owner",
    )
    director = ProjectDirectorStore(database)
    objective = director.create_objective(project.project_id, "A11 opportunity objective")
    plan = director.create_plan_revision(objective.objective_id, [PlannedTask(task.task_id)])
    plan = director.publish_plan_revision(plan.plan_id)
    # The ProjectContextSnapshotBuilder requires a fully formed baseline:
    # at least one accepted memory candidate and one prompt work package
    # candidate with its source. Build them with the real stores.
    ProjectMemoryStore(database)
    sources = ProjectMemorySourceStore(database)
    candidates = ProjectMemoryCandidateStore(database)
    fact_source = sources.register_source(
        project_id=project.project_id, source_type="DOCUMENT",
        source_ref="route-a-a11/approved-brief.md", title="Approved A8 brief",
        content_digest="a" * 64, media_type="text/markdown",
    )
    prompt_source = sources.register_source(
        project_id=project.project_id, source_type="DOCUMENT",
        source_ref="route-a-a11/prompt-package.md", title="A8 prompt package",
        content_digest="b" * 64, media_type="text/markdown",
    )
    fact = candidates.propose(
        project_id=project.project_id, source_id=fact_source.source_id,
        category="FACT", content="A11 requires an accepted fact candidate.",
    )
    candidates.accept(
        project_id=project.project_id, candidate_id=fact.candidate_id,
        review_note="Accepted deterministic A11 fact.",
    )
    prompt = candidates.propose(
        project_id=project.project_id, source_id=prompt_source.source_id,
        category="DECISION", content="Authorize the exact Snapshot for governed execution.",
    )
    candidates.accept(
        project_id=project.project_id, candidate_id=prompt.candidate_id,
        review_note="Accepted deterministic A11 prompt.",
    )
    baseline = director.create_baseline_revision(
        project_id=project.project_id,
        content={
            "route": "A",
            "stage_id": "a11-execution-authorization",
            "goal": "Authorize the exact Snapshot for governed execution.",
            "requirements": ["Exact Snapshot"],
            "constraints": ["No external side effects"],
            "assumptions": [],
            "unknowns": [],
            "risks": [],
            "dependencies": ["Approved A11 brief"],
            "scope": {"included_paths": ["calculator"], "excluded_paths": [], "side_effects": [], "stop_conditions": []},
            "agent_role_requirements": ["strategic"],
            "accepted_memory_candidate_ids": [fact.candidate_id],
            "prompt_work_package_candidate_id": prompt.candidate_id,
            "prompt_work_package_source_id": prompt_source.source_id,
            "prompt_work_package_ref": prompt_source.source_ref,
            "prompt_work_package_digest": prompt_source.content_digest,
            "acceptance_criteria": ["SCC verifies terminal evidence"],
            "required_evidence": ["CAYU durable receipt"],
            "review_roles": ["project-owner"],
            "budget": {
                "max_tokens": 100000,
                "max_cost_microunits": 1000000,
                "deadline": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            },
            "policy_version": "scc-route-a-a11-v1",
        },
        created_by="scc-owner",
    )
    director.approve_baseline_revision(
        project_id=project.project_id, baseline_id=baseline.baseline_id,
        approved_by="scc-owner",
    )
    snapshot = ProjectContextSnapshotBuilder(database).build(
        project_id=project.project_id,
        objective_id=objective.objective_id,
        plan_id=plan.plan_id,
        task_id=task.task_id,
        principal_id="scc-owner",
        action="opportunity.evaluate",
        idempotency_key=f"route-a-a11-{project.project_id}",
        baseline_id=baseline.baseline_id,
        request_id="route-a-a11-request-001",
        idea="Authorize the exact Snapshot for Route A execution.",
    )
    persisted = ProjectContextSnapshotStore(database).save(snapshot)
    assert verify_snapshot_digest(persisted)
    return {
        "project": project,
        "task": task,
        "objective": objective,
        "plan": plan,
        "baseline": baseline,
        "snapshot": persisted,
    }


def _accept_phases(database: str, *, project_id: str, request_id: str, phases: tuple[str, ...]):
    import hashlib
    import json
    import sqlite3
    DesignStandardStore(database)
    ledger = SQLiteRouteALedger(database)
    with sqlite3.connect(database) as conn:
        for phase in phases:
            if phase == "A8":
                continue
            index = int(phase[1:]) - 1
            if index == 7:
                evidence = {
                    "threat_model": "validated threat model",
                    "integration_contracts": ["contract:v1"],
                    "test_strategy": "unit integration recovery",
                    "data_classification": "internal",
                    "security_controls": ["least-privilege"],
                    "privacy_assessment": "completed",
                    "failure_modes": ["runtime outage"],
                    "observability": "logs metrics traces",
                    "evidence_refs": ["test:A8"],
                }
            elif index == 8:
                review_id = f"review-{project_id}"
                conn.execute(
                    "INSERT INTO design_reviews "
                    "(review_id,project_id,route,decision,reviewer_id,artifact_manifest_digest,findings_json,conditions_json,created_at) "
                    "VALUES(?,?,'A','APPROVED','independent-reviewer',?,'[]','[]','2026-12-27T00:00:00+00:00')",
                    (review_id, project_id, "c" * 64),
                )
                evidence = {"review_id": review_id, "evidence_refs": ["test:A9"]}
            elif index == 9:
                evidence = {
                    "technical_specification": "baseline spec",
                    "evidence_refs": ["test:A10"],
                    "request_id": request_id,
                }
                evidence_json = json.dumps(evidence, ensure_ascii=False, sort_keys=True,
                                           separators=(",", ":"), allow_nan=False)
                evidence_digest = hashlib.sha256(evidence_json.encode("utf-8")).hexdigest()
                manifest = {
                    "route": "A",
                    "phases": {"9": "READY"},
                    "phase_evidence": {
                        "9": {
                            "status": "READY",
                            "evidence_digest": evidence_digest,
                            "evidence": evidence,
                            "recorded_by": "scc-evidence",
                        }
                    },
                    "artifacts": {},
                    "controls": {},
                    "review_id": "review-" + project_id,
                    "review_manifest_digest": "c" * 64,
                }
                manifest_json = json.dumps(manifest, ensure_ascii=False, sort_keys=True,
                                           separators=(",", ":"), allow_nan=False)
                snapshot_digest = hashlib.sha256(manifest_json.encode("utf-8")).hexdigest()
                conn.execute(
                    "INSERT INTO design_snapshots "
                    "(snapshot_id,project_id,route,revision,digest,manifest_json,status,created_by,created_at) "
                    "VALUES(?,?,'A',1,?,?,'FROZEN','scc','2026-12-27T00:00:00+00:00')",
                    (f"design-snapshot-{project_id}", project_id, snapshot_digest, manifest_json),
                )
            elif index == 5:
                evidence = {
                    "decision_ref": f"decision:{project_id}:{request_id}",
                    "decision": "GO",
                    "rationale": "investment case supported",
                    "decision_criteria": ["value", "risk"],
                    "rejected_options": ["alternative-b"],
                    "conditions": [],
                    "decision_owner": "investment-committee",
                    "evidence_refs": ["test:A5"],
                }
            else:
                evidence = {"fixture_phase": phase, "evidence_refs": [f"test:{phase}"]}
            evidence["request_id"] = request_id
            canonical = json.dumps(evidence, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
            digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            if index == 5:
                conn.executescript("""
                    CREATE TABLE IF NOT EXISTS governance_decisions (
                        decision_id TEXT PRIMARY KEY, idempotency_key TEXT, project_id TEXT,
                        request_id TEXT, route TEXT, stage INTEGER, dossier_digest_sha256 TEXT,
                        decision TEXT, rationale TEXT, actor_id TEXT, actor_type TEXT,
                        created_at TEXT, phase_id TEXT, sequence_id TEXT, digest_version INTEGER,
                        record_digest_sha256 TEXT
                    );
                    CREATE TABLE IF NOT EXISTS lifecycle_transitions (
                        transition_id TEXT PRIMARY KEY, idempotency_key TEXT, decision_id TEXT,
                        project_id TEXT, request_id TEXT, route TEXT, stage INTEGER,
                        dossier_digest_sha256 TEXT, approval_record_digest_sha256 TEXT,
                        actor_id TEXT, created_at TEXT, phase_id TEXT, sequence_id TEXT,
                        digest_version INTEGER, transition_digest_sha256 TEXT
                    );
                """)
                decision_body = {
                    "decision_id": evidence["decision_ref"],
                    "idempotency_key": f"decision-key:{project_id}:{request_id}",
                    "project_id": project_id, "request_id": request_id,
                    "route": "A", "stage": 6, "dossier_digest_sha256": digest,
                    "decision": "APPROVED", "rationale": "human SCC investment approval",
                    "actor_id": "scc", "actor_type": "HUMAN",
                    "created_at": "2026-12-27T00:01:00+00:00",
                    "phase_id": "route_a.canonical.a6.v1",
                    "sequence_id": "route_a.canonical.v1", "digest_version": 2,
                }
                decision_digest = hashlib.sha256(json.dumps(
                    decision_body, ensure_ascii=False, sort_keys=True,
                    separators=(",", ":"), allow_nan=False,
                ).encode("utf-8")).hexdigest()
                conn.execute(
                    "INSERT INTO governance_decisions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (*decision_body.values(), decision_digest),
                )
                transition_body = {
                    "transition_id": f"transition:{project_id}:{request_id}",
                    "idempotency_key": f"transition-key:{project_id}:{request_id}",
                    "decision_id": evidence["decision_ref"], "project_id": project_id,
                    "request_id": request_id, "route": "A", "stage": 6,
                    "dossier_digest_sha256": digest,
                    "approval_record_digest_sha256": decision_digest,
                    "actor_id": "scc", "created_at": "2026-12-27T00:02:00+00:00",
                    "phase_id": "route_a.canonical.a6.v1",
                    "sequence_id": "route_a.canonical.v1", "digest_version": 2,
                }
                transition_digest = hashlib.sha256(json.dumps(
                    transition_body, ensure_ascii=False, sort_keys=True,
                    separators=(",", ":"), allow_nan=False,
                ).encode("utf-8")).hexdigest()
                conn.execute(
                    "INSERT INTO lifecycle_transitions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (*transition_body.values(), transition_digest),
                )
            conn.execute(
                "INSERT INTO design_phase_evidence "
                "(evidence_id,project_id,route,phase,status,evidence_json,evidence_digest,recorded_by,created_at) "
                "VALUES(?,?, 'A', ?, 'READY', ?, ?, 'scc-evidence', '2026-12-27T00:00:00+00:00')",
                (f"fixture-{project_id}-{phase}", project_id, index, canonical, digest),
            )
            conn.commit()
            ledger.accept_design_phase(
                project_id=project_id, request_id=request_id, phase_id=phase,
                digest_sha256=digest, decided_by="scc",
            )

def test_a8_authorization_requires_a1_to_a7_accepted():
    database = str(REAL_DB)
    ctx = _build_snapshot(database)
    with pytest.raises(RouteALedgerError, match="missing: A1"):
        authorize_route_a_execution(
            database=database,
            project_id=ctx["project"].project_id,
            request_id="route-a-a11-request-001",
            snapshot_id=ctx["snapshot"]["snapshot_id"],
            plan_id=ctx["plan"].plan_id,
            task_id=ctx["task"].task_id,
            principal_id="scc-owner",
            idea="Authorize the exact Snapshot for Route A execution.",
            policy_version="scc-route-a-a11-v1",
            max_tokens=100000,
            max_cost_microunits=1000000,
            allowed_actions=("opportunity.evaluate",),
            allowed_motor_ids=("cayu",),
            authorization_idempotency_key="route-a-a11-auth-001",
        )


def test_a8_authorization_succeeds_with_a1_to_a7_accepted():
    database = str(REAL_DB)
    ctx = _build_snapshot(database)
    _accept_phases(database, project_id=ctx["project"].project_id, request_id="route-a-a11-request-001", phases=ROUTE_A_PHASE_IDS[:7])
    auth = authorize_route_a_execution(
        database=database,
        project_id=ctx["project"].project_id,
        request_id="route-a-a11-request-001",
        snapshot_id=ctx["snapshot"]["snapshot_id"],
        plan_id=ctx["plan"].plan_id,
        task_id=ctx["task"].task_id,
        principal_id="scc-owner",
        idea="Authorize the exact Snapshot for Route A execution.",
        policy_version="scc-route-a-a11-v1",
        max_tokens=100000,
        max_cost_microunits=1000000,
        allowed_actions=("opportunity.evaluate",),
        allowed_motor_ids=("cayu",),
        authorization_idempotency_key="route-a-a11-auth-002",
    )
    assert auth.decision == "ALLOW"
    assert auth.snapshot_id == ctx["snapshot"]["snapshot_id"]
    assert auth.snapshot_digest_sha256 == ctx["snapshot"]["snapshot_digest"].removeprefix("sha256:")
    assert auth.project_id == ctx["project"].project_id
    assert auth.task_id == ctx["task"].task_id
    assert auth.request_digest
    accepted_a8 = SQLiteRouteALedger(database).get(
        project_id=ctx["project"].project_id,
        request_id="route-a-a11-request-001", phase_id="A8",
    )
    assert accepted_a8 is not None and accepted_a8.state == "ACCEPTED"
    assert accepted_a8.decided_by == "scc-owner"
    projection = DesignStandardStore(database).get_snapshot(
        snapshot_id=ctx["snapshot"]["snapshot_id"],
        project_id=ctx["project"].project_id,
    )
    assert projection.digest == auth.snapshot_digest_sha256
    assert projection.status == "AUTHORIZED"
    replay = authorize_route_a_execution(
        database=database,
        project_id=ctx["project"].project_id,
        request_id="route-a-a11-request-001",
        snapshot_id=ctx["snapshot"]["snapshot_id"],
        plan_id=ctx["plan"].plan_id,
        task_id=ctx["task"].task_id,
        principal_id="scc-owner",
        idea="Authorize the exact Snapshot for Route A execution.",
        policy_version="scc-route-a-a11-v1",
        max_tokens=100000,
        max_cost_microunits=1000000,
        allowed_actions=("opportunity.evaluate",),
        allowed_motor_ids=("cayu",),
        authorization_idempotency_key="route-a-a11-auth-002",
    )
    assert replay.authorization_id == auth.authorization_id
    import sqlite3
    with sqlite3.connect(database) as conn:
        authorization_count = conn.execute(
            "SELECT COUNT(*) FROM execution_authorizations WHERE project_id=? AND snapshot_id=?",
            (ctx["project"].project_id, ctx["snapshot"]["snapshot_id"]),
        ).fetchone()[0]
    assert authorization_count == 1


def test_a8_authorization_rejects_missing_snapshot():
    database = str(REAL_DB)
    ctx = _build_snapshot(database)
    _accept_phases(database, project_id=ctx["project"].project_id, request_id="nonexistent-request-xyz", phases=ROUTE_A_PHASE_IDS[:7])
    with pytest.raises(RouteAA11Error, match="No persisted Snapshot"):
        authorize_route_a_execution(
            database=database,
            project_id=ctx["project"].project_id,
            request_id="nonexistent-request-xyz",
            snapshot_id="pcs_does_not_exist",
            plan_id=ctx["plan"].plan_id,
            task_id=ctx["task"].task_id,
            principal_id="scc-owner",
            idea="Authorize the exact Snapshot for Route A execution.",
            policy_version="scc-route-a-a11-v1",
            max_tokens=100000,
            max_cost_microunits=1000000,
            allowed_actions=("opportunity.evaluate",),
            allowed_motor_ids=("cayu",),
            authorization_idempotency_key="route-a-a11-auth-003",
        )
