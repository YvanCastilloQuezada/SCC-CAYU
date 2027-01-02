from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from scc_core.opportunity_reconciliation import (
    SCCOpportunityReconciliationAdapter,
    verify_cayu_opportunity_evidence,
)
from scc_core.errors import ConflictError, ValidationError


def _canonical(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _fixture():
    auth = SimpleNamespace(
        authorization_id="auth-1",
        decision="ALLOW",
        expires_at="2026-12-19T12:30:00+00:00",
        revoked_at="2026-12-19T12:20:00+00:00",
        policy_version="opc-v1",
        limits={"max_tokens": 1000},
        snapshot_id="pcs-1",
        snapshot_digest_sha256="",
        authorized_workstream_ids=(),
        request_digest="authorization-request-digest",
    )
    intent = SimpleNamespace(
        intent_id="intent-1",
        authorization_id="auth-1",
        project_id="project-1",
        plan_id="plan-1",
        task_id="scc-task-1",
        request_digest="a" * 64,
        snapshot_id="pcs-1",
        authorized_workstream_ids=(),
        runtime_name="cayu",
        runtime_execution_id="cayu-task-1",
        state="RECONCILING",
        submission_worker_id="workload:" + "a" * 64,
        fencing_token=7,
        updated_at="2026-12-19T12:25:00+00:00",
    )
    snapshot = {
        "snapshot_id": "pcs-1",
        "project": {"project_id": "project-1", "plan_id": "plan-1"},
        "request": {"principal_id": "principal-1", "task_id": "scc-task-1", "idempotency_key": "request-1"},
    }
    snapshot["snapshot_digest"] = "sha256:" + _sha(_canonical(snapshot))
    auth.project_id = "project-1"
    auth.plan_id = "plan-1"
    auth.task_id = "scc-task-1"
    auth.principal_id = "principal-1"
    auth.snapshot_digest_sha256 = snapshot["snapshot_digest"].removeprefix("sha256:")
    intent.approved_snapshot_digest = auth.snapshot_digest_sha256
    task_input = {
        "project_id": "project-1",
        "plan_id": "plan-1",
        "scc_task_id": "scc-task-1",
        "request_id": "request-1",
        "authorization_ref": "auth-1",
        "dispatch_intent_ref": "intent-1",
        "request_digest": "a" * 64,
        "idea": "Evaluate a service",
        "context": {"snapshot_id": snapshot["snapshot_id"], "snapshot_digest": snapshot["snapshot_digest"]},
    }
    task_metadata = {
        "scc_dispatch_intent_id": "intent-1",
        "scc_authorization_id": "auth-1",
        "scc_request_digest": "a" * 64,
    }
    steps = {}
    for role in ("strategic", "technical", "financial", "red_team", "integrator", "reviewer"):
        steps[role] = {
            "input_tokens": 1,
            "output_tokens": 2,
            "reasoning_tokens": 0,
            "cached_input_tokens": 0,
            "total_tokens": 3,
            "model_calls": 1,
            "unmeasured_model_calls": 0,
            "usage_available": True,
        }
    usage = {
        "contract": "cayu.model-usage.v1",
        "measurement_status": "MEASURED",
        "steps": steps,
        "input_tokens": 6,
        "output_tokens": 12,
        "reasoning_tokens": 0,
        "cached_input_tokens": 0,
        "total_tokens": 18,
        "model_calls": 6,
        "unmeasured_model_calls": 0,
    }
    agents = {
        "strategic": "opc.strategy",
        "technical": "sdlc.technical_feasibility",
        "financial": "sdlc.financial_feasibility",
    }
    opinions = {}
    for role, agent_id in agents.items():
        opinion = {
            "role": role,
            "agent_id": agent_id,
            "position": "CONDITIONAL",
            "summary": f"{role} assessment",
            "evidence": [{"claim": "A testable claim", "source_ref": "source-1"}],
            "assumptions": [],
            "risks": [],
            "questions": [],
            "confidence": 0.7,
            "session_ref": f"session-{role}",
        }
        opinion["digest_sha256"] = _sha(_canonical(opinion))
        opinions[role] = opinion

    red_team = {
        "agent_id": "sdlc.red_team",
        "session_ref": "session-red-team",
        "summary": "Adversarial review",
        "objections": ["Validate the key assumption"],
        "unresolved_questions": ["Who owns implementation?"],
        "risks": ["Execution risk"],
        "affected_opinions": ["strategic"],
    }
    red_team["digest_sha256"] = _sha(_canonical(red_team))
    integrator = {
        "agent_id": "sdlc.committee_moderator",
        "session_ref": "session-integrator",
        "recommendation": "PIVOT",
        "executive_summary": "Proceed only after validation",
        "evidence": [{"claim": "A testable claim", "source_ref": "source-1"}],
        "assumptions": [],
        "risks": ["Execution risk"],
        "unresolved_questions": ["Who owns implementation?"],
        "opinion_digests": {
            role: opinions[role]["digest_sha256"] for role in agents
        },
        "red_team_digest": red_team["digest_sha256"],
    }
    integrator["digest_sha256"] = _sha(_canonical(integrator))
    dossier = {
        "contract": "scc.opportunity.evaluation.v1",
        "project_id": "project-1",
        "plan_id": "plan-1",
        "scc_task_id": "scc-task-1",
        "request_id": "request-1",
        "authorization_ref": "auth-1",
        "snapshot_id": snapshot["snapshot_id"],
        "snapshot_digest": snapshot["snapshot_digest"],
        "idea": "Evaluate a service",
        "opinions": opinions,
        "red_team": red_team,
        "integrator": integrator,
        "phase_status": {
            "1_independent_assessments": "COMPLETED",
            "2_adversarial_review": "COMPLETED",
            "3_integrator_synthesis": "COMPLETED",
            "4_contract_verification": "VERIFIED",
            "5_scc_governance_handoff": "PENDING_SCC_DECISION",
        },
        "verification_status": "VERIFIED",
        "human_decision_required": True,
        "created_at": "2026-12-19T12:00:00+00:00",
    }
    dossier["reviewer"] = {
        "agent_id": "scc.reviewer",
        "session_ref": "session-reviewer",
        "approved": True,
        "issues": [],
        "suggestions": [],
    }
    dossier["reviewer"]["digest_sha256"] = _sha(_canonical(dossier["reviewer"]))
    dossier["digest_sha256"] = _sha(_canonical(dossier))
    content = _canonical(dossier)
    content_digest = _sha(content)
    usage_digest = _sha(_canonical(usage))
    receipt = {
        "receipt_contract": "scc.opportunity.dossier.receipt.v2",
        "project_id": "project-1",
        "plan_id": "plan-1",
        "scc_task_id": "scc-task-1",
        "request_id": "request-1",
        "authorization_ref": "auth-1",
        "dispatch_intent_ref": "intent-1",
        "workload_identity_ref": "workload:" + "a" * 64,
        "executor_identity": "cayu-host-123-scc-opportunity",
        "claim_generation": 3,
        "snapshot_id": snapshot["snapshot_id"],
        "snapshot_digest_sha256": snapshot["snapshot_digest"],
        "runtime_execution_id": "cayu-task-1",
        "task_id": "cayu-task-1",
        "artifact_id": "artifact-1",
        "artifact_store_id": "store-1",
        "dossier_digest_sha256": dossier["digest_sha256"],
        "usage_digest_sha256": usage_digest,
        "snapshot_id": snapshot["snapshot_id"],
        "snapshot_digest": snapshot["snapshot_digest"],
        "content_digest_sha256": content_digest,
        "readback_verified": True,
        "verification_status": "VERIFIED",
        "delivery_status": "PUBLISHED",
        "human_decision_required": True,
        "funding_authorized": False,
        "external_side_effects_allowed": False,
    }
    result = {
        "status": "READY_FOR_SCC_REVIEW",
        "workflow": "scc-opportunity-evaluation-five-phase",
        "workflow_status": "COMPLETED",
        "executor_id": "cayu-host-123-scc-opportunity",
        "claim_generation": 3,
        "authorization_id": "auth-1",
        "dispatch_intent_id": "intent-1",
        "runtime_execution_id": "cayu-task-1",
        "project_id": "project-1",
        "plan_id": "plan-1",
        "scc_task_id": "scc-task-1",
        "request_digest": "a" * 64,
        "policy_version": "opc-v1",
        "traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01",
        "task_id": "cayu-task-1",
        "human_decision_required": True,
        "artifact_id": "artifact-1",
        "artifact_store_id": "store-1",
        "dossier_digest": dossier["digest_sha256"],
        "usage_digest_sha256": usage_digest,
        "snapshot_id": snapshot["snapshot_id"],
        "snapshot_digest": snapshot["snapshot_digest"],
        "receipt": receipt,
        "usage": usage,
    }
    raw = {
        "id": "cayu-task-1",
        "task_type": "scc.opportunity.evaluate",
        "status": "completed",
        "worker_id": "cayu-host-123-scc-opportunity",
        "claim_generation": 3,
        "input": task_input,
        "metadata": task_metadata,
        "result": result,
    }
    artifact = {
        "runtime_execution_id": "cayu-task-1",
        "artifact_id": "artifact-1",
        "artifact_store_id": "store-1",
        "filename": "opportunity-dossier.json",
        "content_type": "application/json",
        "size_bytes": len(content),
        "content_digest_sha256": content_digest,
        "dossier_digest_sha256": dossier["digest_sha256"],
        "snapshot_id": snapshot["snapshot_id"],
        "snapshot_digest": snapshot["snapshot_digest"],
        "receipt": receipt,
        "content_bytes": content,
    }
    return auth, intent, raw, artifact, snapshot


def test_verifier_binds_task_receipt_artifact_and_measured_usage():
    auth, intent, raw, artifact, snapshot = _fixture()
    verified = verify_cayu_opportunity_evidence(
        raw, authorization=auth, intent=intent, snapshot=snapshot,
        artifact_reader=lambda task_id, artifact_id: artifact,
    )
    assert verified.actual_tokens == 18
    assert verified.actual_cost_microunits is None
    assert verified.usage_digest.startswith("sha256:")
    assert verified.evidence_digest.startswith("sha256:")



@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (lambda dossier: dossier.pop("reviewer"), "reviewer attribution"),
        (lambda dossier: dossier["reviewer"].update({"approved": False}), "did not approve"),
        (lambda dossier: dossier["reviewer"].update({
            "issues": [{"severity": "critical", "description": "Evidence mismatch"}]
        }), "blocking issue"),
    ],
)
def test_verifier_rejects_missing_or_blocking_independent_reviewer(mutation, message):
    auth, intent, raw, artifact, snapshot = _fixture()
    dossier = json.loads(artifact["content_bytes"].decode("utf-8"))
    mutation(dossier)
    reviewer = dossier.get("reviewer")
    if isinstance(reviewer, dict):
        reviewer_body = dict(reviewer)
        reviewer_body.pop("digest_sha256", None)
        reviewer["digest_sha256"] = _sha(_canonical(reviewer_body))
    dossier_body = dict(dossier)
    dossier_body.pop("digest_sha256", None)
    dossier["digest_sha256"] = _sha(_canonical(dossier_body))
    content = _canonical(dossier)
    artifact["content_bytes"] = content
    artifact["content_digest_sha256"] = _sha(content)
    artifact["dossier_digest_sha256"] = dossier["digest_sha256"]
    artifact["size_bytes"] = len(content)
    raw["result"]["receipt"]["content_digest_sha256"] = artifact["content_digest_sha256"]
    raw["result"]["receipt"]["dossier_digest_sha256"] = artifact["dossier_digest_sha256"]
    raw["result"]["dossier_digest"] = artifact["dossier_digest_sha256"]
    artifact["receipt"] = raw["result"]["receipt"]
    with pytest.raises(ValidationError, match=message):
        verify_cayu_opportunity_evidence(
            raw, authorization=auth, intent=intent, snapshot=snapshot,
            artifact_reader=lambda _task_id, _artifact_id: artifact,
        )

def test_verifier_binds_worker_trace_context_into_evidence_digest():
    auth, intent, raw, artifact, snapshot = _fixture()
    first = verify_cayu_opportunity_evidence(
        raw, authorization=auth, intent=intent, snapshot=snapshot,
        artifact_reader=lambda _task_id, _artifact_id: artifact,
    )
    changed = json.loads(json.dumps(raw))
    changed["result"]["traceparent"] = (
        "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01"
    )
    second = verify_cayu_opportunity_evidence(
        changed, authorization=auth, intent=intent, snapshot=snapshot,
        artifact_reader=lambda _task_id, _artifact_id: artifact,
    )
    assert first.evidence_digest != second.evidence_digest


def test_verifier_rejects_malformed_worker_trace_context():
    auth, intent, raw, artifact, snapshot = _fixture()
    raw["result"]["traceparent"] = "00-00000000000000000000000000000000-0000000000000000-01"
    with pytest.raises(ValidationError, match="invalid W3C trace context"):
        verify_cayu_opportunity_evidence(
            raw, authorization=auth, intent=intent, snapshot=snapshot,
            artifact_reader=lambda _task_id, _artifact_id: artifact,
        )


def test_verifier_rejects_artifact_bytes_that_do_not_match_receipt():
    auth, intent, raw, artifact, snapshot = _fixture()
    artifact = dict(artifact, content_bytes=b"tampered")
    with pytest.raises(ConflictError, match="artifact bytes do not match|content_digest"):
        verify_cayu_opportunity_evidence(
            raw, authorization=auth, intent=intent,
            snapshot=snapshot,
            artifact_reader=lambda task_id, artifact_id: artifact,
        )


def test_verifier_rejects_receipt_snapshot_substitution():
    auth, intent, raw, artifact, snapshot = _fixture()
    raw = json.loads(json.dumps(raw))
    raw["result"]["receipt"]["snapshot_digest_sha256"] = "sha256:" + "0" * 64
    with pytest.raises(ConflictError, match="snapshot_digest"):
        verify_cayu_opportunity_evidence(
            raw, authorization=auth, intent=intent, snapshot=snapshot,
            artifact_reader=lambda _task_id, _artifact_id: artifact,
        )


def test_verifier_rejects_snapshot_digest_tampering():
    auth, intent, raw, artifact, snapshot = _fixture()
    snapshot = dict(snapshot, snapshot_digest="sha256:" + "0" * 64)
    with pytest.raises(ValidationError, match="Snapshot is invalid"):
        verify_cayu_opportunity_evidence(
            raw, authorization=auth, intent=intent, snapshot=snapshot,
            artifact_reader=lambda _task_id, _artifact_id: artifact,
        )


def test_reconciliation_settles_only_after_verified_evidence():
    auth, intent, raw, artifact, snapshot = _fixture()

    class Governance:
        def get_intent(self, _intent_id):
            return SimpleNamespace(**{**intent.__dict__, "state": "SUBMITTED"})

        def claim_reconciliation(self, _intent_id, *, worker_id, lease_seconds):
            return intent

        def renew_reconciliation_claim(self, _intent_id, *, worker_id, fencing_token, lease_seconds):
            assert worker_id == "reconciler-1"
            assert fencing_token == intent.fencing_token
            return intent

        def get_runtime_submission_recorded_at(self, _intent_id, *, runtime_name, runtime_execution_id):
            assert runtime_name == "cayu"
            assert runtime_execution_id == "cayu-task-1"
            return "2026-12-19T12:00:00+00:00"

        def get_authorization(self, _authorization_id):
            return auth

    class Budget:
        def __init__(self):
            self.unknown = []
            self.settled = None

        def mark_unknown(self, intent_id, *, reason):
            self.unknown.append((intent_id, reason))

        def reconcile_execution(self, intent_id, **kwargs):
            self.settled = (intent_id, kwargs)
            return SimpleNamespace(state="SETTLED", actual_tokens=kwargs["actual_tokens"])

    class Runtime:
        def inspect_task(self, _runtime_id):
            return raw

        def read_artifact(self, _runtime_id, _artifact_id):
            return artifact

    budget = Budget()
    adapter = SCCOpportunityReconciliationAdapter(
        runtime=Runtime(), governance=Governance(), budget=budget,
        worker_id="reconciler-1",
        snapshot_resolver=lambda _intent: snapshot,
    )
    result = adapter.reconcile("intent-1")
    assert result.outcome == "RECONCILED"
    assert result.observed_status == "SUCCEEDED"
    assert budget.unknown and budget.settled is not None
    assert budget.settled[1]["fencing_token"] == 7
    assert budget.settled[1]["actual_tokens"] == 18


def test_reconciliation_does_not_settle_when_artifact_is_tampered():
    auth, intent, raw, artifact, snapshot = _fixture()
    artifact = dict(artifact, content_bytes=b"tampered")

    class Governance:
        def get_intent(self, _intent_id):
            return SimpleNamespace(**{**intent.__dict__, "state": "SUBMITTED"})

        def claim_reconciliation(self, _intent_id, *, worker_id, lease_seconds):
            return intent

        def renew_reconciliation_claim(self, _intent_id, *, worker_id, fencing_token, lease_seconds):
            assert worker_id == "reconciler-1"
            assert fencing_token == intent.fencing_token
            return intent

        def get_runtime_submission_recorded_at(self, _intent_id, *, runtime_name, runtime_execution_id):
            assert runtime_name == "cayu"
            assert runtime_execution_id == "cayu-task-1"
            return "2026-12-19T12:00:00+00:00"

        def get_authorization(self, _authorization_id):
            return auth

    class Budget:
        def __init__(self):
            self.settled = False

        def mark_unknown(self, _intent_id, *, reason):
            pass

        def reconcile_execution(self, *_args, **_kwargs):
            self.settled = True

    class Runtime:
        def inspect_task(self, _runtime_id):
            return raw

        def read_artifact(self, _runtime_id, _artifact_id):
            return artifact

    budget = Budget()
    adapter = SCCOpportunityReconciliationAdapter(
        runtime=Runtime(), governance=Governance(), budget=budget,
        worker_id="reconciler-1",
        snapshot_resolver=lambda _intent: snapshot,
    )
    with pytest.raises(ConflictError):
        adapter.reconcile("intent-1")
    assert budget.settled is False

    
def test_reconciliation_renews_live_fenced_claim_before_artifact_read():
    auth, intent, raw, artifact, snapshot = _fixture()
    calls = []

    class Governance:
        def get_intent(self, _intent_id):
            return SimpleNamespace(**{**intent.__dict__, "state": "SUBMITTED"})

        def claim_reconciliation(self, _intent_id, *, worker_id, lease_seconds):
            return intent

        def renew_reconciliation_claim(self, _intent_id, *, worker_id, fencing_token, lease_seconds):
            calls.append((worker_id, fencing_token, lease_seconds))
            return intent

        def get_runtime_submission_recorded_at(self, _intent_id, *, runtime_name, runtime_execution_id):
            return "2026-12-19T12:00:00+00:00"

        def get_authorization(self, _authorization_id):
            return auth

    class Budget:
        def mark_unknown(self, _intent_id, *, reason):
            pass

        def reconcile_execution(self, intent_id, **kwargs):
            return SimpleNamespace(state="SETTLED")

    class Runtime:
        def inspect_task(self, _runtime_id):
            return raw

        def read_artifact(self, _runtime_id, _artifact_id):
            return artifact

    adapter = SCCOpportunityReconciliationAdapter(
        runtime=Runtime(), governance=Governance(), budget=Budget(),
        worker_id="reconciler-renew", lease_seconds=90,
        snapshot_resolver=lambda _intent: snapshot,
    )
    result = adapter.reconcile("intent-1")
    assert result.outcome == "RECONCILED"
    assert calls == [("reconciler-renew", 7, 90)]



@pytest.mark.parametrize(
    "field,value",
    [
        ("authorization_id", "auth-substituted"),
        ("project_id", "project-substituted"),
        ("plan_id", "plan-substituted"),
        ("task_id", "task-substituted"),
        ("principal_id", "principal-substituted"),
        ("snapshot_digest_sha256", "sha256:" + "0" * 64),
    ],
)
def test_reconciliation_rejects_authorization_scope_substitution_before_settlement(
    field, value
):
    auth, intent, raw, artifact, snapshot = _fixture()
    tampered_auth = SimpleNamespace(**{**auth.__dict__, field: value})

    class Governance:
        def get_intent(self, _intent_id):
            return SimpleNamespace(**{**intent.__dict__, "state": "SUBMITTED"})

        def claim_reconciliation(self, _intent_id, *, worker_id, lease_seconds):
            return intent

        def get_runtime_submission_recorded_at(
            self, _intent_id, *, runtime_name, runtime_execution_id
        ):
            return "2026-12-19T12:00:00+00:00"

        def get_authorization(self, _authorization_id):
            return tampered_auth

    class Budget:
        def __init__(self):
            self.settled = False

        def mark_unknown(self, _intent_id, *, reason):
            pass

        def reconcile_execution(self, *_args, **_kwargs):
            self.settled = True

    class Runtime:
        def inspect_task(self, _runtime_id):
            return raw

        def read_artifact(self, _runtime_id, _artifact_id):
            return artifact

    budget = Budget()
    adapter = SCCOpportunityReconciliationAdapter(
        runtime=Runtime(), governance=Governance(), budget=budget,
        worker_id="reconciler-authorization-scope",
        snapshot_resolver=lambda _intent: snapshot,
    )
    with pytest.raises(ConflictError):
        adapter.reconcile("intent-1")
    assert budget.settled is False


def test_reconciliation_rejects_snapshot_principal_not_authorized_before_settlement():
    auth, intent, raw, artifact, snapshot = _fixture()
    auth.principal_id = "different-authorized-principal"

    class Governance:
        def get_intent(self, _intent_id):
            return SimpleNamespace(**{**intent.__dict__, "state": "SUBMITTED"})

        def claim_reconciliation(self, _intent_id, *, worker_id, lease_seconds):
            return intent

        def get_runtime_submission_recorded_at(
            self, _intent_id, *, runtime_name, runtime_execution_id
        ):
            return "2026-12-19T12:00:00+00:00"

        def get_authorization(self, _authorization_id):
            return auth

    class Budget:
        def __init__(self):
            self.settled = False

        def mark_unknown(self, _intent_id, *, reason):
            pass

        def reconcile_execution(self, *_args, **_kwargs):
            self.settled = True

    class Runtime:
        def inspect_task(self, _runtime_id):
            return raw

        def read_artifact(self, _runtime_id, _artifact_id):
            return artifact

    budget = Budget()
    adapter = SCCOpportunityReconciliationAdapter(
        runtime=Runtime(), governance=Governance(), budget=budget,
        worker_id="reconciler-authorization-principal",
        snapshot_resolver=lambda _intent: snapshot,
    )
    with pytest.raises(ConflictError, match="principal"):
        adapter.reconcile("intent-1")
    assert budget.settled is False


def _persisted_resolver_fixture(tmp_path):
    import sqlite3
    from scc_core.models import OperationRequest
    from scc_core.project_context_snapshot import snapshot_digest
    from scc_core.project_context_snapshot_store import ProjectContextSnapshotStore
    from scc_core.store import SQLiteStore
    from scc_core.opportunity_reconciliation import PersistedSnapshotResolver

    database = str(tmp_path / "resolver.sqlite3")
    store = SQLiteStore(database)
    project = store.create_project("Resolver project")
    task = store.create_task(project.project_id, "Evaluate opportunity")
    from scc_core.project_director import ProjectDirectorStore
    from scc_core.planning import PlannedTask
    director = ProjectDirectorStore(database)
    objective = director.create_objective(project.project_id, "Evaluate opportunity")
    draft = director.create_plan_revision(
        objective.objective_id, [PlannedTask(task.task_id)]
    )
    plan = director.publish_plan_revision(draft.plan_id)
    snapshot = {
        "contract": "scc.project_context_snapshot",
        "version": "1.0",
        "snapshot_id": "pcs-resolver-1",
        "project": {"project_id": project.project_id, "plan_id": plan.plan_id},
        "request": {
            "principal_id": "principal-resolver",
            "task_id": task.task_id,
            "idempotency_key": "idem-resolver-1",
        },
        "created_at": "2026-12-25T00:00:00+00:00",
        "expires_at": "2026-12-25T01:00:00+00:00",
    }
    snapshot["snapshot_digest"] = snapshot_digest(snapshot)
    ProjectContextSnapshotStore(database).save(snapshot)

    from scc_core.execution_governance import ExecutionGovernanceStore
    governance = ExecutionGovernanceStore(database)
    authorization = governance.authorize(
        project_id=project.project_id,
        plan_id=plan.plan_id,
        task_id=task.task_id,
        principal_id="principal-resolver",
        decision="ALLOW",
        policy_version="resolver-test-v1",
        limits={"allowed_actions": ["opportunity.evaluate"], "allowed_motor_ids": ["cayu"]},
        expires_at="2099-01-01T00:00:00+00:00",
        request_digest="authorization-request-digest",
        snapshot_id=snapshot["snapshot_id"],
        snapshot_digest_sha256=snapshot["snapshot_digest"].removeprefix("sha256:"),
        authorized_workstream_ids=[],
    )
    context = {
        "snapshot_id": snapshot["snapshot_id"],
        "snapshot_digest": snapshot["snapshot_digest"],
    }
    payload = {
        "plan_id": plan.plan_id,
        "request_id": "request-resolver-1",
        "idea": "Evaluate the resolver opportunity",
        "context": context,
        "authorization_id": authorization.authorization_id,
        "authorization_request_digest": authorization.request_digest,
        "dispatch_intent_ref": "intent-resolver-1",
        "project_context_snapshot": snapshot,
    }
    request = OperationRequest(
        operation_id="op-resolver-1",
        idempotency_key="idem-resolver-1",
        project_id=project.project_id,
        task_id=task.task_id,
        actor_id="principal-resolver",
        action="opportunity.evaluate",
        payload=payload,
        payload_digest=store.digest_payload({
            "project_id": project.project_id,
            "task_id": task.task_id,
            "actor_id": "principal-resolver",
            "action": "opportunity.evaluate",
            "payload": payload,
        }),
        created_at="2026-12-25T00:00:00+00:00",
    )
    store.create_operation(request)
    from scc_core.execution_governance import opportunity_request_digest
    dispatch_digest = opportunity_request_digest(
        project_id=request.project_id,
        plan_id=plan.plan_id,
        scc_task_id=request.task_id,
        request_id=payload["request_id"],
        idea=payload["idea"],
        context=payload["context"],
    )
    with sqlite3.connect(database) as conn:
        conn.execute("""
            CREATE TABLE dispatch_operation_links (
                operation_id TEXT PRIMARY KEY,
                intent_id TEXT NOT NULL UNIQUE,
                project_id TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                request_digest TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute(
            "INSERT INTO dispatch_operation_links VALUES(?,?,?,?,?,?)",
            ("op-resolver-1", "intent-resolver-1", project.project_id,
             "idem-resolver-1", dispatch_digest, "2026-12-25T00:00:00+00:00"),
        )
    intent = SimpleNamespace(
        intent_id="intent-resolver-1",
        authorization_id=authorization.authorization_id,
        project_id=project.project_id,
        plan_id=plan.plan_id,
        task_id=task.task_id,
        request_digest=dispatch_digest,
        approved_snapshot_digest=snapshot["snapshot_digest"].removeprefix("sha256:"),
        snapshot_id=snapshot["snapshot_id"],
        authorized_workstream_ids=(),
        idempotency_key="idem-resolver-1",
    )
    return PersistedSnapshotResolver(database), intent, snapshot, database


def test_persisted_snapshot_resolver_returns_exact_immutable_snapshot(tmp_path):
    resolver, intent, expected, _database = _persisted_resolver_fixture(tmp_path)
    assert resolver(intent) == expected


@pytest.mark.parametrize("column,value", [
    ("request_digest", "sha256:tampered"),
    ("idempotency_key", "idem-other"),
])
def test_persisted_snapshot_resolver_rejects_durable_link_tampering(tmp_path, column, value):
    import sqlite3
    resolver, intent, _snapshot, database = _persisted_resolver_fixture(tmp_path)
    with sqlite3.connect(database) as conn:
        conn.execute(
            f"UPDATE dispatch_operation_links SET {column}=? WHERE intent_id=?",
            (value, intent.intent_id),
        )
    with pytest.raises(ConflictError, match="Persisted OperationRequest identity"):
        resolver(intent)



def test_persisted_snapshot_resolver_rejects_link_to_missing_operation(tmp_path):
    import sqlite3
    resolver, intent, _snapshot, database = _persisted_resolver_fixture(tmp_path)
    with sqlite3.connect(database) as conn:
        conn.execute(
            "UPDATE dispatch_operation_links SET operation_id=? WHERE intent_id=?",
            ("op-does-not-exist", intent.intent_id),
        )
    with pytest.raises(ConflictError, match="does not resolve"):
        resolver(intent)


def test_persisted_snapshot_resolver_rejects_rehashed_operation_payload_substitution(tmp_path):
    import json
    import sqlite3
    from scc_core.store import SQLiteStore

    resolver, intent, _snapshot, database = _persisted_resolver_fixture(tmp_path)
    store = SQLiteStore(database)
    with sqlite3.connect(database) as conn:
        row = conn.execute(
            "SELECT payload_json,project_id,task_id,actor_id,action "
            "FROM operations WHERE operation_id=?",
            ("op-resolver-1",),
        ).fetchone()
        payload = json.loads(row[0])
        payload["idea"] = "Unapproved substituted opportunity"
        payload_json = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        payload_digest = store.digest_payload({
            "project_id": row[1],
            "task_id": row[2],
            "actor_id": row[3],
            "action": row[4],
            "payload": payload,
        })
        conn.execute(
            "UPDATE operations SET payload_json=?,payload_digest=? WHERE operation_id=?",
            (payload_json, payload_digest, "op-resolver-1"),
        )

    with pytest.raises(ConflictError, match="durable opportunity request digest"):
        resolver(intent)


def test_persisted_snapshot_resolver_rejects_intent_digest_mismatch(tmp_path):
    resolver, intent, _snapshot, _database = _persisted_resolver_fixture(tmp_path)
    tampered_intent = SimpleNamespace(**{**intent.__dict__, "request_digest": "sha256:other"})
    with pytest.raises(ConflictError, match="Persisted OperationRequest identity"):
        resolver(tampered_intent)


def test_persisted_snapshot_resolver_rejects_snapshot_actor_scope_mismatch(tmp_path):
    resolver, intent, _snapshot, database = _persisted_resolver_fixture(tmp_path)
    import sqlite3
    with sqlite3.connect(database) as conn:
        conn.execute(
            "UPDATE operations SET actor_id=? WHERE operation_id=?",
            ("another-principal", "op-resolver-1"),
        )
    # The resolver classifies an invalid linked OperationRequest as a fail-closed conflict.
    with pytest.raises(ConflictError, match="does not resolve"):
        resolver(intent)

@pytest.mark.parametrize(
    "field,value",
    [
        ("intent_id", "intent-substituted"),
        ("authorization_id", "authorization-substituted"),
        ("project_id", "project-substituted"),
        ("plan_id", "plan-substituted"),
        ("task_id", "task-substituted"),
        ("idempotency_key", "idempotency-substituted"),
        ("request_digest", "sha256:" + "0" * 64),
        ("approved_snapshot_digest", "sha256:" + "0" * 64),
    ],
)
def test_persisted_snapshot_resolver_rejects_dispatch_intent_identity_substitution(
    tmp_path, field, value
):
    resolver, intent, _snapshot, _database = _persisted_resolver_fixture(tmp_path)
    tampered_intent = SimpleNamespace(**{**intent.__dict__, field: value})

    with pytest.raises(ConflictError):
        resolver(tampered_intent)



def test_verifier_rejects_receipt_workload_identity_substitution():
    auth, intent, raw, artifact, snapshot = _fixture()
    raw = json.loads(json.dumps(raw))
    raw["result"]["receipt"]["workload_identity_ref"] = "workload:" + "b" * 64
    with pytest.raises(ConflictError, match="workload_identity_ref"):
        verify_cayu_opportunity_evidence(
            raw, authorization=auth, intent=intent, snapshot=snapshot,
            artifact_reader=lambda _task_id, _artifact_id: artifact,
        )


def test_reconciliation_rejects_per_session_usage_total_mismatch():
    auth, intent, raw, artifact, snapshot = _fixture()
    raw = json.loads(json.dumps(raw))
    raw["result"]["usage"]["steps"]["strategic"]["total_tokens"] = 99

    with pytest.raises(ValidationError, match="usage total does not reconcile for strategic"):
        verify_cayu_opportunity_evidence(
            raw, authorization=auth, intent=intent, snapshot=snapshot,
            artifact_reader=lambda _task_id, _artifact_id: artifact,
        )


def test_reconciliation_rejects_usage_digest_substitution():
    auth, intent, raw, artifact, snapshot = _fixture()
    raw = json.loads(json.dumps(raw))
    raw["result"]["receipt"]["usage_digest_sha256"] = "0" * 64

    with pytest.raises(ConflictError, match="usage_digest_sha256"):
        verify_cayu_opportunity_evidence(
            raw, authorization=auth, intent=intent, snapshot=snapshot,
            artifact_reader=lambda _task_id, _artifact_id: artifact,
        )



@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("worker_id", "cayu-host-substituted-scc-opportunity"),
        ("claim_generation", 4),
    ],
)
def test_reconciliation_rejects_native_executor_claim_substitution(field, value):
    auth, intent, raw, artifact, snapshot = _fixture()
    raw[field] = value
    with pytest.raises(ConflictError, match="native task claim identity"):
        verify_cayu_opportunity_evidence(
            raw, authorization=auth, intent=intent, snapshot=snapshot,
            artifact_reader=lambda _runtime_id, _artifact_id: artifact,
        )
