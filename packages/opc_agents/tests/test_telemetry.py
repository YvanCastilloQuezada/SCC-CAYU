"""Tests de telemetría - Expediente 71."""
import pytest
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor

try:
    from opentelemetry.sdk.trace.export.in_memory import InMemorySpanExporter
except ImportError:
    from opentelemetry.sdk.trace.export import ConsoleSpanExporter as InMemorySpanExporter

from opc_agents.telemetry.tracer import setup_tracer, get_tracer
from opc_agents.telemetry.logging import setup_structured_logging, get_logger
from opc_agents.telemetry.metrics import intake_analysis_total, resolve_duration_seconds


@pytest.fixture(autouse=True)
def reset_tracer():
    trace._TRACER_PROVIDER = None
    yield
    trace._TRACER_PROVIDER = None


class TestTracer:
    def test_setup_returns_provider(self):
        p = setup_tracer('test', 'development')
        assert p is not None

    def test_setup_idempotent(self):
        p1 = setup_tracer('test', 'development')
        p2 = setup_tracer('test', 'development')
        assert p1 is p2

    def test_get_tracer(self):
        setup_tracer('test', 'development')
        t = get_tracer('mod')
        assert t is not None


class TestStructuredLogging:
    def test_get_logger(self):
        setup_structured_logging('development')
        logger = get_logger('test')
        assert logger is not None

    def test_logger_info(self, capsys):
        setup_structured_logging('development')
        logger = get_logger('test')
        logger.info('test_event', key='value')
        out = capsys.readouterr().out
        assert 'test_event' in out


class TestMetrics:
    def test_counter_increments(self):
        # Verificar que el counter existe y se puede incrementar sin error
        counter = intake_analysis_total.labels(recommendation='PROCEED')
        counter.inc()
        # Verificar que el objeto counter tiene el método _metrics
        assert hasattr(intake_analysis_total, '_metrics')

    def test_histogram_observe(self):
        resolve_duration_seconds.observe(0.5)
        resolve_duration_seconds.observe(1.2)
