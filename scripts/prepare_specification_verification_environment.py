#!/usr/bin/env python3
"""Prepare the operational SCC environment for specification verification.

Creates a persistent SCC SQLite database with a real validation project,
snapshot, authorization, intent, and Route A ledger A1-A10 accepted, plus a
derived SpecificationTestCase for the verification worker.

This script does NOT use tmp_path, mocks, or in-memory stores. It writes to
the path given by SCC_DATABASE_PATH (or the default scc-app/data/scc.sqlite3).
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages" / "scc_governance" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages" / "opc_agents" / "src"))

from scc_core.execution_governance import ExecutionGovernanceStore, opportunity_request_digest
from scc_core.planning import PlannedTask
from scc_core.project_access import ProjectAccessStore
from scc_core.project_context_snapshot import ProjectContextSnapshotBuilder, verify_snapshot_digest
from scc_core.project_context_snapshot_store import ProjectContextSnapshotStore
from scc_core.project_director import ProjectDirectorStore
from scc_core.project_memory import ProjectMemoryStore
from scc_core.project_memory_candidates import ProjectMemoryCandidateStore
from scc_core.project_memory_sources import ProjectMemorySourceStore
from scc_core.route_a_ledger import ROUTE_A_PHASE_IDS, SQLiteRouteALedger
from scc_core.store import SQLiteStore
from opc_agents.specification_test_cases import SpecificationTestCase, service_contract_runner_id


def main() -> int:
    database = os.environ.get("SCC_DATABASE_PATH", "").strip()
    if not database:
        database = str(Path(__file__).resolve().parents[1] / "scc-app" / "data" / "scc.sqlite3")
    db_path = Path(database)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("", "-shm", "-wal"):
        candidate = Path(str(db_path) + suffix)
        if candidate.exists():
            candidate.unlink()
    database = str(db_path)

    core = SQLiteStore(database)
    project = core.create_project("Specification verification operational project")
    task = core.create_task(project.project_id, "Verify specification requirement")
    access = ProjectAccessStore(database)
    access.grant_access(
        project_id=project.project_id, principal_id="scc-owner",
        role="OWNER", granted_by="scc-owner",
    )

    director = ProjectDirectorStore(database)
    objective = director.create_objective(project.project_id, "Specification verification objective")
    plan = director.create_plan_revision(objective.objective_id, [PlannedTask(task.task_id)])
    plan = director.publish_plan_revision(plan.plan_id)

    ProjectMemoryStore(database)
    sources = ProjectMemorySourceStore(database)
    candidates = ProjectMemoryCandidateStore(database)
    fact_source = sources.register_source(
        project_id=project.project_id, source_type="DOCUMENT",
        source_ref="specification-verification/approved-brief.md",
        title="Approved brief",
        content_digest="a" * 64, media_type="text/markdown",
    )
    prompt_source = sources.register_source(
        project_id=project.project_id, source_type="DOCUMENT",
        source_ref="specification-verification/prompt-package.md",
        title="Prompt package",
        content_digest="b" * 64, media_type="text/markdown",
    )
    fact = candidates.propose(
        project_id=project.project_id, source_id=fact_source.source_id,
        category="FACT", content="Specification verification requires a real probe.",
    )
    candidates.accept(
        project_id=project.project_id, candidate_id=fact.candidate_id,
        review_note="Accepted deterministic fact.",
    )
    prompt = candidates.propose(
        project_id=project.project_id, source_id=prompt_source.source_id,
        category="DECISION", content="Verify the service contract through the trusted runner.",
    )
    candidates.accept(
        project_id=project.project_id, candidate_id=prompt.candidate_id,
        review_note="Accepted deterministic prompt.",
    )

    baseline = director.create_baseline_revision(
        project_id=project.project_id,
        content={
            "route": "A",
            "stage_id": "specification-verification",
            "goal": "Verify the service contract through the trusted runner.",
            "requirements": ["Service contract is verified."],
            "constraints": ["No external side effects"],
            "assumptions": [],
            "unknowns": [],
            "risks": [],
            "dependencies": ["Approved brief"],
            "scope": {"included_paths": ["specification-verification"], "excluded_paths": [], "side_effects": [], "stop_conditions": []},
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
            "policy_version": "scc-specification-verification-v1",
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
        idempotency_key=f"specification-verification-{project.project_id}",
        baseline_id=baseline.baseline_id,
        request_id="specification-verification-request-001",
        idea="Verify the service contract through the trusted runner.",
    )
    persisted = ProjectContextSnapshotStore(database).save(snapshot)
    assert verify_snapshot_digest(persisted)

    request_digest = opportunity_request_digest(
        project_id=project.project_id,
        plan_id=plan.plan_id,
        scc_task_id=task.task_id,
        request_id="specification-verification-request-001",
        idea="Verify the service contract through the trusted runner.",
        context={
            "snapshot_id": persisted["snapshot_id"],
            "snapshot_digest": persisted["snapshot_digest"],
        },
    )
    governance = ExecutionGovernanceStore(database)
    authorization = governance.authorize(
        project_id=project.project_id,
        plan_id=plan.plan_id,
        task_id=task.task_id,
        principal_id="scc-owner",
        decision="ALLOW",
        policy_version="scc-specification-verification-v1",
        limits={
            "max_tokens": 100000,
            "max_cost_microunits": 1000000,
            "allowed_actions": ["opportunity.evaluate"],
            "allowed_motor_ids": ["cayu"],
        },
        expires_at=(datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat(),
        request_digest=request_digest,
        snapshot_id=persisted["snapshot_id"],
        snapshot_digest_sha256=persisted["snapshot_digest"].removeprefix("sha256:"),
        authorized_workstream_ids=[],
        idempotency_key="specification-verification-authorization-001",
    )
    intent, created = governance.create_intent(
        authorization.authorization_id,
        idempotency_key="specification-verification-intent-001",
        request_digest=request_digest,
        approved_snapshot_digest=persisted["snapshot_digest"].removeprefix("sha256:"),
        snapshot_id=persisted["snapshot_id"],
        authorized_workstream_ids=[],
    )

    ledger = SQLiteRouteALedger(database)
    for phase in ROUTE_A_PHASE_IDS[:10]:
        ledger.accept(
            project_id=project.project_id,
            request_id="specification-verification-request-001",
            phase_id=phase,
            digest_sha256="a" * 64,
            decided_by="scc-owner",
        )

    test_case = SpecificationTestCase(
        test_case_id="SPEC-FR-001-001-0123456789abcdef",
        project_id=project.project_id,
        request_id="specification-verification-request-001",
        route="A",
        requirement_id="FR-001",
        contribution_digest_sha256="a" * 64,
        acceptance_criterion="The service returns the declared response.",
        verification_method="Use the trusted service-contract runner.",
    )
    runner_id = service_contract_runner_id(test_case.test_case_id)

    print(json.dumps({
        "database": database,
        "project_id": project.project_id,
        "request_id": "specification-verification-request-001",
        "snapshot_id": persisted["snapshot_id"],
        "snapshot_digest": persisted["snapshot_digest"],
        "authorization_id": authorization.authorization_id,
        "intent_id": intent.intent_id,
        "test_case_id": test_case.test_case_id,
        "runner_id": runner_id,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
