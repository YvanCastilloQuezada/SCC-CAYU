from __future__ import annotations

import asyncio
import hashlib
import json
from types import SimpleNamespace

import pytest

from cayu import CayuApp, EventType
from cayu.artifacts import LocalArtifactStore
from cayu.resource_access import ResourceAccessDenied
from cayu.sessions import InMemorySessionStore
from cayu.tasks import InMemoryTaskStore, TaskStatus

from agents.opportunity_gpu_registration import register_opportunity_gpu_agents
from configuration.access import build_scc_ipc_resource_access_policy
from environments.local import build_local_environment
from operations import workers
from operations.opportunity_tasks import (
    OPPORTUNITY_INPUT_SCHEMA,
    OPPORTUNITY_TASK_TYPE,
    OpportunityTaskConflict,
    canonical_scc_operation_digest,
    enqueue_scc_authorized_opportunity_evaluation,
    register_opportunity_task_type,
)


def _request_payload() -> dict[str, object]:
    return {
        "project_id": "PROJECT-1",
        "plan_id": "PLAN-1",
        "scc_task_id": "SCC-TASK-1",
        "request_id": "REQUEST-1",
        "authorization_ref": "SCC-AUTH-1",
        "idea": "Evaluar una oportunidad de servicio.",
        "context": {"sector": "software"},
    }


def _submission() -> dict[str, object]:
    request = _request_payload()
    identity = {
        "operation_id": "OPERATION-1",
        "project_id": request["project_id"],
        "task_id": request["scc_task_id"],
        "actor_id": "scc-actor-1",
        "action": "opportunity.evaluate",
    }
    return {
        **identity,
        "payload_digest": canonical_scc_operation_digest(identity, request),
        "payload": request,
    }


def test_payload_digest_matches_scc_operation_request_contract():
    submission = _submission()
    expected_payload = {
        "project_id": submission["project_id"],
        "task_id": submission["task_id"],
        "actor_id": submission["actor_id"],
        "action": submission["action"],
        "payload": submission["payload"],
    }
    encoded = json.dumps(
        expected_payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    assert submission["payload_digest"] == hashlib.sha256(encoded).hexdigest()


def test_opportunity_request_requires_context():
    request = _request_payload()
    del request["context"]
    with pytest.raises(ValueError, match="missing opportunity request fields"):
        canonical_scc_operation_digest(_submission(), request)


def _app(tmp_path) -> CayuApp:
    app = CayuApp(
        session_store=InMemorySessionStore(),
        task_store=InMemoryTaskStore(),
        resource_access_policy=build_scc_ipc_resource_access_policy(),
        enable_logging=False,
    )
    register_opportunity_task_type(app)
    environment = build_local_environment(
        artifact_store=LocalArtifactStore(tmp_path / "artifacts"),
        knowledge_store=None,
        knowledge_scope=None,
    )
    assert environment is not None
    app.register_environment(environment, default=True)
    return app


async def _project_access(app: CayuApp, project_id: str):
    return await app.access(f"scc-service:{project_id}")


def test_registers_strict_native_opportunity_task_type(tmp_path):
    app = _app(tmp_path)
    spec = app.get_task_type(OPPORTUNITY_TASK_TYPE)
    assert spec.input_schema == OPPORTUNITY_INPUT_SCHEMA
    assert set(spec.input_schema["required"]) == {"scc", "request"}


def test_enqueue_is_idempotent_and_rejects_identity_reuse(tmp_path):
    async def scenario():
        app = _app(tmp_path)
        access = await _project_access(app, "PROJECT-1")
        first = await enqueue_scc_authorized_opportunity_evaluation(access, _submission())
        second = await enqueue_scc_authorized_opportunity_evaluation(access, _submission())
        assert first.id == second.id
        assert first.type == OPPORTUNITY_TASK_TYPE
        assert first.input["scc"]["operation_id"] == "OPERATION-1"

        changed = _submission()
        changed["payload"] = {**_request_payload(), "idea": "Contenido diferente"}
        with pytest.raises(ValueError):
            await enqueue_scc_authorized_opportunity_evaluation(access, changed)

        same_identity_new_digest = _submission()
        same_identity_new_digest["payload"] = {
            **_request_payload(),
            "idea": "Contenido diferente",
        }
        same_identity_new_digest["payload_digest"] = canonical_scc_operation_digest(
            same_identity_new_digest,
            same_identity_new_digest["payload"],
        )
        with pytest.raises(OpportunityTaskConflict):
            await enqueue_scc_authorized_opportunity_evaluation(access, same_identity_new_digest)

    asyncio.run(scenario())


def test_cayu_scoped_access_is_project_isolated(tmp_path):
    async def scenario():
        app = _app(tmp_path)
        access_one = await _project_access(app, "PROJECT-1")
        task = await enqueue_scc_authorized_opportunity_evaluation(access_one, _submission())
        access_two = await _project_access(app, "PROJECT-2")
        with pytest.raises(ResourceAccessDenied):
            await access_two.tasks.load(task.id)

    asyncio.run(scenario())


def test_worker_runs_workflow_and_completes_task_under_worker_lease(tmp_path, monkeypatch):
    async def scenario():
        app = _app(tmp_path)
        submission = _submission()
        access = await _project_access(app, "PROJECT-1")
        task = await enqueue_scc_authorized_opportunity_evaluation(access, submission)

        monkeypatch.setenv("SCC_OPC_GPU3060_BASE_URL", "http://127.0.0.1:11810/v1")
        monkeypatch.setenv("SCC_OPC_GPU3060_MODEL", "test-gemma-12b")
        monkeypatch.setenv("SCC_OPC_GPU_A400_BASE_URL", "http://127.0.0.1:11811/v1")
        monkeypatch.setenv("SCC_OPC_GPU_A400_MODEL", "test-gemma-e2b")
        register_opportunity_gpu_agents(app)
        monkeypatch.setattr(
            workers,
            "preflight_opportunity_gpu_targets",
            lambda: {"gpu3060": "test-gemma-12b", "gpu_a400": "test-gemma-e2b"},
        )

        observed: dict[str, object] = {}

        class FakeWorkflow:
            def __init__(self, app, *, request, artifact_store, environment_name):
                observed["request"] = dict(request)
                observed["artifact_store"] = artifact_store
                observed["environment_name"] = environment_name

            async def execute(self, session_id):
                observed["session_id"] = session_id
                yield SimpleNamespace(
                    type=EventType.WORKFLOW_COMPLETED,
                    payload={
                        "status": "READY_FOR_SCC_REVIEW",
                        "project_id": submission["project_id"],
                        "plan_id": submission["payload"]["plan_id"],
                        "scc_task_id": submission["task_id"],
                        "request_id": submission["payload"]["request_id"],
                        "artifact_id": "art-test",
                        "human_decision_required": True,
                    },
                )

        monkeypatch.setattr(workers, "OpportunityEvaluationWorkflow", FakeWorkflow)
        handled = await workers._run_opportunity_worker(
            app,
            asyncio.Event(),
            max_tasks=1,
            recover_abandoned=True,
        )
        stored = await app.task_store.load_task(task.id)
        assert handled == 1
        assert stored is not None
        assert stored.status == TaskStatus.COMPLETED, f"task.error={stored.error!r}; task.result={stored.result!r}"
        assert observed["request"]["task_id"] == task.id
        assert observed["session_id"] == f"opportunity-workflow-{task.id}"
        assert observed["environment_name"] == "local"
        assert observed["artifact_store"] is app.get_environment("local").environment.artifact_store
        assert stored.result["operation_id"] == "OPERATION-1"
        assert stored.result["payload_digest"] == submission["payload_digest"]

    asyncio.run(scenario())
