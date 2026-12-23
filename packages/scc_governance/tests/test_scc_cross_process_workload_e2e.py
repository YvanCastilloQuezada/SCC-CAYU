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
    server_code = (
        "import os; from wsgiref.simple_server import make_server; "
        "from scc_core.server import create_deployment_app; "
        "server=make_server('127.0.0.1', int(os.environ['SCC_E2E_PORT']), "
        "create_deployment_app()); server.serve_forever()"
    )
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
