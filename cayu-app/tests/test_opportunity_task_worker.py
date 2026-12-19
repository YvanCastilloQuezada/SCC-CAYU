from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from cayu import CayuApp, EventType
from cayu.artifacts import LocalArtifactStore
from cayu.sessions import InMemorySessionStore
from cayu.tasks import InMemoryTaskStore, TaskStatus

from agents.opportunity_gpu_registration import register_opportunity_gpu_agents
from environments.local import build_local_environment
from operations import workers
from operations.opportunity_tasks import (
    OPPORTUNITY_INPUT_SCHEMA,
    OPPORTUNITY_TASK_TYPE,
    OpportunityTaskConflict,
    enqueue_scc_authorized_opportunity_evaluation,
    register_opportunity_task_type,
)


def _payload() -> dict[str, object]:
    return {
        "project_id": "PROJECT-1",
        "plan_id": "PLAN-1",
        "scc_task_id": "SCC-TASK-1",
        "request_id": "REQUEST-1",
        "authorization_ref": "SCC-AUTH-1",
        "idea": "Evaluar una oportunidad de servicio.",
        "context": {"sector": "software"},
    }


def _app(tmp_path) -> CayuApp:
    app = CayuApp(
        session_store=InMemorySessionStore(),
        task_store=InMemoryTaskStore(),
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


def test_registers_strict_native_opportunity_task_type(tmp_path):
    app = _app(tmp_path)
    spec = app.get_task_type(OPPORTUNITY_TASK_TYPE)
    assert spec.input_schema == OPPORTUNITY_INPUT_SCHEMA
    assert set(spec.input_schema["required"]) == {
        "project_id", "plan_id", "scc_task_id", "request_id",
        "authorization_ref", "idea", "context",
    }


def test_enqueue_is_idempotent_and_rejects_identity_reuse(tmp_path):
    async def scenario():
        app = _app(tmp_path)
        first = await enqueue_scc_authorized_opportunity_evaluation(app, _payload())
        second = await enqueue_scc_authorized_opportunity_evaluation(app, _payload())
        assert first.id == second.id
        assert first.type == OPPORTUNITY_TASK_TYPE

        changed = {**_payload(), "idea": "Contenido diferente"}
        with pytest.raises(OpportunityTaskConflict):
            await enqueue_scc_authorized_opportunity_evaluation(app, changed)

    asyncio.run(scenario())


def test_worker_runs_workflow_and_completes_task_under_worker_lease(tmp_path, monkeypatch):
    async def scenario():
        app = _app(tmp_path)
        payload = _payload()
        task = await enqueue_scc_authorized_opportunity_evaluation(app, payload)

        monkeypatch.setenv("SCC_OPC_GPU3060_BASE_URL", "http://127.0.0.1:11810/v1")
        monkeypatch.setenv("SCC_OPC_GPU3060_MODEL", "test-gemma-12b")
        monkeypatch.setenv("SCC_OPC_GPU_A400_BASE_URL", "http://127.0.0.1:11811/v1")
        monkeypatch.setenv("SCC_OPC_GPU_A400_MODEL", "test-gemma-e2b")
        register_opportunity_gpu_agents(app)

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
                        "project_id": payload["project_id"],
                        "plan_id": payload["plan_id"],
                        "scc_task_id": payload["scc_task_id"],
                        "request_id": payload["request_id"],
                        "artifact_id": "art-test",
                        "human_decision_required": True,
                    },
                )

        monkeypatch.setattr(workers, "OpportunityEvaluationWorkflow", FakeWorkflow)
        handled = await workers._run_opportunity_worker(
            app,
            asyncio.Event(),
            max_tasks=1,
            recover_abandoned=False,
        )
        stored = await app.task_store.load_task(task.id)
        assert handled == 1
        assert stored is not None
        assert stored.status == TaskStatus.COMPLETED
        assert observed["request"]["task_id"] == task.id
        assert observed["session_id"] == f"opportunity-workflow-{task.id}"
        assert observed["environment_name"] == "local"
        assert observed["artifact_store"] is app.get_environment("local").environment.artifact_store

    asyncio.run(scenario())
