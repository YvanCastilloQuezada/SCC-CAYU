from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scc_core.execution_governance import ExecutionGovernanceStore
from scc_core.motor_registry import MotorRegistry
from scc_core.planning import PlannedTask
from scc_core.project_director import ProjectDirectorStore
from scc_core.store import SQLiteStore
from scc_core.workload_auth import issue_workload_token


SECRET = "trace-context-cross-process-secret-32-bytes"
BEARER = "trace-context-cross-process-bearer-32-bytes"
TRACEPARENT = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"


def _wait_for_health(url: str, process: subprocess.Popen, timeout: float = 10.0) -> None:
    deadline = time.monotonic() + timeout
    last_error = None
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AssertionError(f"SCC server exited early with code {process.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=0.5) as response:
                if response.status == 200:
                    return
        except (OSError, urllib.error.URLError) as exc:
            last_error = exc
            time.sleep(0.05)
    raise AssertionError(f"SCC server did not become healthy: {last_error}")


def test_durable_trace_context_is_read_by_authenticated_independent_scc_process(tmp_path):
    database = tmp_path / "scc-trace-context.sqlite3"
    core = SQLiteStore(database)
    project = core.create_project("Durable trace-context cross-process test")
    task = core.create_task(project.project_id, "Trace-context governed task")
    director = ProjectDirectorStore(database)
    objective = director.create_objective(project.project_id, "Preserve distributed causality")
    plan = director.create_plan_revision(
        objective.objective_id, [PlannedTask(task.task_id)]
    )
    published = director.publish_plan_revision(plan.plan_id)
    governance = ExecutionGovernanceStore(database)
    authorization = governance.authorize(
        project_id=project.project_id,
        plan_id=published.plan_id,
        task_id=task.task_id,
        principal_id="operator:trace-e2e",
        decision="ALLOW",
        policy_version="trace-context-e2e-v1",
        limits={},
        expires_at=(datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
        request_digest="trace-context-request-digest",
    )
    intent, created = governance.create_intent(
        authorization.authorization_id,
        idempotency_key="trace-context-cross-process",
        request_digest="trace-context-request-digest",
    )
    assert created is True
    assert governance.capture_trace_context(intent.intent_id, TRACEPARENT) == TRACEPARENT

    MotorRegistry(database).bootstrap_motor_binding(
        "cayu-028", "cayu-0.28.0", "scc-workloads", "cayu-worker",
        created_by="operator:trace-e2e",
    )
    key_config = {
        "cayu-key": {
            "secret": SECRET,
            "issuer": "scc-workloads",
            "principal_id": "cayu-worker",
            "motor_id": "cayu-028",
            "permissions": ["execution:worker"],
        }
    }
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]

    environment = os.environ.copy()
    environment.update({
        "SCC_DATABASE_PATH": str(database),
        "SCC_API_BEARER_TOKEN": BEARER,
        "SCC_WORKLOAD_TOKEN_KEYS": json.dumps(key_config),
        "SCC_WORKLOAD_TOKEN_AUDIENCE": "scc-workload-api",
        "SCC_E2E_PORT": str(port),
    })
    source_root = str(Path(__file__).resolve().parents[1] / "src")
    environment["PYTHONPATH"] = source_root + os.pathsep + environment.get("PYTHONPATH", "")
    server_code = """
import os
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer, make_server
from scc_core.server import create_deployment_app

class ThreadingWSGIServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True

server = make_server(
    "127.0.0.1", int(os.environ["SCC_E2E_PORT"]),
    create_deployment_app(), server_class=ThreadingWSGIServer,
)
server.serve_forever()
"""
    process = subprocess.Popen(
        [sys.executable, "-c", server_code],
        env=environment,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    base_url = f"http://127.0.0.1:{port}"
    try:
        _wait_for_health(base_url + "/healthz", process)

        def read_trace_context(workload_token: str | None) -> tuple[int, dict]:
            headers = {"Authorization": f"Bearer {BEARER}", "Accept": "application/json"}
            if workload_token is not None:
                headers["X-SCC-Workload-Token"] = workload_token
            request = urllib.request.Request(
                base_url + f"/v1/execution-dispatch-intents/{intent.intent_id}/trace-context",
                headers=headers,
                method="GET",
            )
            try:
                with urllib.request.urlopen(request, timeout=2) as response:
                    return response.status, json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                return exc.code, json.loads(exc.read().decode("utf-8"))

        # The service bearer alone is insufficient: the trace read is workload-scoped.
        denied_status, _ = read_trace_context(None)
        assert denied_status == 403

        token = issue_workload_token(
            key_id="cayu-key",
            secret=SECRET,
            issuer="scc-workloads",
            principal_id="cayu-worker",
            motor_id="cayu-028",
        )
        status, record = read_trace_context(token)
        assert status == 200
        assert record == {"intent_id": intent.intent_id, "traceparent": TRACEPARENT}

        # Readback through the independent HTTP process must not mutate the intent.
        persisted = governance.get_intent(intent.intent_id)
        assert persisted.intent_id == intent.intent_id
        assert governance.get_trace_context(intent.intent_id) == TRACEPARENT
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
