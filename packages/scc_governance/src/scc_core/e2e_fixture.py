"""Reusable SCC-domain fixture for isolated governed-dispatch E2E tests.

Test support only: uses existing domain stores and exposes no production HTTP route.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from scc_core.execution_governance import ExecutionGovernanceStore, opportunity_request_digest
from scc_core.planning import PlannedTask
from scc_core.project_access import ProjectAccessStore
from scc_core.project_context_snapshot import ProjectContextSnapshotBuilder, verify_snapshot_digest
from scc_core.project_context_snapshot_store import ProjectContextSnapshotStore
from scc_core.project_director import ProjectDirectorStore
from scc_core.project_memory import ProjectMemoryStore
from scc_core.project_memory_candidates import ProjectMemoryCandidateStore
from scc_core.project_memory_sources import ProjectMemorySourceStore
from scc_core.motor_registry import MotorRegistry
from scc_core.store import SQLiteStore


def prepare_governed_e2e_fixture(database_path):
    database = database_path
    core = SQLiteStore(database)
    # The worker's signed workload identity must be bound to the same active
    # execution motor in SCC's canonical registry before any worker transition.
    MotorRegistry(database).bootstrap_motor_binding(
        motor_id="cayu-028",
        motor_type="CAYU",
        issuer="scc-workloads",
        principal_id="cayu-worker",
        created_by="scc-e2e-fixture",
    )
    project = core.create_project("SCC governed E2E fixture")
    task = core.create_task(project.project_id, "Evaluate opportunity")
    access = ProjectAccessStore(database)
    access.grant_access(
        project_id=project.project_id, principal_id="e2e-owner",
        role="OWNER", granted_by="e2e-owner",
    )

    director = ProjectDirectorStore(database)
    objective = director.create_objective(project.project_id, "E2E opportunity assessment")
    plan = director.create_plan_revision(
        objective.objective_id, [PlannedTask(task.task_id)]
    )
    plan = director.publish_plan_revision(plan.plan_id)

    ProjectMemoryStore(database)
    sources = ProjectMemorySourceStore(database)
    candidates = ProjectMemoryCandidateStore(database)
    fact_source = sources.register_source(
        project_id=project.project_id, source_type="DOCUMENT",
        source_ref="e2e/approved-brief.md", title="Approved E2E brief",
        content_digest="a" * 64, media_type="text/markdown",
    )
    prompt_source = sources.register_source(
        project_id=project.project_id, source_type="DOCUMENT",
        source_ref="e2e/opportunity-prompt.md", title="E2E prompt package",
        content_digest="b" * 64, media_type="text/markdown",
    )
    fact = candidates.propose(
        project_id=project.project_id, source_id=fact_source.source_id,
        category="FACT", content="E2E fixture requires traceable evidence.",
    )
    candidates.accept(
        project_id=project.project_id, candidate_id=fact.candidate_id,
        review_note="Accepted deterministic E2E fixture input.",
    )
    prompt = candidates.propose(
        project_id=project.project_id, source_id=prompt_source.source_id,
        category="DECISION", content="Evaluate one opportunity without external side effects.",
    )
    candidates.accept(
        project_id=project.project_id, candidate_id=prompt.candidate_id,
        review_note="Accepted deterministic E2E prompt package.",
    )

    deadline = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
    baseline_content = {
        "route": "A",
        "stage_id": "opportunity-assessment",
        "goal": "Produce an evidence-backed opportunity assessment.",
        "requirements": ["Evidence-backed assessment"],
        "constraints": ["No external side effects"],
        "assumptions": [],
        "unknowns": [],
        "risks": ["Synthetic fixture evidence must not be treated as field evidence"],
        "dependencies": ["Approved E2E brief"],
        "scope": {
            "included_paths": ["opportunity"],
            "excluded_paths": ["external-publication"],
            "side_effects": [],
            "stop_conditions": ["Missing source evidence"],
        },
        "agent_role_requirements": [
            "strategic", "technical", "financial", "red_team", "integrator"
        ],
        "accepted_memory_candidate_ids": [fact.candidate_id],
        "prompt_work_package_candidate_id": prompt.candidate_id,
        "prompt_work_package_source_id": prompt_source.source_id,
        "prompt_work_package_ref": prompt_source.source_ref,
        "prompt_work_package_digest": prompt_source.content_digest,
        "acceptance_criteria": ["SCC verifies terminal evidence"],
        "required_evidence": ["CAYU durable receipt", "artifact readback"],
        "review_roles": ["project-owner"],
        "budget": {
            "max_tokens": 100000,
            "max_cost_microunits": 1000000,
            "deadline": deadline,
        },
        "policy_version": "scc-e2e-fixture-v1",
    }
    baseline = director.create_baseline_revision(
        project_id=project.project_id, content=baseline_content,
        created_by="e2e-owner",
    )
    director.approve_baseline_revision(
        project_id=project.project_id, baseline_id=baseline.baseline_id,
        approved_by="e2e-owner",
    )

    request_id = "scc-e2e-request-001"
    idempotency_key = "scc-e2e-intent-001"
    idea = "Evaluate the E2E opportunity using approved fixture context."
    snapshot = ProjectContextSnapshotBuilder(str(database)).build(
        project_id=project.project_id,
        objective_id=objective.objective_id,
        plan_id=plan.plan_id,
        task_id=task.task_id,
        principal_id="e2e-owner",
        action="opportunity.evaluate",
        idempotency_key=idempotency_key,
        baseline_id=baseline.baseline_id,
        request_id=request_id,
        idea=idea,
    )
    persisted_snapshot = ProjectContextSnapshotStore(database).save(snapshot)
    assert verify_snapshot_digest(persisted_snapshot)
    assert persisted_snapshot["snapshot_id"] == snapshot["snapshot_id"]

    request_digest = opportunity_request_digest(
        project_id=project.project_id,
        plan_id=plan.plan_id,
        scc_task_id=task.task_id,
        request_id=request_id,
        idea=idea,
        context={
            "snapshot_id": snapshot["snapshot_id"],
            "snapshot_digest": snapshot["snapshot_digest"],
        },
    )
    governance = ExecutionGovernanceStore(database)
    authorization = governance.authorize(
        project_id=project.project_id,
        plan_id=plan.plan_id,
        task_id=task.task_id,
        principal_id="e2e-owner",
        decision="ALLOW",
        policy_version="scc-e2e-fixture-v1",
        limits={
            "max_tokens": 100000,
            "max_cost_microunits": 1000000,
            "allowed_actions": ["opportunity.evaluate"],
            "allowed_motor_ids": ["cayu"],
        },
        expires_at=(datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
        request_digest=request_digest,
        snapshot_id=snapshot["snapshot_id"],
        snapshot_digest_sha256=snapshot["snapshot_digest"].removeprefix("sha256:"),
        authorized_workstream_ids=[],
        idempotency_key="scc-e2e-authorization-001",
    )
    intent, created = governance.create_intent(
        authorization.authorization_id,
        idempotency_key=idempotency_key,
        request_digest=request_digest,
        approved_snapshot_digest=snapshot["snapshot_digest"].removeprefix("sha256:"),
        snapshot_id=snapshot["snapshot_id"],
        authorized_workstream_ids=[],
    )

    assert created is True
    assert intent.authorization_id == authorization.authorization_id
    assert intent.project_id == project.project_id
    assert intent.plan_id == plan.plan_id
    assert intent.task_id == task.task_id
    assert intent.snapshot_id == snapshot["snapshot_id"]
    assert intent.approved_snapshot_digest == snapshot["snapshot_digest"].removeprefix("sha256:")
    assert intent.request_digest == authorization.request_digest == request_digest
    verified_snapshot = ProjectContextSnapshotStore(database).get(
        snapshot_id=snapshot["snapshot_id"],
        project_id=project.project_id,
        principal_id="e2e-owner",
    )
    assert verified_snapshot["snapshot_digest"] == snapshot["snapshot_digest"]
    context = {"snapshot_id": snapshot["snapshot_id"], "snapshot_digest": snapshot["snapshot_digest"]}
    dispatch_payload = {
        "project_id": project.project_id, "plan_id": plan.plan_id,
        "scc_task_id": task.task_id, "request_id": request_id,
        "authorization_ref": authorization.authorization_id, "request_digest": request_digest,
        "idea": idea, "context": context, "snapshot_id": snapshot["snapshot_id"],
        "snapshot_digest_sha256": snapshot["snapshot_digest"].removeprefix("sha256:"),
        "authorized_workstream_ids": [],
    }
    return {
        "database": str(database), "project_id": project.project_id, "plan_id": plan.plan_id,
        "task_id": task.task_id, "request_id": request_id, "idea": idea,
        "snapshot": verified_snapshot, "authorization": authorization,
        "intent": intent, "dispatch_payload": dispatch_payload,
    }
