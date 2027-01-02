from __future__ import annotations

from types import SimpleNamespace

from e2e_support.runtime import _CrossProcessScriptedProvider, _structured_result


def _request(text: str):
    # ModelRequest fixtures must carry the same structured metadata that the
    # real CAYU provider boundary supplies. Opportunity tests use a generic
    # object schema because the deterministic provider selects their legacy
    # fixtures by request content; specification requests exercise the exact
    # contribution schema in their dedicated integration tests.
    return SimpleNamespace(
        messages=[
            SimpleNamespace(
                role=SimpleNamespace(value="user"),
                content=[SimpleNamespace(text=text)],
            )
        ],
        options={
            "structured_output": {"schema": {"type": "object"}},
            "agent_metadata": {"scc_agent_id": "sdlc.e2e_test"},
        },
    )


def test_deterministic_provider_returns_schema_shaped_opinion():
    result = _structured_result(_request("disciplina: estrategia, alineación y oportunidad"))
    assert result["position"] == "CONDITIONAL"
    assert result["evidence"][0]["source_ref"] == "e2e:request"


def test_deterministic_provider_selects_red_team_integrator_and_reviewer():
    red_team = _structured_result(_request("refuta independientemente los dictámenes"))
    integrator = _structured_result(_request("consolida sin alterar los dictámenes"))
    reviewer = _structured_result(_request(
        "Audita de forma independiente la coherencia del expediente, la "
        "trazabilidad de afirmaciones a evidencias, cobertura de requisitos "
        "y pruebas, riesgos y contradicciones. Devuelve approved=false "
        "si existe cualquier issue critical o important."
    ))

    assert set(red_team) == {
        "summary", "objections", "unresolved_questions", "risks", "affected_opinions"
    }
    assert integrator["recommendation"] == "PIVOT"
    assert reviewer == {"approved": True, "issues": [], "suggestions": []}


def test_provider_emits_structured_output_and_measured_usage():
    events = tuple(_CrossProcessScriptedProvider._respond(_request("independent quality review")))

    assert len(events) == 2
    assert events[0].type.value == "tool_call"
    assert events[0].payload["arguments"]["output"] == {
        "approved": True, "issues": [], "suggestions": []
    }
    usage = events[1].payload["usage"]
    assert usage == {"input_tokens": 32, "output_tokens": 16, "total_tokens": 48}


def test_provider_execution_identity_is_stable_across_instances():
    first = _CrossProcessScriptedProvider().execution_profile_identity
    second = _CrossProcessScriptedProvider().execution_profile_identity

    assert first == second
    assert first.name == "scc_cayu.e2e.scripted_provider"


def test_provider_recognizes_actual_reviewer_prompt_without_role_label():
    prompt = (
        "Audita de forma independiente la coherencia del expediente, la "
        "trazabilidad de afirmaciones a evidencias, cobertura de requisitos "
        "y pruebas, riesgos y contradicciones. Devuelve approved=false "
        "si existe cualquier issue critical o important."
    )
    result = _structured_result(_request(prompt))
    assert result == {"approved": True, "issues": [], "suggestions": []}


def test_independent_http_process_mounts_machine_router_on_real_cayu_server(monkeypatch):
    import sys
    from types import SimpleNamespace
    import e2e_support.process as process

    app = object()
    calls = {}
    server = SimpleNamespace(
        include_router=lambda router: calls.setdefault("router", router)
    )
    config = object()
    router = object()

    monkeypatch.setattr(process, "_build_app", lambda: app)
    monkeypatch.setitem(sys.modules, "uvicorn", SimpleNamespace(
        run=lambda target, **kwargs: calls.update(uvicorn=(target, kwargs))
    ))
    import cayu.server as cayu_server
    import integrations.http as http_integration
    monkeypatch.setattr(cayu_server, "ServerConfig", SimpleNamespace(
        local_development=lambda: config
    ))
    monkeypatch.setattr(cayu_server, "create_server", lambda actual, *, config: (
        calls.update(create_server=(actual, config)) or server
    ))
    monkeypatch.setattr(http_integration, "build_router", lambda actual, **kwargs: (
        calls.update(build_router=(actual, kwargs)) or router
    ))

    process.serve_cayu(host="127.0.0.1", port=8765)

    assert calls["create_server"] == (app, config)
    assert calls["build_router"] == (
        app, {"development": True, "auth": None}
    )
    assert calls["router"] is router
    assert calls["uvicorn"] == (
        server,
        {"host": "127.0.0.1", "port": 8765, "lifespan": "on", "log_level": "warning"},
    )


def test_independent_worker_process_runs_native_worker_and_closes_app(monkeypatch):
    import asyncio
    import e2e_support.process as process
    import e2e_support.runtime as runtime

    calls = []
    class App:
        def close(self):
            calls.append("closed")

    app = App()
    async def worker(actual, stop):
        calls.append(("worker", actual, stop.is_set()))
        stop.set()

    monkeypatch.setattr(process, "_build_app", lambda: app)
    monkeypatch.setattr(runtime, "run_worker", worker)
    asyncio.run(process.run_native_worker())

    assert calls[0][0] == "worker"
    assert calls[0][1] is app
    assert calls[-1] == "closed"


def test_independent_scc_process_uses_deployment_factory(monkeypatch):
    import sys
    from types import SimpleNamespace
    import e2e_support.process as process

    application = object()
    calls = {}
    class Server:
        def __enter__(self):
            calls["entered"] = True
            return self
        def __exit__(self, *args):
            calls["closed"] = True
        def serve_forever(self):
            calls["served"] = True

    monkeypatch.setitem(sys.modules, "scc_core.server", SimpleNamespace(
        create_deployment_app=lambda: application
    ))
    monkeypatch.setitem(sys.modules, "wsgiref.simple_server", SimpleNamespace(
        WSGIServer=type("WSGIServer", (), {}),
        make_server=lambda host, port, app, *, server_class: (
            calls.update(server=(host, port, app), server_class=server_class) or Server()
        )
    ))

    process.serve_scc(host="127.0.0.1", port=8766)

    assert calls["server"] == ("127.0.0.1", 8766, application)
    assert calls["server_class"].__name__ == "ThreadingWSGIServer"
    assert calls["server_class"].daemon_threads is True
    assert calls["entered"] and calls["served"] and calls["closed"]


def test_three_process_harness_launches_distinct_roles_and_stops_processes(monkeypatch):
    from types import SimpleNamespace
    import e2e_support.orchestrator as orchestrator

    launched = []
    class FakeProcess:
        def __init__(self, command, **kwargs):
            self.command = command
            self.kwargs = kwargs
            self.returncode = None
            self.terminated = False
        def poll(self):
            return self.returncode
        def terminate(self):
            self.terminated = True
            self.returncode = 0
        def wait(self, timeout=None):
            return self.returncode
        def kill(self):
            self.returncode = -9

    monkeypatch.setattr(orchestrator.subprocess, "Popen", FakeProcess)
    monkeypatch.setattr(orchestrator, "wait_for_file", lambda *_args, **_kwargs: None)
    harness = orchestrator.ThreeProcessHarness(environment={
        "E2E": "1",
        "SCC_CAYU_E2E_WORKER_READY_FILE": "/tmp/scc-cayu-worker-ready-test",
    })
    scc = harness._start("scc-http", port=harness.ports["scc"])
    cayu = harness._start("cayu-http", port=harness.ports["cayu"])
    worker = harness.start_worker()

    assert [item.command[3] for item in harness.processes] == [
        "scc-http", "cayu-http", "cayu-worker"
    ]
    assert scc.command[-1] == str(harness.ports["scc"])
    assert cayu.command[-1] == str(harness.ports["cayu"])
    harness.close()
    assert all(item.terminated for item in (scc, cayu, worker))
    assert harness.processes == []


def test_http_terminal_task_wait_and_artifact_readback_verify_snapshot_and_bytes():
    import base64
    import hashlib
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    from e2e_support.orchestrator import (
        read_verified_cayu_artifact,
        wait_for_cayu_terminal_task,
    )

    task_id = "scc-opportunity-intent-e2e"
    artifact_id = "artifact-e2e-1"
    snapshot_id = "snapshot-e2e-1"
    snapshot_digest = "a" * 64
    artifact_bytes = b'{"status":"READY_FOR_SCC_REVIEW","e2e":true}'
    content_digest = hashlib.sha256(artifact_bytes).hexdigest()
    receipt = {
        "task_id": task_id,
        "runtime_execution_id": task_id,
        "artifact_id": artifact_id,
        "snapshot_id": snapshot_id,
        "snapshot_digest_sha256": snapshot_digest,
        "content_digest_sha256": content_digest,
        "delivery_status": "PUBLISHED",
    }
    task = {
        "id": task_id,
        "status": "completed",
        "result": {"receipt": receipt},
    }
    artifact_projection = {
        "runtime_execution_id": task_id,
        "artifact_id": artifact_id,
        "snapshot_id": snapshot_id,
        "snapshot_digest": snapshot_digest,
        "content_digest_sha256": content_digest,
        "size_bytes": len(artifact_bytes),
        "content_base64": base64.b64encode(artifact_bytes).decode("ascii"),
        "receipt": receipt,
    }

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.endswith(f"/{task_id}"):
                payload = task
            elif self.path.endswith(f"/{task_id}/artifacts/{artifact_id}"):
                payload = artifact_projection
            else:
                self.send_response(404)
                self.end_headers()
                return
            encoded = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base_url = f"http://127.0.0.1:{server.server_port}"
        terminal = wait_for_cayu_terminal_task(
            base_url, task_id, bearer_token="e2e-token", timeout=2
        )
        projection, content = read_verified_cayu_artifact(
            base_url,
            terminal,
            bearer_token="e2e-token",
            expected_snapshot_id=snapshot_id,
            expected_snapshot_digest=snapshot_digest,
        )
        assert projection["artifact_id"] == artifact_id
        assert content == artifact_bytes
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_http_artifact_readback_rejects_snapshot_mismatch(monkeypatch):
    import hashlib
    import e2e_support.orchestrator as orchestrator

    content = b"artifact"
    digest = hashlib.sha256(content).hexdigest()
    receipt = {
        "task_id": "task-1",
        "runtime_execution_id": "task-1",
        "artifact_id": "artifact-1",
        "snapshot_id": "snapshot-1",
        "snapshot_digest_sha256": "a" * 64,
        "content_digest_sha256": digest,
        "delivery_status": "PUBLISHED",
    }
    task = {"id": "task-1", "result": {"receipt": receipt}}
    projection = {
        "runtime_execution_id": "task-1",
        "artifact_id": "artifact-1",
        "snapshot_id": "snapshot-1",
        "snapshot_digest": "b" * 64,
        "content_digest_sha256": digest,
        "size_bytes": len(content),
        "content_base64": "YXJ0aWZhY3Q=",
        "receipt": receipt,
    }
    monkeypatch.setattr(
        orchestrator,
        "http_json",
        lambda *_args, **_kwargs: (200, projection),
    )
    try:
        orchestrator.read_verified_cayu_artifact(
            "http://127.0.0.1:8000",
            task,
            bearer_token="e2e-token",
            expected_snapshot_id="snapshot-1",
            expected_snapshot_digest="a" * 64,
        )
    except orchestrator.E2EProcessError as exc:
        assert "snapshot_digest" in str(exc)
    else:
        raise AssertionError("Artifact readback with a different Snapshot digest must fail")



def test_worker_readiness_wait_rejects_early_process_exit():
    import subprocess
    from pathlib import Path
    from e2e_support.orchestrator import E2EProcessError, wait_for_file

    class ExitedProcess:
        returncode = 7
        stderr = None

        def poll(self):
            return self.returncode

    try:
        wait_for_file(
            Path("/tmp/scc-cayu-e2e-never-created-ready-marker"),
            ExitedProcess(),
            timeout=0.1,
        )
    except E2EProcessError as exc:
        assert "exited before readiness marker" in str(exc)
    else:
        raise AssertionError("worker startup must fail when the process exits before readiness")

def test_worker_readiness_wait_accepts_marker_after_preflight(tmp_path):
    from e2e_support.orchestrator import wait_for_file

    marker = tmp_path / "worker.ready"
    marker.write_text("ready\\n", encoding="utf-8")

    class RunningProcess:
        returncode = None
        stderr = None

        def poll(self):
            return None

    wait_for_file(marker, RunningProcess(), timeout=0.1)

def test_three_process_governed_dispatch_executes_worker_and_reconciles(tmp_path):
    """Run one pre-authorized opportunity through independent SCC/CAYU/worker processes."""
    import json
    import os
    import threading
    import time
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from urllib.request import urlopen

    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
        ExportTraceServiceRequest,
    )
    from e2e_support.orchestrator import reserve_local_port
    from scc_core.dev_identity import DevelopmentIdentityProvider
    from scc_core.e2e_fixture import prepare_governed_e2e_fixture
    from e2e_support.orchestrator import (
        ThreeProcessHarness,
        run_scc_governed_opportunity_http_cycle,
    )

    scc_database = tmp_path / "scc.sqlite3"
    cayu_database = tmp_path / "cayu.sqlite3"
    data_root = tmp_path / "cayu-data"
    ready_file = tmp_path / "worker.ready"
    metrics_port = reserve_local_port()
    otlp_requests = []
    otlp_lock = threading.Lock()

    class OTLPReceiver(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            payload = self.rfile.read(length)
            export_request = ExportTraceServiceRequest()
            export_request.ParseFromString(payload)
            with otlp_lock:
                otlp_requests.append(export_request)
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *_args):
            pass

    otlp_server = ThreadingHTTPServer(("127.0.0.1", 0), OTLPReceiver)
    otlp_thread = threading.Thread(target=otlp_server.serve_forever, daemon=True)
    otlp_thread.start()
    traceparent = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
    service_token = "three-process-e2e-service-token-32-bytes"
    workload_secret = "three-process-e2e-workload-secret-32-bytes"
    cayu_token = "three-process-e2e-cayu-dispatch-token"
    human_password = "scc-e2e-human-password-2026"

    # Prepare the sole authorization, Snapshot and intent before SCC HTTP starts.
    fixture = prepare_governed_e2e_fixture(scc_database)
    password_hash = DevelopmentIdentityProvider.hash_password(human_password)
    users = {
        "e2e-owner": {
            "password_hash": password_hash,
            "principal_id": "e2e-owner",
            "permissions": ["execution:dispatch", "execution:reconcile"],
        }
    }
    idp_secret = "three-process-e2e-development-idp-secret-32-bytes"
    identity_provider = DevelopmentIdentityProvider(
        secret=idp_secret,
        users=users,
        issuer="scc-e2e",
        audience="scc-e2e-http",
        token_ttl_seconds=900,
    )
    human_token = identity_provider.authenticate("e2e-owner", human_password)

    environment = os.environ.copy()
    environment.update({
        "SCC_ENVIRONMENT": "development",
        "SCC_CAYU_DEBUG_DISPATCH_ERRORS": "true",
        "SCC_DISPATCH_DEBUG_ERRORS": "true",
        "SCC_DEV_IDP_ENABLED": "true",
        "SCC_DEV_IDP_SECRET": idp_secret,
        "SCC_DEV_IDP_USERS_JSON": json.dumps(users),
        "SCC_DEV_IDP_ISSUER": "scc-e2e",
        "SCC_DEV_IDP_AUDIENCE": "scc-e2e-http",
        "SCC_DEV_IDP_TOKEN_TTL_SECONDS": "900",
        "SCC_DATABASE_PATH": str(scc_database),
        "SCC_API_BEARER_TOKEN": service_token,
        "SCC_WORKLOAD_TOKEN_KEYS": json.dumps({
            "e2e-key": {
                "secret": workload_secret,
                "issuer": "scc-workloads",
                "principal_id": "cayu-worker",
                "motor_id": "cayu-028",
                "permissions": ["execution:worker"],
            }
        }),
        "SCC_WORKLOAD_TOKEN_AUDIENCE": "scc-workload-api",
        "SCC_CAYU_E2E_DATA_DIR": str(data_root),
        "SCC_CAYU_E2E_WORKER_READY_FILE": str(ready_file),
        "CAYU_WORKER_METRICS_PORT": str(metrics_port),
        "OTEL_EXPORTER_OTLP_ENDPOINT": f"http://127.0.0.1:{otlp_server.server_port}",
        "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
        "OTEL_TRACES_EXPORTER": "otlp",
        "OTEL_METRICS_EXPORTER": "none",
        "CAYU_DATABASE_URL": f"sqlite:///{cayu_database}",
        "CAYU_SCC_DISPATCH_TOKEN": cayu_token,
        "SCC_API_TIMEOUT_SECONDS": "3",
        "SCC_WORKLOAD_KEY_ID": "e2e-key",
        "SCC_WORKLOAD_HMAC_SECRET": workload_secret,
        "SCC_WORKLOAD_ISSUER": "scc-workloads",
        "SCC_WORKLOAD_PRINCIPAL_ID": "cayu-worker",
        "SCC_WORKLOAD_MOTOR_ID": "cayu-028",
        "SCC_WORKLOAD_TOKEN_AUDIENCE": "scc-workload-api",
    })

    with ThreeProcessHarness(environment=environment) as harness:
        environment["SCC_API_BASE_URL"] = f"http://127.0.0.1:{harness.ports['scc']}"
        environment["CAYU_SCC_DISPATCH_URL"] = (
            f"http://127.0.0.1:{harness.ports['cayu']}/app/internal/scc/opportunity-evaluations"
        )
        environment["CAYU_SCC_DISPATCH_ALLOW_HTTP_INTERNAL"] = "true"
        environment["CAYU_SCC_READBACK_BASE_URL"] = f"http://127.0.0.1:{harness.ports['cayu']}"
        environment["CAYU_SCC_READBACK_ALLOW_HTTP_INTERNAL"] = "true"
        harness.environment.update(environment)
        scc_url = harness.start_scc()
        cayu_url = harness.start_cayu()
        worker = harness.start_worker()

        result = run_scc_governed_opportunity_http_cycle(
            scc_url,
            cayu_url,
            fixture["intent"].intent_id,
            fixture["dispatch_payload"],
            scc_token=service_token,
            scc_user_token=human_token,
            cayu_readback_token=cayu_token,
            expected_snapshot_id=fixture["snapshot"]["snapshot_id"],
            expected_snapshot_digest=fixture["snapshot"]["snapshot_digest"].removeprefix("sha256:"),
            traceparent=traceparent,
            timeout=120.0,
        )

        assert worker.poll() is None
        assert ready_file.is_file()
        assert result["dispatch"]["task_id"] == result["cayu_task"]["id"]
        assert result["replay"]["task_id"] == result["cayu_task"]["id"]
        assert result["intent_after_reconciliation"]["state"] == "SUCCEEDED"
        from scc_core.execution_governance import ExecutionGovernanceStore
        assert ExecutionGovernanceStore(scc_database).get_trace_context(
            fixture["intent"].intent_id
        ) == traceparent
        assert result["authorization"]["authorization_id"] == fixture["authorization"].authorization_id
        assert scc_database.is_file()
        assert cayu_database.is_file()
        assert (data_root / "artifacts").is_dir()
        with urlopen(f"http://127.0.0.1:{metrics_port}/metrics", timeout=2) as response:
            metrics = response.read().decode("utf-8")
        assert 'scc_cayu_worker_task_attempts_total{outcome="completed"} 1.0' in metrics
        assert "scc_cayu_worker_task_handler_duration_seconds_count 1.0" in metrics

    # The worker's graceful shutdown closes CAYU's owned OTLP provider and flushes
    # the BatchSpanProcessor. Read back the actual protobuf payload, not a mocked
    # exporter call or an in-process SDK span.
    deadline = time.monotonic() + 10.0
    exported_spans = []
    while time.monotonic() < deadline:
        with otlp_lock:
            exported_spans = [
                span
                for request in otlp_requests
                for resource_spans in request.resource_spans
                for scope_spans in resource_spans.scope_spans
                for span in scope_spans.spans
            ]
        if exported_spans:
            break
        time.sleep(0.05)

    expected_trace_id = bytes.fromhex("4bf92f3577b34da6a3ce929d0e0e4736")
    expected_parent_span_id = bytes.fromhex("00f067aa0ba902b7")
    assert exported_spans, "CAYU worker did not export any OTLP spans"
    assert any(
        span.trace_id == expected_trace_id
        and span.parent_span_id == expected_parent_span_id
        for span in exported_spans
    ), "OTLP readback did not preserve the SCC trace_id and parent_span_id"

    # Restart all three OS processes against the same durable SCC/CAYU SQLite
    # files and ArtifactStore. Re-submit only the exact original request: no
    # fixture recreation, authorization minting, Snapshot replacement or new
    # dispatch intent is permitted during recovery.
    with ThreeProcessHarness(environment=environment) as restarted:
        environment["SCC_API_BASE_URL"] = f"http://127.0.0.1:{restarted.ports['scc']}"
        environment["CAYU_SCC_DISPATCH_URL"] = (
            f"http://127.0.0.1:{restarted.ports['cayu']}/app/internal/scc/opportunity-evaluations"
        )
        environment["CAYU_SCC_READBACK_BASE_URL"] = f"http://127.0.0.1:{restarted.ports['cayu']}"
        restarted.environment.update(environment)
        restarted_scc_url = restarted.start_scc()
        restarted_cayu_url = restarted.start_cayu()
        restarted_worker = restarted.start_worker()

        recovered = run_scc_governed_opportunity_http_cycle(
            restarted_scc_url,
            restarted_cayu_url,
            fixture["intent"].intent_id,
            fixture["dispatch_payload"],
            scc_token=service_token,
            scc_user_token=human_token,
            cayu_readback_token=cayu_token,
            expected_snapshot_id=fixture["snapshot"]["snapshot_id"],
            expected_snapshot_digest=fixture["snapshot"]["snapshot_digest"].removeprefix("sha256:"),
            traceparent=traceparent,
            timeout=120.0,
        )

        assert restarted_worker.poll() is None
        assert recovered["dispatch"]["task_id"] == result["dispatch"]["task_id"]
        assert recovered["replay"]["task_id"] == result["dispatch"]["task_id"]
        assert recovered["cayu_task"]["id"] == result["cayu_task"]["id"]
        assert recovered["authorization"]["authorization_id"] == (
            result["authorization"]["authorization_id"]
        )
        assert recovered["intent_after_reconciliation"]["intent_id"] == (
            result["intent_after_reconciliation"]["intent_id"]
        )
        assert recovered["intent_after_reconciliation"]["state"] == "SUCCEEDED"
        assert recovered["cayu_task"]["result"]["receipt"] == (
            result["cayu_task"]["result"]["receipt"]
        )
        assert recovered["artifact_projection"]["content_digest_sha256"] == (
            result["artifact_projection"]["content_digest_sha256"]
        )

    otlp_server.shutdown()
    otlp_server.server_close()
    otlp_thread.join(timeout=2)



def test_http_dispatch_helper_requires_same_task_identity_on_exact_replay(monkeypatch):
    import e2e_support.orchestrator as orchestrator

    payload = {
        "dispatch_intent_ref": "intent-e2e-001",
        "authorization_ref": "authorization-original-001",
    }
    responses = iter([
        (200, {
            "task_id": "cayu-task-stable-001",
            "dispatch_intent_ref": "intent-e2e-001",
            "status": "SUBMITTED",
        }),
        (200, {
            "task_id": "cayu-task-stable-001",
            "dispatch_intent_ref": "intent-e2e-001",
            "status": "SUBMITTED",
        }),
    ])
    calls = []
    def fake_http_json(
        method, url, *, body=None, bearer_token=None,
        user_authorization_token=None, timeout=10.0,
    ):
        calls.append((method, url, body, bearer_token, user_authorization_token))
        return next(responses)

    monkeypatch.setattr(orchestrator, "http_json", fake_http_json)
    result = orchestrator.submit_and_replay_cayu_opportunity(
        "http://127.0.0.1:8765",
        payload,
        bearer_token="dispatch-test-token",
    )
    assert result["task_id"] == "cayu-task-stable-001"
    assert len(calls) == 2
    assert calls[0][0] == calls[1][0] == "POST"
    assert calls[0][2] == calls[1][2] == payload


def test_http_dispatch_helper_rejects_task_identity_change_on_replay(monkeypatch):
    import e2e_support.orchestrator as orchestrator

    responses = iter([
        (200, {
            "task_id": "cayu-task-first",
            "dispatch_intent_ref": "intent-e2e-002",
            "status": "SUBMITTED",
        }),
        (200, {
            "task_id": "cayu-task-duplicate",
            "dispatch_intent_ref": "intent-e2e-002",
            "status": "SUBMITTED",
        }),
    ])
    monkeypatch.setattr(
        orchestrator, "http_json",
        lambda *_args, **_kwargs: next(responses),
    )
    try:
        orchestrator.submit_and_replay_cayu_opportunity(
            "http://127.0.0.1:8765",
            {"dispatch_intent_ref": "intent-e2e-002"},
            bearer_token="dispatch-test-token",
        )
    except orchestrator.E2EProcessError as exc:
        assert "changed the task or intent identity" in str(exc)
    else:
        raise AssertionError("exact replay must reject a changed CAYU task identity")



def test_http_cycle_composes_dispatch_replay_worker_completion_and_readback(monkeypatch):
    import e2e_support.orchestrator as orchestrator

    calls = []
    def submit(base_url, payload, *, bearer_token):
        calls.append(("submit", base_url, payload, bearer_token))
        return {
            "task_id": "cayu-task-e2e-003",
            "dispatch_intent_ref": payload["dispatch_intent_ref"],
            "status": "SUBMITTED",
        }

    def wait(base_url, task_id, *, bearer_token, timeout):
        calls.append(("wait", base_url, task_id, bearer_token, timeout))
        return {
            "id": task_id,
            "input": {"dispatch_intent_ref": "intent-e2e-003"},
            "status": "completed",
            "result": {"receipt": {"artifact_id": "artifact-e2e-003"}},
        }

    def read(base_url, task, *, bearer_token, expected_snapshot_id, expected_snapshot_digest):
        calls.append(("read", base_url, task["id"], bearer_token, expected_snapshot_id, expected_snapshot_digest))
        return {"artifact_id": "artifact-e2e-003"}, b'{"verified":true}'

    monkeypatch.setattr(orchestrator, "submit_and_replay_cayu_opportunity", submit)
    monkeypatch.setattr(orchestrator, "wait_for_cayu_terminal_task", wait)
    monkeypatch.setattr(orchestrator, "read_verified_cayu_artifact", read)

    payload = {"dispatch_intent_ref": "intent-e2e-003"}
    submission, projection, content = orchestrator.run_cayu_opportunity_http_cycle(
        "http://127.0.0.1:8765",
        payload,
        dispatch_token="dispatch-token",
        readback_token="readback-token",
        expected_snapshot_id="snapshot-e2e-003",
        expected_snapshot_digest="a" * 64,
        timeout=90.0,
    )

    assert submission["task_id"] == "cayu-task-e2e-003"
    assert projection["artifact_id"] == "artifact-e2e-003"
    assert content == b'{"verified":true}'
    assert [call[0] for call in calls] == ["submit", "wait", "read"]
    assert calls[0][3] == "dispatch-token"
    assert calls[1][3] == calls[2][3] == "readback-token"


def test_http_cycle_rejects_terminal_task_bound_to_another_dispatch_intent(monkeypatch):
    import e2e_support.orchestrator as orchestrator

    monkeypatch.setattr(
        orchestrator, "submit_and_replay_cayu_opportunity",
        lambda *_args, **_kwargs: {
            "task_id": "cayu-task-e2e-004",
            "dispatch_intent_ref": "intent-e2e-004",
            "status": "SUBMITTED",
        },
    )
    monkeypatch.setattr(
        orchestrator, "wait_for_cayu_terminal_task",
        lambda *_args, **_kwargs: {
            "id": "cayu-task-e2e-004",
            "input": {"dispatch_intent_ref": "intent-substituted"},
            "status": "completed",
            "result": {"receipt": {}},
        },
    )
    monkeypatch.setattr(
        orchestrator, "read_verified_cayu_artifact",
        lambda *_args, **_kwargs: ({"artifact_id": "artifact"}, b"content"),
    )
    try:
        orchestrator.run_cayu_opportunity_http_cycle(
            "http://127.0.0.1:8765",
            {"dispatch_intent_ref": "intent-e2e-004"},
            dispatch_token="dispatch-token",
            readback_token="readback-token",
            expected_snapshot_id="snapshot-e2e-004",
            expected_snapshot_digest="b" * 64,
        )
    except orchestrator.E2EProcessError as exc:
        assert "not bound to the submitted dispatch intent" in str(exc)
    else:
        raise AssertionError("cycle must reject a task bound to another dispatch intent")


def test_governed_dispatch_recovers_when_first_http_response_is_lost(monkeypatch):
    import urllib.error
    import e2e_support.orchestrator as orchestrator

    payload = {
        "project_id": "project-recovery-001",
        "plan_id": "plan-recovery-001",
        "scc_task_id": "task-recovery-001",
        "request_id": "request-recovery-001",
        "authorization_ref": "authorization-original-001",
        "request_digest": "a" * 64,
        "idea": "Recover the exact already-authorized dispatch.",
        "context": {"snapshot": "immutable"},
        "snapshot_id": "snapshot-recovery-001",
        "snapshot_digest_sha256": "b" * 64,
        "authorized_workstream_ids": ["opportunity-assessment"],
    }
    calls = []

    def fake_http_json(
        method, url, *, body=None, bearer_token=None,
        user_authorization_token=None, timeout=10.0,
    ):
        calls.append((method, url, body, bearer_token, user_authorization_token, timeout))
        if len(calls) == 1:
            # The remote SCC may have committed the dispatch before the
            # connection failed; the caller must replay the identical request.
            raise urllib.error.URLError("response connection dropped")
        return 202, {
            "task_id": "cayu-task-recovered-001",
            "dispatch_intent_ref": "intent-recovery-001",
            "status": "SUBMITTED",
        }

    monkeypatch.setattr(orchestrator, "http_json", fake_http_json)
    status, response = orchestrator.post_exact_request_with_recovery(
        "http://127.0.0.1:8700/v1/execution-dispatch-intents/intent-recovery-001/dispatch",
        payload,
        bearer_token="original-scc-token",
    )

    assert status == 202
    assert response["task_id"] == "cayu-task-recovered-001"
    assert len(calls) == 2
    assert calls[0] == calls[1]
    assert calls[0][2] is payload
    assert calls[0][4] is None


def test_scc_governed_http_cycle_dispatches_replays_and_reconciles_same_intent(monkeypatch):
    import e2e_support.orchestrator as orchestrator

    intent_id = "intent-governed-e2e-001"
    authorization_id = "authorization-governed-e2e-001"
    snapshot_id = "snapshot-governed-e2e-001"
    snapshot_digest = "c" * 64
    task_id = "cayu-task-governed-e2e-001"
    dispatch_payload = {
        "project_id": "project-e2e-001",
        "plan_id": "plan-e2e-001",
        "scc_task_id": "scc-task-e2e-001",
        "request_id": "request-e2e-001",
        "authorization_ref": authorization_id,
        "request_digest": "d" * 64,
        "idea": "Verify governed opportunity execution.",
        "context": {"fixture": "deterministic-e2e"},
        "snapshot_id": snapshot_id,
        "snapshot_digest_sha256": snapshot_digest,
        "authorized_workstream_ids": ["workstream-e2e-001"],
    }
    intent_projection = {
        "intent_id": intent_id,
        "authorization_id": authorization_id,
        "snapshot_id": snapshot_id,
        "approved_snapshot_digest": snapshot_digest,
        "project_id": dispatch_payload["project_id"],
        "plan_id": dispatch_payload["plan_id"],
        "task_id": dispatch_payload["scc_task_id"],
        "request_digest": dispatch_payload["request_digest"],
        "authorized_workstream_ids": dispatch_payload["authorized_workstream_ids"],
        "runtime_execution_id": task_id,
        "state": "SUBMITTED",
    }
    authorization_projection = {
        "authorization_id": authorization_id,
        "decision": "ALLOW",
        "revoked_at": None,
        "snapshot_id": snapshot_id,
        "snapshot_digest_sha256": snapshot_digest,
        "project_id": dispatch_payload["project_id"],
        "plan_id": dispatch_payload["plan_id"],
        "task_id": dispatch_payload["scc_task_id"],
        "request_digest": dispatch_payload["request_digest"],
        "authorized_workstream_ids": dispatch_payload["authorized_workstream_ids"],
    }
    final_intent = {
        **intent_projection,
        "state": "SUCCEEDED",
        "runtime_execution_id": task_id,
    }
    calls = []
    responses = iter([
        (202, {
            "task_id": task_id,
            "dispatch_intent_ref": intent_id,
            "status": "SUBMITTED",
        }),
        (202, {
            "task_id": task_id,
            "dispatch_intent_ref": intent_id,
            "status": "SUBMITTED",
            "recovered": True,
        }),
        (200, intent_projection),
        (200, authorization_projection),
        (200, {"intent_id": intent_id, "state": "SUCCEEDED"}),
        (200, final_intent),
    ])

    def fake_http_json(
        method, url, *, body=None, bearer_token=None,
        user_authorization_token=None, timeout=10.0,
    ):
        calls.append((method, url, body, bearer_token, user_authorization_token))
        return next(responses)

    monkeypatch.setattr(orchestrator, "http_json", fake_http_json)
    monkeypatch.setattr(
        orchestrator, "wait_for_cayu_terminal_task",
        lambda *args, **kwargs: {
            "id": task_id,
            "status": "completed",
            "input": {"dispatch_intent_ref": intent_id},
            "result": {"receipt": {"artifact_id": "artifact-e2e-001"}},
        },
    )
    monkeypatch.setattr(
        orchestrator, "read_verified_cayu_artifact",
        lambda *args, **kwargs: (
            {"artifact_id": "artifact-e2e-001"}, b'{"fixture":true}'
        ),
    )

    result = orchestrator.run_scc_governed_opportunity_http_cycle(
        "http://127.0.0.1:8700",
        "http://127.0.0.1:8701",
        intent_id,
        dispatch_payload,
        scc_token="scc-api-token",
        scc_user_token="scc-human-e2e-token",
        cayu_readback_token="cayu-readback-token",
        expected_snapshot_id=snapshot_id,
        expected_snapshot_digest=snapshot_digest,
        timeout=5,
    )

    assert result["dispatch"]["task_id"] == task_id
    assert result["replay"]["task_id"] == task_id
    assert result["intent_after_reconciliation"]["state"] == "SUCCEEDED"
    assert result["artifact_bytes"] == b'{"fixture":true}'
    assert [call[0] for call in calls] == ["POST", "POST", "GET", "GET", "POST", "GET"]
    assert calls[0][1] == calls[1][1]
    assert calls[0][2] == calls[1][2] == dispatch_payload
    assert calls[0][3] == calls[1][3] == "scc-api-token"
    assert calls[0][4] == calls[1][4] == "scc-human-e2e-token"
    assert calls[2][4] == calls[3][4] == calls[4][4] == calls[5][4] == "scc-human-e2e-token"
    assert calls[4][1].endswith(f"/{intent_id}/reconcile")


def test_scc_governed_http_cycle_rejects_changed_task_on_replay(monkeypatch):
    import e2e_support.orchestrator as orchestrator

    dispatch_payload = {
        "project_id": "project-e2e-002",
        "plan_id": "plan-e2e-002",
        "scc_task_id": "scc-task-e2e-002",
        "request_id": "request-e2e-002",
        "authorization_ref": "authorization-e2e-002",
        "request_digest": "e" * 64,
        "idea": "Verify exact replay.",
        "context": {"fixture": "deterministic-e2e"},
        "snapshot_id": "snapshot-e2e-002",
        "snapshot_digest_sha256": "f" * 64,
        "authorized_workstream_ids": ["workstream-e2e-002"],
    }
    responses = iter([
        (202, {
            "task_id": "cayu-task-original",
            "dispatch_intent_ref": "intent-e2e-002",
            "status": "SUBMITTED",
        }),
        (202, {
            "task_id": "cayu-task-duplicate",
            "dispatch_intent_ref": "intent-e2e-002",
            "status": "SUBMITTED",
        }),
    ])
    monkeypatch.setattr(
        orchestrator, "http_json",
        lambda *_args, **_kwargs: next(responses),
    )
    try:
        orchestrator.run_scc_governed_opportunity_http_cycle(
            "http://127.0.0.1:8700",
            "http://127.0.0.1:8701",
            "intent-e2e-002",
            dispatch_payload,
            scc_token="scc-api-token",
            scc_user_token="scc-human-e2e-token",
            cayu_readback_token="cayu-readback-token",
            expected_snapshot_id="snapshot-e2e-002",
            expected_snapshot_digest="f" * 64,
        )
    except orchestrator.E2EProcessError as exc:
        assert "SCC exact replay changed task or intent identity" in str(exc)
    else:
        raise AssertionError("SCC exact replay must reject a changed runtime task identity")


def test_scc_governed_http_cycle_rejects_payload_snapshot_mismatch():
    import e2e_support.orchestrator as orchestrator

    payload = {
        "project_id": "project-e2e-003",
        "plan_id": "plan-e2e-003",
        "scc_task_id": "scc-task-e2e-003",
        "request_id": "request-e2e-003",
        "authorization_ref": "authorization-e2e-003",
        "request_digest": "a" * 64,
        "idea": "Verify Snapshot binding.",
        "context": {"fixture": "deterministic-e2e"},
        "snapshot_id": "snapshot-original",
        "snapshot_digest_sha256": "b" * 64,
        "authorized_workstream_ids": ["workstream-e2e-003"],
    }
    try:
        orchestrator.run_scc_governed_opportunity_http_cycle(
            "http://127.0.0.1:8700",
            "http://127.0.0.1:8701",
            "intent-e2e-003",
            payload,
            scc_token="scc-api-token",
            scc_user_token="scc-human-e2e-token",
            cayu_readback_token="cayu-readback-token",
            expected_snapshot_id="snapshot-substituted",
            expected_snapshot_digest="b" * 64,
        )
    except orchestrator.E2EProcessError as exc:
        assert "does not match the expected Snapshot" in str(exc)
    else:
        raise AssertionError("governed dispatch must reject a substituted Snapshot")


def test_harness_starts_specification_worker_as_independent_process(tmp_path, monkeypatch):
    import e2e_support.orchestrator as orchestrator

    marker = tmp_path / "specification-worker.ready"
    harness = orchestrator.ThreeProcessHarness(
        environment={
            "SCC_CAYU_E2E_SPECIFICATION_WORKER_READY_FILE": str(marker),
        }
    )
    calls = []
    process = object()

    def start(role, *, port=None):
        calls.append((role, port))
        return process

    monkeypatch.setattr(harness, "_start", start)
    monkeypatch.setattr(orchestrator, "wait_for_file", lambda path, child: calls.append((str(path), child)))

    assert harness.start_specification_worker() is process
    assert calls == [
        ("cayu-specification-worker", None),
        (str(marker.resolve()), process),
    ]



def test_http_json_forwards_validated_w3c_traceparent_header(monkeypatch):
    import json
    import urllib.request

    from e2e_support import orchestrator

    captured = {}

    class Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self):
            return json.dumps({"ok": True}).encode("utf-8")

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return Response()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    traceparent = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"

    status, payload = orchestrator.http_json(
        "POST",
        "http://127.0.0.1:8080/v1/test",
        body={"test": True},
        bearer_token="service-token",
        traceparent=traceparent,
    )

    assert status == 200
    assert payload == {"ok": True}
    assert captured["request"].get_header("Traceparent") == traceparent
