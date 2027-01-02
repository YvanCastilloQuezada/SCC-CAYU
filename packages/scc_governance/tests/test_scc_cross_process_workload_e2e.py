from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from scc_core.motor_registry import MotorRegistry
from scc_core.workload_auth import issue_workload_token


SECRET = "cross-process-test-secret-with-at-least-32-bytes"
BEARER = "cross-process-api-bearer-token-with-32-bytes"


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


def test_separate_scc_process_authenticates_real_workload_http_requests(tmp_path):
    database = tmp_path / "scc.sqlite3"
    MotorRegistry(database).bootstrap_motor_binding(
        "cayu-028", "cayu-0.28.0", "scc-workloads", "cayu-worker",
        created_by="operator:e2e-test",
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

    # Bind an ephemeral local port, then release it for the independent process.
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

        def claim(token: str | None) -> int:
            headers = {"Authorization": f"Bearer {BEARER}", "Content-Type": "application/json"}
            if token is not None:
                headers["X-SCC-Workload-Token"] = token
            request = urllib.request.Request(
                base_url + "/v1/execution-dispatch-intents/nonexistent-e2e-intent/claim",
                data=b'{"lease_seconds":30}',
                headers=headers,
                method="POST",
            )
            try:
                with urllib.request.urlopen(request, timeout=2) as response:
                    return response.status
            except urllib.error.HTTPError as exc:
                return exc.code

        # A wrong workload credential is rejected by the independently running SCC process.
        assert claim("not.a.valid.token") == 403

        token = issue_workload_token(
            key_id="cayu-key",
            secret=SECRET,
            issuer="scc-workloads",
            principal_id="cayu-worker",
            motor_id="cayu-028",
        )
        # 404 means auth + motor binding passed and routing reached intent lookup.
        assert claim(token) == 404
        # JTI is single-use across HTTP requests and persisted in the SCC database.
        assert claim(token) == 403
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)

def test_separate_scc_process_accepts_real_fenced_dispatch_lifecycle(tmp_path):
    import asyncio
    from datetime import datetime, timedelta, timezone

    from scc_core.execution_governance import opportunity_request_digest
    from urllib.request import Request, urlopen
    from scc_core.workload_auth import issue_workload_token
    from scc_core.execution_governance import ExecutionGovernanceStore
    from scc_core.planning import PlannedTask
    from scc_core.project_director import ProjectDirectorStore
    from scc_core.store import SQLiteStore

    database = tmp_path / "scc-dispatch.sqlite3"
    core = SQLiteStore(database)
    project = core.create_project("Cross-process governed dispatch")
    task = core.create_task(project.project_id, "Evaluate opportunity")
    director = ProjectDirectorStore(database)
    objective = director.create_objective(project.project_id, "Validate opportunity")
    plan = director.create_plan_revision(
        objective.objective_id, [PlannedTask(task.task_id)]
    )
    published = director.publish_plan_revision(plan.plan_id)

    request = {
        "project_id": project.project_id,
        "plan_id": published.plan_id,
        "scc_task_id": task.task_id,
        "request_id": "cross-process-request-1",
        "idea": "Evaluate the governed opportunity",
        "context": {"source": "cross-process-e2e"},
    }
    digest = opportunity_request_digest(
        project_id=request["project_id"], plan_id=request["plan_id"],
        scc_task_id=request["scc_task_id"], request_id=request["request_id"],
        idea=request["idea"], context=request["context"],
    )
    governance = ExecutionGovernanceStore(database)
    authorization = governance.authorize(
        project_id=project.project_id,
        plan_id=published.plan_id,
        task_id=task.task_id,
        principal_id="operator:e2e",
        decision="ALLOW",
        policy_version="cross-process-e2e-v1",
        limits={"max_tokens": 10000, "max_concurrency": 1},
        expires_at=(datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
        request_digest=digest,
    )
    intent, created = governance.create_intent(
        authorization.authorization_id,
        idempotency_key="cross-process-request-1",
        request_digest=digest,
    )
    assert created is True
    from scc_core.budget_ledger import BudgetLedger
    BudgetLedger(database).reserve(
        intent.intent_id,
        reserved_tokens=10000,
        reserved_cost_microunits=None,
    )

    MotorRegistry(database).bootstrap_motor_binding(
        "cayu-028", "cayu-0.28.0", "scc-workloads", "cayu-worker",
        created_by="operator:e2e-test",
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
        def request(method, path, body=None, *, workload=False):
            headers = {
                "Authorization": f"Bearer {BEARER}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            }
            if workload:
                headers["X-SCC-Workload-Token"] = issue_workload_token(
                    key_id="cayu-key",
                    secret=SECRET,
                    issuer="scc-workloads",
                    principal_id="cayu-worker",
                    motor_id="cayu-028",
                )
            data = None if body is None else json.dumps(body).encode("utf-8")
            req = Request(base_url + path, data=data, headers=headers, method=method)
            try:
                with urlopen(req, timeout=2) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")
                raise AssertionError(
                    f"SCC {method} {path} returned HTTP {exc.code}: {detail}"
                ) from None

        current = request(
            "GET", f"/v1/execution-dispatch-intents/{intent.intent_id}"
        )
        assert current["state"] == "PREPARED"
        claimed = request(
            "POST", f"/v1/execution-dispatch-intents/{intent.intent_id}/claim",
            {"lease_seconds": 30}, workload=True,
        )
        assert claimed["state"] == "CLAIMED"
        fencing_token = claimed["fencing_token"]
        started = request(
            "POST", f"/v1/execution-dispatch-intents/{intent.intent_id}/submission-started",
            {"fencing_token": fencing_token}, workload=True,
        )
        assert started["state"] == "SUBMISSION_STARTED"
        submitted = request(
            "POST", f"/v1/execution-dispatch-intents/{intent.intent_id}/runtime-submission",
            {
                "fencing_token": fencing_token,
                "runtime_name": "cayu",
                "runtime_execution_id": f"scc-opportunity-{intent.intent_id}",
                "status": "QUEUED",
            },
            workload=True,
        )
        assert submitted["state"] == "SUBMITTED"
        assert submitted["authorization_id"] == authorization.authorization_id
        assert submitted["request_digest"] == digest
        assert submitted["runtime_name"] == "cayu"
        assert submitted["runtime_execution_id"] == f"scc-opportunity-{intent.intent_id}"
        # Read back from the parent process' SQLite connection: the independent SCC
        # HTTP process committed the same intent, runtime identity and digest.
        persisted = governance.get_intent(intent.intent_id)
        assert persisted.state == "SUBMITTED"
        assert persisted.fencing_token == submitted["fencing_token"]
        assert persisted.runtime_execution_id == submitted["runtime_execution_id"]
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
