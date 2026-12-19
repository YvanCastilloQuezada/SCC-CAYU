from __future__ import annotations

import asyncio
import hashlib
import json
import os

import pytest
import integrations.ipc_server as ipc_server

from cayu import CayuApp
from cayu.artifacts import LocalArtifactStore
from cayu.resource_access import ResourceAccessDenied
from cayu.sessions import InMemorySessionStore
from cayu.tasks import InMemoryTaskStore

from configuration.access import build_scc_ipc_resource_access_policy
from environments.local import build_local_environment
from operations.opportunity_tasks import (
    OPPORTUNITY_TASK_TYPE,
    canonical_scc_operation_digest,
    register_opportunity_task_type,
)
from integrations.ipc_server import (
    PROTOCOL,
    PROTOCOL_VERSION,
    _cleanup_socket,
    dispatch_request,
    start_ipc_server,
)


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


def _submission() -> dict[str, object]:
    request = {
        "project_id": "PROJECT-IPC",
        "plan_id": "PLAN-IPC",
        "scc_task_id": "SCC-TASK-IPC",
        "request_id": "REQUEST-IPC",
        "authorization_ref": "SCC-AUTH-IPC",
        "idea": "Evaluar una oportunidad por IPC.",
        "context": {"channel": "unix"},
    }
    identity = {
        "operation_id": "OPERATION-IPC",
        "project_id": request["project_id"],
        "task_id": request["scc_task_id"],
        "actor_id": "scc-actor-ipc",
        "action": "opportunity.evaluate",
    }
    return {
        **identity,
        "payload_digest": canonical_scc_operation_digest(identity, request),
        "payload": request,
    }


def _request(operation: str, payload: dict[str, object]) -> dict[str, object]:
    return {
        "protocol": PROTOCOL,
        "version": PROTOCOL_VERSION,
        "operation": operation,
        "payload": payload,
    }


def test_ipc_health_and_protocol_errors(tmp_path, monkeypatch):
    monkeypatch.setattr(
        ipc_server,
        "preflight_opportunity_gpu_targets",
        lambda: {"gpu3060": "gemma-12b", "gpu_a400": "gemma-e2b"},
    )

    async def scenario():
        app = _app(tmp_path)
        health = await dispatch_request(
            app, _request("health", {}), peer_uid=os.getuid(), allowed_uid=os.getuid()
        )
        assert health["ok"] is True
        assert health["result"]["task_type"] == OPPORTUNITY_TASK_TYPE
        assert health["result"]["gpu_models"] == {
            "gpu3060": "gemma-12b",
            "gpu_a400": "gemma-e2b",
        }

        wrong_protocol = await dispatch_request(
            app,
            {"protocol": "other", "version": 1, "operation": "health", "payload": {}},
            peer_uid=os.getuid(),
            allowed_uid=os.getuid(),
        )
        assert wrong_protocol["error_code"] == "INVALID_PROTOCOL"

        wrong_uid = await dispatch_request(
            app, _request("health", {}), peer_uid=os.getuid() + 1, allowed_uid=os.getuid()
        )
        assert wrong_uid["error_code"] == "OPERATION_NOT_ALLOWED"

    asyncio.run(scenario())


def test_ipc_submit_and_inspect_bind_project_and_scc_identity(tmp_path):
    async def scenario():
        app = _app(tmp_path)
        submission = _submission()
        submitted = await dispatch_request(
            app,
            _request("submit_task", submission),
            peer_uid=os.getuid(),
            allowed_uid=os.getuid(),
        )
        assert submitted["ok"] is True
        runtime_id = submitted["result"]["runtime_execution_id"]

        inspect_payload = {
            "runtime_execution_id": runtime_id,
            "project_id": submission["project_id"],
            "operation_id": submission["operation_id"],
            "task_id": submission["task_id"],
            "actor_id": submission["actor_id"],
        }
        inspected = await dispatch_request(
            app,
            _request("inspect_task", inspect_payload),
            peer_uid=os.getuid(),
            allowed_uid=os.getuid(),
        )
        assert inspected["ok"] is True
        assert inspected["result"]["status"] == "pending"
        assert inspected["result"]["operation_id"] == submission["operation_id"]

        extra_field = await dispatch_request(
            app,
            _request("inspect_task", {**inspect_payload, "unexpected": True}),
            peer_uid=os.getuid(),
            allowed_uid=os.getuid(),
        )
        assert extra_field["error_code"] == "INVALID_PAYLOAD"

        mismatched = await dispatch_request(
            app,
            _request("inspect_task", {**inspect_payload, "actor_id": "other-actor"}),
            peer_uid=os.getuid(),
            allowed_uid=os.getuid(),
        )
        assert mismatched["error_code"] == "TASK_NOT_FOUND"

        cross_project = await dispatch_request(
            app,
            _request("inspect_task", {**inspect_payload, "project_id": "PROJECT-OTHER"}),
            peer_uid=os.getuid(),
            allowed_uid=os.getuid(),
        )
        assert cross_project["error_code"] == "TASK_NOT_FOUND"

    asyncio.run(scenario())


def test_ipc_read_artifact_returns_task_bound_verified_bytes(tmp_path):
    async def scenario():
        from types import SimpleNamespace
        from cayu.artifacts import ArtifactScope

        app = _app(tmp_path)
        submission = _submission()
        request_data = submission["payload"]
        content = json.dumps(
            {
                "contract": "scc.opportunity.evaluation.v1",
                "project_id": request_data["project_id"],
                "plan_id": request_data["plan_id"],
                "scc_task_id": request_data["scc_task_id"],
                "request_id": request_data["request_id"],
                "authorization_ref": request_data["authorization_ref"],
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        content_digest = hashlib.sha256(content).hexdigest()
        artifact_store = app.get_environment("local").environment.artifact_store
        artifact_id = "art_" + "1" * 32
        await artifact_store.put_bytes(
            content,
            artifact_id=artifact_id,
            filename="opportunity-dossier.json",
            content_type="application/json",
            scope=ArtifactScope.ENVIRONMENT,
            environment_name="local",
            agent_name="scc-opportunity-evaluation",
            metadata={
                "contract": "scc.opportunity.evaluation.v1",
                "project_id": request_data["project_id"],
                "plan_id": request_data["plan_id"],
                "scc_task_id": request_data["scc_task_id"],
                "request_id": request_data["request_id"],
                "dossier_digest_sha256": "a" * 64,
                "content_digest_sha256": content_digest,
                "verification_status": "VERIFIED",
                "human_decision_required": True,
            },
        )
        receipt = {
            "receipt_contract": "scc.opportunity.dossier.receipt.v1",
            "project_id": request_data["project_id"],
            "plan_id": request_data["plan_id"],
            "scc_task_id": request_data["scc_task_id"],
            "request_id": request_data["request_id"],
            "authorization_ref": request_data["authorization_ref"],
            "task_id": "runtime-ipc-test",
            "artifact_store_id": artifact_store.id,
            "artifact_id": artifact_id,
            "dossier_digest_sha256": "a" * 64,
            "content_digest_sha256": content_digest,
            "readback_verified": True,
            "verification_status": "VERIFIED",
            "delivery_status": "PUBLISHED",
            "human_decision_required": True,
            "funding_authorized": False,
            "external_side_effects_allowed": False,
        }
        scc = {
            "project_id": submission["project_id"],
            "operation_id": submission["operation_id"],
            "task_id": submission["task_id"],
            "actor_id": submission["actor_id"],
            "action": submission["action"],
            "payload_digest": submission["payload_digest"],
        }
        task = SimpleNamespace(
            id="runtime-ipc-test",
            type=OPPORTUNITY_TASK_TYPE,
            status=SimpleNamespace(value="completed"),
            input={"scc": scc, "request": request_data},
            result={
                "status": "READY_FOR_SCC_REVIEW",
                "project_id": submission["project_id"],
                "operation_id": submission["operation_id"],
                "task_id": submission["task_id"],
                "actor_id": submission["actor_id"],
                "payload_digest": submission["payload_digest"],
                "receipt": receipt,
            },
        )

        class FakeTasks:
            async def load(self, task_id):
                return task if task_id == task.id else None

        class FakeApp:
            async def access(self, subject):
                assert subject == f"scc-service:{submission['project_id']}"
                return SimpleNamespace(tasks=FakeTasks())

            def get_environment(self, name):
                assert name == "local"
                return SimpleNamespace(environment=SimpleNamespace(artifact_store=artifact_store))

        response = await dispatch_request(
            FakeApp(),
            _request(
                "read_artifact",
                {
                    "runtime_execution_id": task.id,
                    "project_id": submission["project_id"],
                    "operation_id": submission["operation_id"],
                    "task_id": submission["task_id"],
                    "actor_id": submission["actor_id"],
                    "artifact_id": artifact_id,
                },
            ),
            peer_uid=os.getuid(),
            allowed_uid=os.getuid(),
        )
        assert response["ok"] is True
        result = response["result"]
        assert result["content_digest_sha256"] == content_digest
        assert result["dossier_digest_sha256"] == "a" * 64
        assert result["action"] == submission["action"]
        assert result["payload_digest"] == submission["payload_digest"]
        assert __import__("base64").b64decode(result["content_base64"]) == content

    asyncio.run(scenario())


def test_unix_socket_server_reuses_supplied_app_instance(tmp_path, monkeypatch):
    monkeypatch.setattr(
        ipc_server,
        "preflight_opportunity_gpu_targets",
        lambda: {"gpu3060": "gemma-12b", "gpu_a400": "gemma-e2b"},
    )

    async def scenario():
        app = _app(tmp_path)
        path = tmp_path / "cayu.sock"
        server, inode = await start_ipc_server(app, path, allowed_uid=os.getuid())
        try:
            reader, writer = await asyncio.open_unix_connection(str(path))
            writer.write(
                json.dumps(_request("health", {}), separators=(",", ":")).encode() + b"\n"
            )
            await writer.drain()
            response = json.loads(await asyncio.wait_for(reader.readline(), timeout=2))
            assert response["ok"] is True
            assert response["result"]["status"] == "ok"
            writer.close()
            await writer.wait_closed()
        finally:
            server.close()
            await server.wait_closed()
            _cleanup_socket(path, inode)

    asyncio.run(scenario())


def test_socket_path_must_be_absolute(tmp_path):
    async def scenario():
        app = _app(tmp_path)
        with pytest.raises(ValueError):
            await start_ipc_server(app, "relative.sock", allowed_uid=os.getuid())

    asyncio.run(scenario())
