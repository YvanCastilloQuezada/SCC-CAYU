"""Application-wide runtime policy and collaborator construction seam."""

from dataclasses import dataclass

from cayu import CayuConfig
from cayu.context import RequestFootprintConfig
from cayu.observability import EventSink, OpenTelemetryEventSink

from configuration.settings import (
    configured_memory_evidence_key,
)


@dataclass(frozen=True, slots=True)
class RuntimeOptions:
    config: CayuConfig
    enable_logging: bool
    event_sinks: tuple[EventSink, ...]
    knowledge_review_namespace: str | None
    request_footprint: RequestFootprintConfig


def build_runtime_options() -> RuntimeOptions:
    """Construct the selected event-sink profile without starting lifecycle work."""

    return RuntimeOptions(
        config=CayuConfig(),
        enable_logging=True,
        event_sinks=_environment_event_sinks(),
        knowledge_review_namespace="project:cayu-app:agent:cayu-app",
        request_footprint=_request_footprint_config(),
    )


def _environment_event_sinks() -> tuple[EventSink, ...]:
    """Export traces and counts over OTLP when OTEL_EXPORTER_OTLP_ENDPOINT is set."""

    sink = OpenTelemetryEventSink.from_environment()
    return () if sink is None else (sink,)


def _request_footprint_config() -> RequestFootprintConfig:
    key = configured_memory_evidence_key()
    if len(key.encode("utf-8")) < 32:
        raise RuntimeError("the memory evidence key must contain at least 32 bytes")
    return RequestFootprintConfig(
        fingerprint_key_id="standard-local-v1",
        fingerprint_key=key,
    )
