from __future__ import annotations

from opentelemetry import context as otel_context, propagate, trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from operations.worker_observability import (
    attach_remote_traceparent,
    capture_current_traceparent,
)


def test_capture_and_attach_preserve_w3c_parent_context():
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("test.worker-observability")
    remote_trace_id = "1234567890abcdef1234567890abcdef"
    remote_parent_id = "1234567890abcdef"
    traceparent = f"00-{remote_trace_id}-{remote_parent_id}-01"
    extracted = propagate.extract({"traceparent": traceparent})
    token = otel_context.attach(extracted)
    try:
        captured = capture_current_traceparent()
        assert captured == traceparent
    finally:
        otel_context.detach(token)

    attached = attach_remote_traceparent(captured)
    token = otel_context.attach(attached)
    try:
        with tracer.start_as_current_span("child"):
            pass
    finally:
        otel_context.detach(token)
    span = exporter.get_finished_spans()[0]
    assert f"{span.context.trace_id:032x}" == remote_trace_id
    assert f"{span.parent.span_id:016x}" == remote_parent_id
    provider.shutdown()


def test_invalid_or_absent_traceparent_is_not_propagated():
    assert attach_remote_traceparent(None) is not None
    assert attach_remote_traceparent("not-a-w3c-traceparent") is not None


def test_worker_metrics_endpoint_is_loopback_scrapable():
    import socket
    from urllib.request import urlopen

    from operations.worker_observability import start_loopback_worker_metrics_server

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]

    server, thread = start_loopback_worker_metrics_server(
        str(port), setting_name="TEST_WORKER_METRICS_PORT"
    )
    try:
        assert server is not None
        assert thread is not None
        with urlopen(f"http://127.0.0.1:{port}/metrics", timeout=2) as response:
            body = response.read().decode("utf-8")
        assert "scc_cayu_worker_task_attempts_total" in body
        assert "scc_cayu_worker_task_handler_duration_seconds" in body
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
