from __future__ import annotations

import asyncio
from types import SimpleNamespace

from opc_agents.opportunity_digest import opportunity_request_digest
from operations.opportunity_dispatch import submit_opportunity_evaluation
from operations.opportunity_tasks import OPPORTUNITY_EVALUATION_TASK


class FakeDispatchClient:
    def __init__(self, state="PREPARED"):
        self.intent = {
            "intent_id": "intent-1",
            "authorization_id": "auth-1",
            "project_id": "project-1",
            "plan_id": "plan-1",
            "task_id": "scc-task-1",
            "request_digest": None,
            "snapshot_id": "snapshot-c10-1",
            "approved_snapshot_digest": "a" * 64,
            "authorized_workstream_ids": ["new-api", "shared-auth"],
            "state": state,
            "runtime_name": None,
            "runtime_execution_id": None,
        }
        self.calls = []

    async def get_intent(self, intent_id):
        self.calls.append(("get", intent_id))
        return dict(self.intent)

    async def claim_intent(self, intent_id, *, worker_id, lease_seconds):
        self.calls.append(("claim", intent_id, worker_id, lease_seconds))
        return {"fencing_token": 4}

    async def claim_submission_recovery(self, intent_id, *, worker_id, lease_seconds):
        self.calls.append(("recover", intent_id, worker_id, lease_seconds))
        return {"fencing_token": 5}

    async def mark_submission_started(self, intent_id, *, worker_id, fencing_token):
        self.calls.append(("started", intent_id, worker_id, fencing_token))
        return {"state": "SUBMISSION_STARTED"}

    async def record_runtime_submission(
        self, intent_id, *, worker_id, fencing_token, runtime_name, runtime_execution_id, status
    ):
        self.calls.append(("record", intent_id, worker_id, fencing_token, runtime_name, runtime_execution_id, status))
        self.intent.update(
            state="SUBMITTED",
            runtime_name=runtime_name,
            runtime_execution_id=runtime_execution_id,
        )
        return dict(self.intent)


class FakeTaskStore:
    def __init__(self):
        self.tasks = {}

    async def load_task(self, task_id):
        return self.tasks.get(task_id)


class FakeApp:
    def __init__(self):
        self.task_store = FakeTaskStore()
        self.created = []

    async def create_task(self, request):
        self.created.append(request)
        task = SimpleNamespace(
            id=request.task_id,
            type=request.type,
            input=dict(request.input),
        )
        self.task_store.tasks[task.id] = task
        return task


def valid_request():
    request = {
        "project_id": "project-1",
        "plan_id": "plan-1",
        "scc_task_id": "scc-task-1",
        "request_id": "request-1",
        "authorization_ref": "auth-1",
        "dispatch_intent_ref": "intent-1",
        "idea": "Evaluate a new service",
        "context": {"sector": "software", "snapshot_id": "pcs-1", "snapshot_digest": "sha256:" + "a" * 64},
        "snapshot_id": "snapshot-c10-1",
        "snapshot_digest_sha256": "a" * 64,
        "authorized_workstream_ids": ["new-api", "shared-auth"],
    }
    request["request_digest"] = opportunity_request_digest(request)
    return request


def test_dispatch_bridge_creates_one_native_cayu_task_and_records_exact_identity():
    async def exercise():
        app = FakeApp()
        client = FakeDispatchClient()
        request = valid_request()
        client.intent["request_digest"] = request["request_digest"]
        task = await submit_opportunity_evaluation(
            app, request=request, scc_dispatch_client=client, worker_id="bridge-1"
        )
        assert task.id == "scc-opportunity-intent-1"
        assert task.type == OPPORTUNITY_EVALUATION_TASK
        assert task.input["dispatch_intent_ref"] == "intent-1"
        assert task.input["snapshot_id"] == "snapshot-c10-1"
        assert task.input["snapshot_digest_sha256"] == "a" * 64
        assert task.input["authorized_workstream_ids"] == ["new-api", "shared-auth"]
        assert len(app.created) == 1
        assert client.calls == [
            ("get", "intent-1"),
            ("claim", "intent-1", "bridge-1", 90),
            ("started", "intent-1", "bridge-1", 4),
            ("record", "intent-1", "bridge-1", 4, "cayu", "scc-opportunity-intent-1", "QUEUED"),
        ]
    asyncio.run(exercise())


def test_dispatch_bridge_recovers_existing_task_without_creating_a_duplicate():
    async def exercise():
        app = FakeApp()
        client = FakeDispatchClient(state="SUBMISSION_STARTED")
        request = valid_request()
        client.intent["request_digest"] = request["request_digest"]
        task_id = "scc-opportunity-intent-1"
        expected_input = {
            "project_id": request["project_id"],
            "plan_id": request["plan_id"],
            "scc_task_id": request["scc_task_id"],
            "request_id": request["request_id"],
            "authorization_ref": request["authorization_ref"],
            "dispatch_intent_ref": request["dispatch_intent_ref"],
            "request_digest": request["request_digest"],
            "idea": request["idea"],
            "context": request["context"],
            "snapshot_id": request["snapshot_id"],
            "snapshot_digest_sha256": request["snapshot_digest_sha256"],
            "authorized_workstream_ids": request["authorized_workstream_ids"],
        }
        existing = SimpleNamespace(
            id=task_id, type=OPPORTUNITY_EVALUATION_TASK, input=expected_input
        )
        app.task_store.tasks[task_id] = existing
        task = await submit_opportunity_evaluation(
            app, request=request, scc_dispatch_client=client, worker_id="recovery-1"
        )
        assert task is existing
        assert app.created == []
        assert ("recover", "intent-1", "recovery-1", 90) in client.calls
    asyncio.run(exercise())


def test_dispatch_bridge_recovers_after_scc_reserved_identity_before_task_creation():
    async def exercise():
        app = FakeApp()
        client = FakeDispatchClient(state="SUBMITTED")
        request = valid_request()
        task_id = "scc-opportunity-intent-1"
        client.intent.update(
            request_digest=request["request_digest"],
            runtime_name="cayu",
            runtime_execution_id=task_id,
        )
        task = await submit_opportunity_evaluation(
            app, request=request, scc_dispatch_client=client, worker_id="bridge-recovery"
        )
        assert task.id == task_id
        assert len(app.created) == 1
        assert client.calls == [("get", "intent-1")]
    asyncio.run(exercise())


def test_dispatch_bridge_rejects_changed_payload_before_claiming():
    async def exercise():
        app = FakeApp()
        client = FakeDispatchClient()
        request = valid_request()
        client.intent["request_digest"] = request["request_digest"]
        request["idea"] = "tampered"
        try:
            await submit_opportunity_evaluation(
                app, request=request, scc_dispatch_client=client, worker_id="bridge-1"
            )
        except RuntimeError as exc:
            assert "does not match" in str(exc)
        else:
            raise AssertionError("Modified opportunity payload must be rejected")
        assert client.calls == []
        assert app.created == []
    asyncio.run(exercise())


def test_dispatch_bridge_reclaims_expired_claimed_intent_without_changing_task_identity():
    async def exercise():
        app = FakeApp()
        client = FakeDispatchClient(state="CLAIMED")
        request = valid_request()
        client.intent["request_digest"] = request["request_digest"]
        task = await submit_opportunity_evaluation(
            app, request=request, scc_dispatch_client=client, worker_id="recovery-claimed"
        )
        assert task.id == "scc-opportunity-intent-1"
        assert task.type == OPPORTUNITY_EVALUATION_TASK
        assert ("claim", "intent-1", "recovery-claimed", 90) in client.calls
        assert ("recover", "intent-1", "recovery-claimed", 90) not in client.calls
        assert len(app.created) == 1

    asyncio.run(exercise())
