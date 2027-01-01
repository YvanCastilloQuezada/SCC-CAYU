from __future__ import annotations

from prometheus_client import REGISTRY

from opc_agents.telemetry.metrics import (
    cayu_worker_task_duration_seconds,
    cayu_worker_tasks_total,
    get_content_type,
    get_metrics,
)


def test_cayu_worker_metrics_have_bounded_dimensions_and_export():
    assert cayu_worker_tasks_total._labelnames == ("outcome",)
    assert cayu_worker_task_duration_seconds._labelnames == ()

    cayu_worker_tasks_total.labels(outcome="failed").inc()
    cayu_worker_task_duration_seconds.observe(0.25)

    exposition = get_metrics()
    assert "scc_cayu_worker_task_attempts_total" in exposition
    assert "scc_cayu_worker_task_handler_duration_seconds" in exposition
    assert 'outcome="failed"' in exposition
    assert "project_id" not in exposition
    assert "task_id" not in exposition
    assert "dispatch_intent_id" not in exposition
    assert get_content_type().startswith("text/plain")
