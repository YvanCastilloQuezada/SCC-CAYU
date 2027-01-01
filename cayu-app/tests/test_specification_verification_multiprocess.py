from __future__ import annotations

import asyncio
import hashlib
import http.server
import json
import os
import socket
import ssl
import subprocess
import threading
import time

from e2e_support.orchestrator import ThreeProcessHarness
from e2e_support.runtime import build_app as build_e2e_app
from operations.specification_verification_tasks import create_specification_verification_task
from opentelemetry import context as otel_context, propagate
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
from opc_agents.specification_test_cases import (
    SpecificationTestCase,
    service_contract_runner_id,
)


class _HealthHandler(http.server.BaseHTTPRequestHandler):
    body = b'{"status":"ready","verified":true}'

    def do_GET(self):
        if self.path != "/health":
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(self.body)))
        self.end_headers()
        self.wfile.write(self.body)

    def log_message(self, _format, *_args):
        pass


def test_verification_worker_executes_in_independent_process_and_persists_readback(
    tmp_path, monkeypatch,
):
    """Prove task execution through a separate process and trusted local HTTPS probe."""
    cert = tmp_path / "probe-cert.pem"
    key = tmp_path / "probe-key.pem"
    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", str(key), "-out", str(cert), "-days", "1",
            "-subj", "/CN=127.0.0.1",
            "-addext", "subjectAltName=IP:127.0.0.1",
            "-addext", "basicConstraints=critical,CA:TRUE",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    key.chmod(0o600)

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        probe_port = listener.getsockname()[1]

    probe = http.server.ThreadingHTTPServer(("127.0.0.1", probe_port), _HealthHandler)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(certfile=str(cert), keyfile=str(key))
    probe.socket = tls.wrap_socket(probe.socket, server_side=True)
    probe_thread = threading.Thread(target=probe.serve_forever, daemon=True)
    probe_thread.start()

    database = tmp_path / "verification.sqlite3"
    data_root = tmp_path / "verification-data"
    ready_file = tmp_path / "verification-worker.ready"
    metrics_port = None
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        metrics_port = listener.getsockname()[1]

    body = _HealthHandler.body
    case = SpecificationTestCase(
        test_case_id="SPEC-FR-001-001-0123456789abcdef",
        project_id="PROJECT-VERIFY-MP",
        request_id="REQUEST-VERIFY-MP",
        route="A",
        requirement_id="FR-001",
        contribution_digest_sha256="a" * 64,
        acceptance_criterion="The health endpoint returns the approved deterministic response.",
        verification_method="Allowlisted HTTPS GET probe",
        section_id="requirements_specification",
    )
    runner_id = service_contract_runner_id(case.test_case_id)
    config = {
        "base_url": f"https://127.0.0.1:{probe_port}",
        "allowed_hosts": ["127.0.0.1"],
        "probes": {
            case.test_case_id: {
                "method": "GET",
                "path": "/health",
                "expected_status": 200,
                "expected_body_sha256": hashlib.sha256(body).hexdigest(),
            }
        },
    }
    monkeypatch.setenv("CAYU_DATABASE_URL", f"sqlite:///{database}")
    monkeypatch.setenv("SCC_CAYU_E2E_DATA_DIR", str(data_root))
    monkeypatch.setenv("SSL_CERT_FILE", str(cert))
    otlp_requests = []
    otlp_lock = threading.Lock()

    class _OTLPReceiver(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            request = ExportTraceServiceRequest()
            request.ParseFromString(self.rfile.read(length))
            with otlp_lock:
                otlp_requests.append(request)
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, _format, *_args):
            pass

    otlp_server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _OTLPReceiver)
    otlp_thread = threading.Thread(target=otlp_server.serve_forever, daemon=True)
    otlp_thread.start()
    expected_trace_id = "4bf92f3577b34da6a3ce929d0e0e4736"
    expected_parent_span_id = "00f067aa0ba902b7"

    environment = os.environ.copy()
    environment.update({
        "CAYU_DATABASE_URL": f"sqlite:///{database}",
        "SCC_CAYU_E2E_DATA_DIR": str(data_root),
        "SCC_CAYU_E2E_SPECIFICATION_VERIFICATION_WORKER_READY_FILE": str(ready_file),
        "SCC_SPECIFICATION_VERIFICATION_PROBES_JSON": json.dumps(config),
        "SSL_CERT_FILE": str(cert),
        "CAYU_SPECIFICATION_VERIFICATION_WORKER_METRICS_PORT": str(metrics_port),
        "OTEL_EXPORTER_OTLP_ENDPOINT": f"http://127.0.0.1:{otlp_server.server_port}",
        "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
        "OTEL_TRACES_EXPORTER": "otlp",
        "OTEL_METRICS_EXPORTER": "none",
    })

    app = build_e2e_app()
    worker = None
    try:
        remote = propagate.extract({"traceparent": f"00-{expected_trace_id}-{expected_parent_span_id}-01"})
        context_token = otel_context.attach(remote)
        try:
            task = asyncio.run(
                create_specification_verification_task(app, case=case, runner_id=runner_id)
            )
        finally:
            otel_context.detach(context_token)
        with ThreeProcessHarness(environment=environment) as harness:
            worker = harness.start_specification_verification_worker()
            deadline = time.monotonic() + 40
            stored = None
            while time.monotonic() < deadline:
                stored = asyncio.run(app.task_store.load_task(task.id))
                if stored is not None and stored.status.value in {"completed", "failed", "cancelled"}:
                    break
                time.sleep(0.1)

            assert stored is not None
            assert stored.status.value == "completed", f"verification task did not complete: {stored!r}"
            assert stored.result["result"] == "PASS"
            assert stored.result["runtime_execution_id"] == task.id
            assert stored.result["artifact_readback_verified"] is True
            assert stored.result["artifact_store_id"] == "scc-cayu-e2e-artifacts"
            assert stored.result["evidence_digest_sha256"]
            assert worker.poll() is None

            # Scrape the real worker-local Prometheus endpoint while its
            # independent process remains alive; assert bounded outcome labels.
            import urllib.request
            with urllib.request.urlopen(
                f"http://127.0.0.1:{metrics_port}/metrics", timeout=3
            ) as response:
                metrics_text = response.read().decode("utf-8")
            assert 'scc_cayu_worker_task_attempts_total{outcome="completed"} 1.0' in metrics_text
            assert "scc_cayu_worker_task_handler_duration_seconds_count 1.0" in metrics_text

            reopened = build_e2e_app()
            try:
                durable = asyncio.run(reopened.task_store.load_task(task.id))
                assert durable is not None and durable.status.value == "completed"
                assert durable.result["verification_link"]["test_case_id"] == case.test_case_id
                assert durable.result["artifact_readback_verified"] is True
                expected_traceparent = f"00-{expected_trace_id}-{expected_parent_span_id}-01"
                assert durable.result["traceparent"] == expected_traceparent
                artifact = asyncio.run(
                    reopened.get_environment("local").environment.artifact_store.read_bytes(
                        durable.result["artifact_id"], max_bytes=65536
                    )
                )
                assert artifact.truncated is False
                assert hashlib.sha256(artifact.content).hexdigest() == durable.result["evidence_digest_sha256"]
                assert artifact.metadata.metadata["traceparent"] == expected_traceparent
            finally:
                asyncio.run(reopened.aclose())

        # Read back actual OTLP protobuf emitted by the independent worker after
        # graceful harness shutdown flushes its BatchSpanProcessor.
        deadline = time.monotonic() + 10
        exported_spans = []
        while time.monotonic() < deadline:
            with otlp_lock:
                exported_spans = [
                    span
                    for request in otlp_requests
                    for resource in request.resource_spans
                    for scope in resource.scope_spans
                    for span in scope.spans
                ]
            if exported_spans:
                break
            time.sleep(0.05)
        assert exported_spans, "verification worker did not export OTLP spans"
        assert any(
            span.trace_id == bytes.fromhex(expected_trace_id)
            and span.parent_span_id == bytes.fromhex(expected_parent_span_id)
            for span in exported_spans
        ), "verification worker OTLP span lost the producer trace context"
    finally:
        otlp_server.shutdown()
        otlp_server.server_close()
        otlp_thread.join(timeout=5)
        asyncio.run(app.aclose())
        probe.shutdown()
        probe.server_close()
        probe_thread.join(timeout=5)
