"""Shared W3C trace-context and loopback metrics helpers for native CAYU workers."""
from __future__ import annotations

import re
from typing import Any

from opentelemetry import context as otel_context, propagate
from prometheus_client import start_http_server

_TRACEPARENT_V00 = re.compile(r"^00-[0-9a-f]{32}-[0-9a-f]{16}-[0-9a-f]{2}$")


def _valid_traceparent(value: Any) -> bool:
    if not isinstance(value, str) or not _TRACEPARENT_V00.fullmatch(value):
        return False
    parts = value.split("-")
    return parts[1] != "0" * 32 and parts[2] != "0" * 16


def capture_current_traceparent() -> str | None:
    """Serialize the current trusted OpenTelemetry context as W3C traceparent."""
    carrier: dict[str, str] = {}
    propagate.inject(carrier)
    value = carrier.get("traceparent")
    return value if _valid_traceparent(value) else None


def attach_remote_traceparent(value: str | None):
    """Extract a valid W3C parent; invalid/absent metadata yields a fresh root context."""
    if not _valid_traceparent(value):
        return otel_context.Context()
    extracted = propagate.extract({"traceparent": value})
    span_context = otel_context.get_value("current-span", extracted)
    if span_context is None:
        return otel_context.Context()
    return extracted


def start_loopback_worker_metrics_server(port_value: str | None, *, setting_name: str):
    """Start the existing default Prometheus registry on loopback, when configured."""
    if not port_value or not port_value.strip():
        return None, None
    try:
        port = int(port_value.strip())
    except ValueError as exc:
        raise RuntimeError(f"{setting_name} must be an integer") from exc
    if not 1 <= port <= 65535:
        raise RuntimeError(f"{setting_name} must be between 1 and 65535")
    return start_http_server(port, addr="127.0.0.1")
