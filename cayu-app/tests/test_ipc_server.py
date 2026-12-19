from __future__ import annotations

import asyncio
import json
import os

import pytest

from cayu import CayuApp
from cayu.artifacts import LocalArtifactStore
from cayu.resource_access import ResourceAccessDenied
from cayu.sessions import InMemorySessionStore
from cayu.tasks import InMemoryTaskStore

from configuration.access import build_scc_ipc_resource_access_policy
from environments.local import build_local_environment
from operations.opportunity_tasks import (
    OPPORTUNITY_TASK_TYPE,
    canonical_request_digest,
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
    return {
        "operation_id": "OPERATION-IPC",
        "project_id": request["project_id"],
        "task_id": request["scc_task_id"],
        "actor_id": "scc-actor-ipc",
        "action": "opportunity.evaluate",
        "payload_digest": canonical_request_digest(request),
        "payload": request,
    }


def _request(operation: str, payload: dict[str, object]) -> dict[str, object]:
    return {
        "protocol": PROTOCOL,
        "version": PROTOCOL_VERSION,
        "operation": operation,
        "payload": payload,
    }


def test_ipc_health_and_protocol_errors(tmp_path):
    async def scenario():
        app = _app(tmp_path)
        health = await dispatch_request(
            app, _request("health", {}), peer_uid=os.getuid(), allowed_uid=os.getuid()
        )
        assert health["ok"] is True
        assert health["result"]["task_type"] == OPPORTUNITY_TASK_TYPE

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


def test_unix_socket_server_reuses_supplied_app_instance(tmp_path):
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
