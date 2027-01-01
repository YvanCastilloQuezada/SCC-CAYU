"""Prometheus instruments shared by the existing OPC/CAYU runtime.

All labels are bounded enums. Project, task, request, receipt and user identifiers
belong in traces/logs, never in metric labels.
"""
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

intake_analysis_total = Counter(
    "scc_intake_analysis_total",
    "Total intake analyses",
    ["recommendation"],
)
resolver_anomalies_total = Counter(
    "scc_resolver_anomalies_total",
    "Total anomalies detected",
    ["anomaly_type", "severity"],
)
resolve_duration_seconds = Histogram(
    "scc_resolve_duration_seconds",
    "Time spent resolving",
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0],
)

cayu_worker_tasks_total = Counter(
    "scc_cayu_worker_task_attempts_total",
    "Native CAYU worker task-handler attempts by terminal handler outcome",
    ["outcome"],
)
cayu_worker_task_duration_seconds = Histogram(
    "scc_cayu_worker_task_handler_duration_seconds",
    "Duration of one native CAYU task-handler attempt in seconds",
    buckets=[0.1, 1.0, 5.0, 15.0, 60.0, 300.0, 900.0, 1800.0, 3600.0],
)
cayu_worker_task_failures_total = Counter(
    "scc_cayu_worker_task_failures_total",
    "Native CAYU task-handler failures grouped by bounded failure class",
    ["failure_class"],
)


def get_metrics() -> str:
    return generate_latest().decode("utf-8")


def get_content_type() -> str:
    return CONTENT_TYPE_LATEST
