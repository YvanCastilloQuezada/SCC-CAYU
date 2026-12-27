from __future__ import annotations

import sqlite3
import tempfile
import unittest
import pytest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scc_core.errors import AuthorizationError
from scc_core.governed_dispatch import (
    DenyByDefaultExecutionPolicy,
    GovernedDispatchCoordinator,
)
from scc_core.models import OperationStatus
from scc_core.planning import PlannedTask
from scc_core.project_director import ProjectDirectorStore
from scc_core.governed_dispatch import DispatchPolicyDecision
from scc_core.runtime import RuntimeSubmission
from scc_core.store import SQLiteStore


class CountingRuntime:
    runtime_name = "test-runtime"

    def __init__(self):
        self.submit_calls = 0
        self.inspect_calls = 0
        self.last_request = None

    def submit(self, request):
        self.submit_calls += 1
        self.last_request = request
        return RuntimeSubmission(
            runtime_name="test-runtime",
            runtime_execution_id="test-execution-001",
            status="QUEUED",
        )

    def inspect(self, runtime_execution_id):
        self.inspect_calls += 1
        return {
            "runtime_execution_id": runtime_execution_id,
            "status": "UNKNOWN",
        }


class DenyPolicy:
    def __init__(self):
        self.calls = 0

    def evaluate(self, **kwargs):
        self.calls += 1
        from scc_core.governed_dispatch import DispatchPolicyDecision

        return DispatchPolicyDecision(
            decision="DENY",
            policy_version="test-deny-v1",
            limits={},
            expires_at=(
                datetime.now(timezone.utc) + timedelta(minutes=5)
            ).isoformat(),
        )


class AllowPolicy:
    def __init__(self):
        self.calls = 0

    def evaluate(self, **kwargs):
        self.calls += 1
        return DispatchPolicyDecision(
            decision="ALLOW",
            policy_version="test-allow-v1",
            limits={},
            expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
        )


class LostAcknowledgementRuntime(CountingRuntime):
    def __init__(self):
        super().__init__()
        self.requests = []
        self.lose_first_ack = True

    def submit(self, request):
        self.submit_calls += 1
        self.requests.append(request)
        if self.lose_first_ack:
            self.lose_first_ack = False
            raise RuntimeError("simulated lost Cayu acknowledgement")
        return RuntimeSubmission(
            runtime_name="test-runtime",
            runtime_execution_id="cayu-task-recovered",
            status="QUEUED",
        )


class GovernedDispatchSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "scc.sqlite3"
        self.store = SQLiteStore(self.database)
        self.runtime = CountingRuntime()

    def tearDown(self):
        self.temp.cleanup()

    def _ready_project_plan(self):
        project = self.store.create_project("Governed dispatch test")
        task = self.store.create_task(project.project_id, "Execute governed task")
        director = ProjectDirectorStore(self.database)
        objective = director.create_objective(project.project_id, "Execute safely")
        draft = director.create_plan_revision(
            objective.objective_id, [PlannedTask(task.task_id)]
        )
        plan = director.publish_plan_revision(draft.plan_id)
        return project, task, plan

    def _dispatch(self, coordinator, project, task, plan, key="dispatch-001"):
        return coordinator.dispatch(
            principal_id="test-principal",
            project_id=project.project_id,
            plan_id=plan.plan_id,
            task_id=task.task_id,
            action="code.change",
            payload={"value": "test"},
            idempotency_key=key,
        )

    def test_execution_disabled_blocks_before_runtime(self):
        coordinator = GovernedDispatchCoordinator(
            store=self.store,
            runtime=self.runtime,
            execution_enabled=False,
        )

        with self.assertRaises(AuthorizationError):
            coordinator.dispatch(
                principal_id="test-principal",
                project_id="project-test",
                plan_id="plan-test",
                task_id="task-test",
                action="code.change",
                payload={"value": "test"},
                idempotency_key="disabled-001",
            )

        self.assertEqual(self.runtime.submit_calls, 0)

    def test_default_policy_is_deny_by_default(self):
        coordinator = GovernedDispatchCoordinator(
            store=self.store,
            runtime=self.runtime,
            execution_enabled=True,
        )

        self.assertIsInstance(
            coordinator.policy,
            DenyByDefaultExecutionPolicy,
        )

    def test_deny_policy_never_submits_runtime(self):
        policy = DenyPolicy()
        project, task, plan = self._ready_project_plan()
        coordinator = GovernedDispatchCoordinator(
            store=self.store,
            runtime=self.runtime,
            policy=policy,
            execution_enabled=True,
        )

        with self.assertRaises(AuthorizationError):
            self._dispatch(coordinator, project, task, plan)

        self.assertEqual(policy.calls, 1)
        self.assertEqual(self.runtime.submit_calls, 0)

    def test_lost_cayu_ack_is_recovered_with_same_operation_identity(self):
        project, task, plan = self._ready_project_plan()
        runtime = LostAcknowledgementRuntime()
        policy = AllowPolicy()
        coordinator = GovernedDispatchCoordinator(
            store=self.store,
            runtime=runtime,
            policy=policy,
            execution_enabled=True,
        )

        with self.assertRaisesRegex(RuntimeError, "lost Cayu acknowledgement"):
            self._dispatch(coordinator, project, task, plan, "lost-ack-001")

        first_operation = self.store.get_operation_by_idempotency_key(
            project.project_id, "lost-ack-001"
        )
        self.assertEqual(first_operation.status, OperationStatus.UNKNOWN)
        self.assertEqual(runtime.submit_calls, 1)

        recovered = self._dispatch(
            coordinator, project, task, plan, "lost-ack-001"
        )
        self.assertEqual(recovered.status, OperationStatus.QUEUED)
        self.assertEqual(runtime.submit_calls, 2)
        self.assertEqual(
            runtime.requests[0].operation_id,
            runtime.requests[1].operation_id,
        )
        self.assertEqual(
            runtime.requests[0].payload_digest,
            runtime.requests[1].payload_digest,
        )
        self.assertEqual(policy.calls, 2)
        with sqlite3.connect(self.database) as connection:
            authorization_count = connection.execute(
                "SELECT COUNT(*) FROM execution_authorizations"
            ).fetchone()[0]
            intent = connection.execute(
                "SELECT state,runtime_execution_id FROM dispatch_intents WHERE project_id=? AND idempotency_key=?",
                (project.project_id, "lost-ack-001"),
            ).fetchone()
        self.assertEqual(authorization_count, 1)
        self.assertEqual(intent[0], "SUBMITTED")
        self.assertEqual(intent[1], "cayu-task-recovered")

    def test_stable_retry_does_not_create_another_authorization_or_submission(self):
        project, task, plan = self._ready_project_plan()
        policy = AllowPolicy()
        coordinator = GovernedDispatchCoordinator(
            store=self.store,
            runtime=self.runtime,
            policy=policy,
            execution_enabled=True,
        )

        first = self._dispatch(coordinator, project, task, plan, "stable-001")
        second = self._dispatch(coordinator, project, task, plan, "stable-001")

        self.assertEqual(first.operation_id, second.operation_id)
        self.assertEqual(self.runtime.submit_calls, 1)
        self.assertEqual(policy.calls, 1)
        with sqlite3.connect(self.database) as connection:
            authorization_count = connection.execute(
                "SELECT COUNT(*) FROM execution_authorizations"
            ).fetchone()[0]
        self.assertEqual(authorization_count, 1)


    def test_dispatch_consumes_exact_preapproved_authorization_without_policy_or_second_auth(self):
        project, task, plan = self._ready_project_plan()
        governance = __import__(
            "scc_core.execution_governance", fromlist=["ExecutionGovernanceStore"]
        ).ExecutionGovernanceStore(self.database)
        approved_digest = "snapshot-approved-request-digest"
        authorization = governance.authorize(
            project_id=project.project_id,
            plan_id=plan.plan_id,
            task_id=task.task_id,
            principal_id="test-principal",
            decision="ALLOW",
            policy_version="snapshot-policy-v1",
            limits={"allowed_actions": ["code.change"], "allowed_motor_ids": ["motor-approved"], "max_tokens": 100},
            expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            request_digest=approved_digest,
        )
        policy = DenyPolicy()
        coordinator = GovernedDispatchCoordinator(
            store=self.store, runtime=self.runtime, governance=governance,
            policy=policy, execution_enabled=True,
        )
        operation = coordinator.dispatch(
            principal_id="test-principal",
            project_id=project.project_id,
            plan_id=plan.plan_id,
            task_id=task.task_id,
            action="code.change",
            payload={"value": "approved payload", "authorization_ref": authorization.authorization_id},
            idempotency_key="snapshot-preapproved-001",
            authorization_id=authorization.authorization_id,
            authorization_request_digest=approved_digest,
            motor_id="motor-approved",
        )
        intent = coordinator.get_intent_for_operation(operation.operation_id)
        self.assertEqual(intent.authorization_id, authorization.authorization_id)
        self.assertEqual(intent.approved_snapshot_digest, approved_digest)
        self.assertNotEqual(intent.request_digest, approved_digest)
        self.assertEqual(policy.calls, 0)
        self.assertEqual(self.runtime.submit_calls, 1)
        with sqlite3.connect(self.database) as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM execution_authorizations"
            ).fetchone()[0]
        self.assertEqual(count, 1)
        persisted = governance.get_authorization(authorization.authorization_id)
        self.assertEqual(persisted.principal_id, "test-principal")

    def test_snapshot_dispatch_rejects_unapproved_motor_before_runtime(self):
        project, task, plan = self._ready_project_plan()
        from scc_core.execution_governance import ExecutionGovernanceStore
        governance = ExecutionGovernanceStore(self.database)
        authorization = governance.authorize(
            project_id=project.project_id, plan_id=plan.plan_id,
            task_id=task.task_id, principal_id="test-principal",
            decision="ALLOW", policy_version="snapshot-policy-v1",
            limits={"allowed_actions": ["code.change"], "allowed_motor_ids": ["motor-a"]},
            expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            request_digest="snapshot-approved-digest",
        )
        coordinator = GovernedDispatchCoordinator(
            store=self.store, runtime=self.runtime, governance=governance,
            policy=DenyPolicy(), execution_enabled=True,
        )
        with self.assertRaisesRegex(AuthorizationError, "does not allow this execution motor"):
            coordinator.dispatch(
                principal_id="test-principal", project_id=project.project_id,
                plan_id=plan.plan_id, task_id=task.task_id, action="code.change",
                payload={"value": "approved payload"}, idempotency_key="snapshot-motor-mismatch",
                authorization_id=authorization.authorization_id,
                authorization_request_digest="snapshot-approved-digest",
                motor_id="motor-b",
            )
        self.assertEqual(self.runtime.submit_calls, 0)

    def test_snapshot_retry_rejects_motor_changed_after_approval(self):
        project, task, plan = self._ready_project_plan()
        from scc_core.execution_governance import ExecutionGovernanceStore
        governance = ExecutionGovernanceStore(self.database)
        authorization = governance.authorize(
            project_id=project.project_id, plan_id=plan.plan_id,
            task_id=task.task_id, principal_id="test-principal",
            decision="ALLOW", policy_version="snapshot-policy-v1",
            limits={"allowed_actions": ["code.change"], "allowed_motor_ids": ["motor-a"]},
            expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            request_digest="snapshot-retry-digest",
        )
        coordinator = GovernedDispatchCoordinator(
            store=self.store, runtime=self.runtime, governance=governance,
            policy=DenyPolicy(), execution_enabled=True,
        )
        kwargs = dict(
            principal_id="test-principal", project_id=project.project_id,
            plan_id=plan.plan_id, task_id=task.task_id, action="code.change",
            payload={"value": "same payload"}, idempotency_key="snapshot-retry-motor",
            authorization_id=authorization.authorization_id,
            authorization_request_digest="snapshot-retry-digest",
        )
        coordinator.dispatch(**kwargs, motor_id="motor-a")
        with self.assertRaisesRegex(AuthorizationError, "does not allow this execution motor"):
            coordinator.dispatch(**kwargs, motor_id="motor-b")
        self.assertEqual(self.runtime.submit_calls, 1)

    def test_dispatch_rejects_preapproval_for_another_snapshot_without_runtime(self):
        project, task, plan = self._ready_project_plan()
        from scc_core.execution_governance import ExecutionGovernanceStore
        governance = ExecutionGovernanceStore(self.database)
        authorization = governance.authorize(
            project_id=project.project_id,
            plan_id=plan.plan_id,
            task_id=task.task_id,
            principal_id="test-principal",
            decision="ALLOW",
            policy_version="snapshot-policy-v1",
            limits={"allowed_actions": ["code.change"]},
            expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            request_digest="snapshot-A-digest",
        )
        coordinator = GovernedDispatchCoordinator(
            store=self.store, runtime=self.runtime, governance=governance,
            policy=AllowPolicy(), execution_enabled=True,
        )
        with self.assertRaises(AuthorizationError):
            coordinator.dispatch(
                principal_id="test-principal", project_id=project.project_id,
                plan_id=plan.plan_id, task_id=task.task_id, action="code.change",
                payload={"value": "payload"}, idempotency_key="snapshot-preapproved-002",
                authorization_id=authorization.authorization_id,
                authorization_request_digest="snapshot-B-digest",
                motor_id="motor-approved",
            )
        self.assertEqual(self.runtime.submit_calls, 0)


    def test_route_c_dispatch_consumes_exact_snapshot_authorization_and_propagates_scope(self):
        from scc_core.execution_governance import ExecutionGovernanceStore

        project, task, plan = self._ready_project_plan()
        governance = ExecutionGovernanceStore(self.database)
        snapshot_digest = "a" * 64
        request_digest = "route-c-request-digest"
        workstreams = ["new-api", "shared-auth"]
        authorization = governance.authorize(
            project_id=project.project_id,
            plan_id=plan.plan_id,
            task_id=task.task_id,
            principal_id="test-principal",
            decision="ALLOW",
            policy_version="route-c-policy-v1",
            limits={
                "allowed_actions": ["code.change"],
                "allowed_motor_ids": ["cayu"],
                "max_tokens": 500,
            },
            expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            request_digest=request_digest,
            snapshot_id="snapshot-route-c-001",
            snapshot_digest_sha256=snapshot_digest,
            authorized_workstream_ids=workstreams,
        )
        policy = DenyPolicy()
        coordinator = GovernedDispatchCoordinator(
            store=self.store,
            runtime=self.runtime,
            governance=governance,
            policy=policy,
            execution_enabled=True,
        )
        operation = coordinator.dispatch(
            principal_id="test-principal",
            project_id=project.project_id,
            plan_id=plan.plan_id,
            task_id=task.task_id,
            action="code.change",
            payload={
                "value": "approved Route C payload",
                "authorization_ref": authorization.authorization_id,
                "snapshot_id": "snapshot-route-c-001",
                "snapshot_digest_sha256": snapshot_digest,
                "authorized_workstream_ids": workstreams,
            },
            idempotency_key="route-c-preapproved-001",
            authorization_id=authorization.authorization_id,
            authorization_request_digest=request_digest,
            motor_id="cayu",
        )

        intent = coordinator.get_intent_for_operation(operation.operation_id)
        self.assertEqual(intent.authorization_id, authorization.authorization_id)
        self.assertEqual(intent.snapshot_id, "snapshot-route-c-001")
        self.assertEqual(intent.approved_snapshot_digest, snapshot_digest)
        self.assertEqual(intent.authorized_workstream_ids, tuple(workstreams))
        self.assertEqual(policy.calls, 0)
        self.assertEqual(self.runtime.submit_calls, 1)
        submitted_payload = self.runtime.last_request.payload
        self.assertEqual(submitted_payload["snapshot_id"], "snapshot-route-c-001")
        self.assertEqual(submitted_payload["snapshot_digest_sha256"], snapshot_digest)
        self.assertEqual(submitted_payload["authorized_workstream_ids"], workstreams)
        with sqlite3.connect(self.database) as connection:
            authorization_count = connection.execute(
                "SELECT COUNT(*) FROM execution_authorizations"
            ).fetchone()[0]
        self.assertEqual(authorization_count, 1)

    def test_route_c_dispatch_rejects_changed_snapshot_or_workstream_scope(self):
        from scc_core.execution_governance import ExecutionGovernanceStore

        project, task, plan = self._ready_project_plan()
        governance = ExecutionGovernanceStore(self.database)
        snapshot_digest = "b" * 64
        authorization = governance.authorize(
            project_id=project.project_id,
            plan_id=plan.plan_id,
            task_id=task.task_id,
            principal_id="test-principal",
            decision="ALLOW",
            policy_version="route-c-policy-v1",
            limits={"allowed_actions": ["code.change"], "allowed_motor_ids": ["cayu"]},
            expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            request_digest="route-c-request-digest",
            snapshot_id="snapshot-route-c-002",
            snapshot_digest_sha256=snapshot_digest,
            authorized_workstream_ids=["new-api", "shared-auth"],
        )
        coordinator = GovernedDispatchCoordinator(
            store=self.store, runtime=self.runtime, governance=governance,
            policy=DenyPolicy(), execution_enabled=True,
        )
        with self.assertRaisesRegex(AuthorizationError, "Snapshot and workstream scope"):
            coordinator.dispatch(
                principal_id="test-principal", project_id=project.project_id,
                plan_id=plan.plan_id, task_id=task.task_id, action="code.change",
                payload={
                    "value": "altered scope",
                    "snapshot_id": "snapshot-route-c-002",
                    "snapshot_digest_sha256": snapshot_digest,
                    "authorized_workstream_ids": ["new-api"],
                },
                idempotency_key="route-c-scope-mismatch",
                authorization_id=authorization.authorization_id,
                authorization_request_digest="route-c-request-digest",
                motor_id="cayu",
            )
        self.assertEqual(self.runtime.submit_calls, 0)

if __name__ == "__main__":
    unittest.main()



def test_cayu_event_projection_is_idempotent_and_rejects_conflicting_replay(tmp_path):
    from scc_core.errors import ConflictError

    store = SQLiteStore(tmp_path / "event-projection.sqlite3")
    project = store.create_project("Event projection")
    task = store.create_task(project.project_id, "Track CAYU execution")
    event = {
        "id": "cayu-event-001",
        "session_id": "cayu-session-001",
        "type": "task.phase.completed",
        "timestamp": "2026-12-25T00:00:00+00:00",
        "payload": {"phase": "implementation", "status": "completed"},
    }
    args = {
        "runtime_execution_id": "cayu-task-001",
        "session_id": "cayu-session-001",
        "sequence": 7,
        "event_id": "cayu-event-001",
        "project_id": project.project_id,
        "task_id": task.task_id,
        "event": event,
    }

    assert store.project_cayu_event(**args) is True
    assert store.project_cayu_event(**args) is False
    assert store.get_cayu_event_checkpoint("cayu-task-001", "cayu-session-001") == 7
    projected = [item for item in store.get_events("project", project.project_id)
                 if item["event_type"] == "cayu.execution_event.projected"]
    assert len(projected) == 1
    assert projected[0]["event_type"] == "cayu.execution_event.projected"
    assert projected[0]["payload"]["event_id"] == "cayu-event-001"

    conflicting = {**args, "event": {**event, "payload": {"phase": "different"}}}
    with pytest.raises(ConflictError, match="replayed with different content"):
        store.project_cayu_event(**conflicting)



def test_cayu_event_reconciler_uses_per_session_checkpoints_and_replays_safely(tmp_path):
    from scc_core.runtime import CayuEventReconciler

    store = SQLiteStore(tmp_path / "event-reconciler.sqlite3")
    project = store.create_project("Reconciler project")
    task = store.create_task(project.project_id, "Observe CAYU task")
    sessions = {
        "session-a": [
            {"sequence": 1, "event": {
                "id": "event-a-1", "session_id": "session-a", "type": "task.started",
                "timestamp": "2026-12-25T00:00:00+00:00", "payload": {"status": "running"},
            }},
            {"sequence": 2, "event": {
                "id": "event-a-2", "session_id": "session-a", "type": "task.completed",
                "timestamp": "2026-12-25T00:01:00+00:00", "payload": {"status": "completed"},
            }},
        ],
        "session-b": [
            {"sequence": 1, "event": {
                "id": "event-b-1", "session_id": "session-b", "type": "task.started",
                "timestamp": "2026-12-25T00:00:30+00:00", "payload": {"status": "running"},
            }},
        ],
    }

    class Transport:
        def list_event_sessions(self, _runtime_id, *, cursor=None, limit=250):
            assert cursor is None
            return {"sessions": [{"session_id": key} for key in sessions], "next_cursor": None}

        def read_events(self, _runtime_id, *, session_id, after_sequence=0, limit=250):
            records = [item for item in sessions[session_id] if item["sequence"] > after_sequence]
            return {
                "task_id": "runtime-task-1",
                "session_id": session_id,
                "after_sequence": after_sequence,
                "next_after_sequence": records[-1]["sequence"] if records else after_sequence,
                "events": records[:limit],
            }

    reconciler = CayuEventReconciler(Transport(), store)
    first = reconciler.reconcile_task(
        runtime_execution_id="runtime-task-1",
        project_id=project.project_id,
        task_id=task.task_id,
    )
    assert first == {"sessions_seen": 2, "events_seen": 3, "events_inserted": 3}
    assert store.get_cayu_event_checkpoint("runtime-task-1", "session-a") == 2
    assert store.get_cayu_event_checkpoint("runtime-task-1", "session-b") == 1

    second = reconciler.reconcile_task(
        runtime_execution_id="runtime-task-1",
        project_id=project.project_id,
        task_id=task.task_id,
    )
    assert second == {"sessions_seen": 2, "events_seen": 0, "events_inserted": 0}
    assert len([item for item in store.get_events("project", project.project_id)
                if item["event_type"] == "cayu.execution_event.projected"]) == 3

def test_real_governed_dispatch_resolves_exact_persisted_snapshot(tmp_path):
    from scc_core.execution_governance import ExecutionGovernanceStore
    from scc_core.opportunity_reconciliation import PersistedSnapshotResolver
    from scc_core.project_context_snapshot import snapshot_digest
    from scc_core.project_context_snapshot_store import ProjectContextSnapshotStore

    database = tmp_path / "dispatch-snapshot-integration.sqlite3"
    store = SQLiteStore(database)
    project = store.create_project("Dispatch Snapshot integration")
    task = store.create_task(project.project_id, "Evaluate governed opportunity")
    director = ProjectDirectorStore(database)
    objective = director.create_objective(project.project_id, "Evaluate opportunity")
    draft = director.create_plan_revision(
        objective.objective_id, [PlannedTask(task.task_id)]
    )
    plan = director.publish_plan_revision(draft.plan_id)

    principal_id = "snapshot-owner"
    idempotency_key = "snapshot-dispatch-integration-001"
    snapshot = {
        "contract": "scc.project_context_snapshot",
        "contract_version": "1.0",
        "snapshot_id": "pcs-dispatch-integration-001",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
        "project": {"project_id": project.project_id, "plan_id": plan.plan_id},
        "request": {
            "principal_id": principal_id,
            "task_id": task.task_id,
            "idempotency_key": idempotency_key,
        },
        "context_items": [],
    }
    snapshot["snapshot_digest"] = snapshot_digest(snapshot)
    ProjectContextSnapshotStore(database).save(snapshot)

    governance = ExecutionGovernanceStore(database)
    authorization = governance.authorize(
        project_id=project.project_id,
        plan_id=plan.plan_id,
        task_id=task.task_id,
        principal_id=principal_id,
        decision="ALLOW",
        policy_version="snapshot-integration-v1",
        limits={
            "allowed_actions": ["opportunity.evaluate"],
            "allowed_motor_ids": ["cayu-opportunity"],
        },
        expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
        request_digest=snapshot["snapshot_digest"],
        snapshot_id=snapshot["snapshot_id"],
        snapshot_digest_sha256=snapshot["snapshot_digest"].removeprefix("sha256:"),
        authorized_workstream_ids=[],
    )
    runtime = CountingRuntime()
    coordinator = GovernedDispatchCoordinator(
        store=store,
        runtime=runtime,
        governance=governance,
        policy=DenyPolicy(),
        execution_enabled=True,
    )
    operation = coordinator.dispatch(
        principal_id=principal_id,
        project_id=project.project_id,
        plan_id=plan.plan_id,
        task_id=task.task_id,
        action="opportunity.evaluate",
        payload={
            "authorization_ref": authorization.authorization_id,
            "project_context_snapshot": snapshot,
            "snapshot_id": snapshot["snapshot_id"],
            "snapshot_digest_sha256": snapshot["snapshot_digest"].removeprefix("sha256:"),
            "authorized_workstream_ids": [],
            "context": {
                "snapshot_id": snapshot["snapshot_id"],
                "snapshot_digest": snapshot["snapshot_digest"],
            },
        },
        idempotency_key=idempotency_key,
        authorization_id=authorization.authorization_id,
        authorization_request_digest=snapshot["snapshot_digest"],
        motor_id="cayu-opportunity",
    )

    intent = coordinator.get_intent_for_operation(operation.operation_id)
    resolved = PersistedSnapshotResolver(str(database))(intent)

    assert resolved == snapshot
    assert intent.approved_snapshot_digest == snapshot["snapshot_digest"].removeprefix("sha256:")
    assert runtime.submit_calls == 1


def test_route_c_dispatch_persists_exact_operation_request_and_immutable_snapshot():
    """The real coordinator must create the durable chain consumed by reconciliation."""
    from scc_core.execution_governance import ExecutionGovernanceStore
    from scc_core.opportunity_reconciliation import PersistedSnapshotResolver
    from scc_core.project_context_snapshot import snapshot_digest
    from scc_core.project_context_snapshot_store import ProjectContextSnapshotStore

    with tempfile.TemporaryDirectory() as temp:
        database = Path(temp) / "scc.sqlite3"
        store = SQLiteStore(database)
        project = store.create_project("Route C persisted dispatch")
        task = store.create_task(project.project_id, "Evaluate opportunity")
        director = ProjectDirectorStore(database)
        objective = director.create_objective(project.project_id, "Evaluate")
        draft = director.create_plan_revision(
            objective.objective_id, [PlannedTask(task.task_id)]
        )
        plan = director.publish_plan_revision(draft.plan_id)

        snapshot = {
            "contract": "scc.project_context_snapshot",
            "version": "1.0",
            "snapshot_id": "snapshot-route-c-persisted-001",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
            "project": {"project_id": project.project_id, "plan_id": plan.plan_id},
            "request": {
                "principal_id": "test-principal",
                "task_id": task.task_id,
                "idempotency_key": "route-c-persisted-001",
            },
            "context": {"approved": True},
        }
        snapshot["snapshot_digest"] = snapshot_digest(snapshot)
        persisted = ProjectContextSnapshotStore(database).save(snapshot)
        assert persisted == snapshot

        governance = ExecutionGovernanceStore(database)
        authorization_request_digest = "authorization-request-digest-001"
        authorization = governance.authorize(
            project_id=project.project_id,
            plan_id=plan.plan_id,
            task_id=task.task_id,
            principal_id="test-principal",
            decision="ALLOW",
            policy_version="route-c-persisted-test-v1",
            limits={
                "allowed_actions": ["opportunity.evaluate"],
                "allowed_motor_ids": ["cayu"],
                "max_tokens": 1000,
            },
            expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            request_digest=authorization_request_digest,
            snapshot_id=snapshot["snapshot_id"],
            snapshot_digest_sha256=snapshot["snapshot_digest"].removeprefix("sha256:"),
            authorized_workstream_ids=["opportunity-assessment"],
        )
        runtime = CountingRuntime()
        coordinator = GovernedDispatchCoordinator(
            store=store,
            runtime=runtime,
            governance=governance,
            execution_enabled=True,
        )
        payload = {
            "project_context_snapshot": snapshot,
            "context": {
                "snapshot_id": snapshot["snapshot_id"],
                "snapshot_digest": snapshot["snapshot_digest"],
            },
            "snapshot_id": snapshot["snapshot_id"],
            "snapshot_digest_sha256": snapshot["snapshot_digest"].removeprefix("sha256:"),
            "authorized_workstream_ids": ["opportunity-assessment"],
        }
        operation = coordinator.dispatch(
            principal_id="test-principal",
            project_id=project.project_id,
            plan_id=plan.plan_id,
            task_id=task.task_id,
            action="opportunity.evaluate",
            payload=payload,
            idempotency_key="route-c-persisted-001",
            authorization_id=authorization.authorization_id,
            authorization_request_digest=authorization_request_digest,
            motor_id="cayu",
        )
        intent = coordinator.get_intent_for_operation(operation.operation_id)

        resolved = PersistedSnapshotResolver(str(database))(intent)
        assert resolved == snapshot
        assert runtime.submit_calls == 1
        with sqlite3.connect(database) as connection:
            authorization_count = connection.execute(
                "SELECT COUNT(*) FROM execution_authorizations"
            ).fetchone()[0]
            link_count = connection.execute(
                "SELECT COUNT(*) FROM dispatch_operation_links WHERE intent_id=?",
                (intent.intent_id,),
            ).fetchone()[0]
        assert authorization_count == 1
        assert link_count == 1


def test_policy_authorized_dispatch_persists_exact_snapshot_scope_without_second_authorization(tmp_path):
    from scc_core.execution_governance import ExecutionGovernanceStore

    database = tmp_path / "route-a-snapshot-dispatch.sqlite3"
    store = SQLiteStore(database)
    project = store.create_project("Route A Snapshot dispatch")
    task = store.create_task(project.project_id, "Execute approved design")
    director = ProjectDirectorStore(database)
    objective = director.create_objective(project.project_id, "Deliver approved design")
    draft = director.create_plan_revision(objective.objective_id, [PlannedTask(task.task_id)])
    plan = director.publish_plan_revision(draft.plan_id)
    governance = ExecutionGovernanceStore(database)
    runtime = CountingRuntime()
    policy = AllowPolicy()
    coordinator = GovernedDispatchCoordinator(
        store=store, runtime=runtime, governance=governance,
        policy=policy, execution_enabled=True,
    )
    import hashlib
    import json
    from scc_core.design_standard import DesignStandardStore

    snapshot_store = DesignStandardStore(database)
    snapshot_id = "route-a-frozen-snapshot-001"
    manifest = {
        "snapshot_id": snapshot_id,
        "project_id": project.project_id,
        "route": "A",
        "revision": 1,
        "design_package": {"baseline": "approved-for-test"},
    }
    snapshot_digest = hashlib.sha256(json.dumps(
        manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")).hexdigest()
    with sqlite3.connect(database) as connection:
        connection.execute(
            """INSERT INTO design_snapshots(
                snapshot_id,project_id,route,revision,digest,manifest_json,
                status,created_by,created_at
            ) VALUES(?,?,?,?,?,?,?,?,?)""",
            (
                snapshot_id, project.project_id, "A", 1, snapshot_digest,
                json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
                "FROZEN", "test-principal", datetime.now(timezone.utc).isoformat(),
            ),
        )
    payload = {
        "value": "AEC calculator implementation",
        "snapshot_id": snapshot_id,
        "snapshot_digest_sha256": snapshot_digest,
        "authorized_workstream_ids": ["calculator-core"],
    }

    operation = coordinator.dispatch(
        principal_id="test-principal",
        project_id=project.project_id,
        plan_id=plan.plan_id,
        task_id=task.task_id,
        action="code.change",
        payload=payload,
        idempotency_key="route-a-snapshot-dispatch-001",
    )

    intent = coordinator.get_intent_for_operation(operation.operation_id)
    authorization = governance.get_authorization(intent.authorization_id)
    assert authorization.snapshot_id == snapshot_id
    assert authorization.snapshot_digest_sha256 == snapshot_digest
    assert authorization.authorized_workstream_ids == ("calculator-core",)
    assert intent.snapshot_id == snapshot_id
    assert intent.approved_snapshot_digest == snapshot_digest
    assert intent.authorized_workstream_ids == ("calculator-core",)
    assert policy.calls == 1
    assert runtime.submit_calls == 1
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM execution_authorizations").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM dispatch_intents").fetchone()[0] == 1


def test_policy_authorized_dispatch_rejects_partial_snapshot_scope_before_runtime(tmp_path):
    database = tmp_path / "route-a-partial-snapshot.sqlite3"
    store = SQLiteStore(database)
    project = store.create_project("Route A partial Snapshot")
    task = store.create_task(project.project_id, "Execute")
    director = ProjectDirectorStore(database)
    objective = director.create_objective(project.project_id, "Deliver")
    draft = director.create_plan_revision(objective.objective_id, [PlannedTask(task.task_id)])
    plan = director.publish_plan_revision(draft.plan_id)
    runtime = CountingRuntime()
    coordinator = GovernedDispatchCoordinator(
        store=store, runtime=runtime, policy=AllowPolicy(), execution_enabled=True,
    )

    with pytest.raises(Exception, match="Snapshot-scoped dispatch requires"):
        coordinator.dispatch(
            principal_id="test-principal", project_id=project.project_id,
            plan_id=plan.plan_id, task_id=task.task_id, action="code.change",
            payload={"snapshot_id": "route-a-incomplete"},
            idempotency_key="route-a-partial-snapshot-001",
        )
    assert runtime.submit_calls == 0



def test_policy_dispatch_rejects_unpersisted_snapshot_before_policy_or_runtime(tmp_path):
    database = tmp_path / "route-a-unpersisted-snapshot.sqlite3"
    store = SQLiteStore(database)
    project = store.create_project("Route A unpersisted Snapshot")
    task = store.create_task(project.project_id, "Execute")
    director = ProjectDirectorStore(database)
    objective = director.create_objective(project.project_id, "Deliver")
    draft = director.create_plan_revision(objective.objective_id, [PlannedTask(task.task_id)])
    plan = director.publish_plan_revision(draft.plan_id)
    runtime = CountingRuntime()
    policy = AllowPolicy()
    coordinator = GovernedDispatchCoordinator(
        store=store, runtime=runtime, policy=policy, execution_enabled=True,
    )

    with pytest.raises(Exception, match="design snapshot not found"):
        coordinator.dispatch(
            principal_id="test-principal", project_id=project.project_id,
            plan_id=plan.plan_id, task_id=task.task_id, action="code.change",
            payload={
                "snapshot_id": "snapshot-does-not-exist",
                "snapshot_digest_sha256": "d" * 64,
                "authorized_workstream_ids": ["calculator-core"],
            },
            idempotency_key="route-a-unpersisted-snapshot-001",
        )

    assert policy.calls == 0
    assert runtime.submit_calls == 0
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM execution_authorizations").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM dispatch_intents").fetchone()[0] == 0
