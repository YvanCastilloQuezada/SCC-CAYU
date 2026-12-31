"""
Tests para el módulo de telemetría.

Valida que las trazas se generen correctamente.
"""
import pytest
from opentelemetry.sdk.trace.export.in_memory import InMemorySpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor

from opc_agents.intake_analyzer_instrumented import IntakeAnalyzer
from opc_agents.global_resolver_instrumented import GlobalResolver

@pytest.fixture
def memory_exporter():
    """Exporter en memoria para capturar spans."""
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    
    from opentelemetry import trace
    trace.set_tracer_provider(provider)
    
    return exporter

def test_intake_analyzer_creates_traces(memory_exporter):
    """Valida que IntakeAnalyzer genere trazas."""
    analyzer = IntakeAnalyzer()
    
    result = analyzer.analyze_intake("The system must be fast")
    
    # Verificar que se generaron spans
    spans = memory_exporter.get_finished_spans()
    assert len(spans) >= 3  # analyze_intake, call_llm, parse_response
    
    # Verificar span principal
    main_span = next(s for s in spans if s.name == "analyze_intake")
    assert "intake.length" in main_span.attributes
    assert "intake.hash" in main_span.attributes
    assert main_span.attributes["analysis.completed"] is True
    
    # Verificar span de LLM
    llm_span = next(s for s in spans if s.name == "call_llm")
    assert "llm.base_url" in llm_span.attributes
    assert "llm.model" in llm_span.attributes
    
    # Verificar span de parsing
    parse_span = next(s for s in spans if s.name == "parse_response")
    assert "analysis.findings_count" in parse_span.attributes
    assert "analysis.clarity_score" in parse_span.attributes

def test_global_resolver_creates_traces(memory_exporter):
    """Valida que GlobalResolver genere trazas."""
    resolver = GlobalResolver(governance_store=None, route_a_ledger=None)
    
    anomalies = resolver.resolve_project("PRJ-001", "A")
    
    # Verificar que se generaron spans
    spans = memory_exporter.get_finished_spans()
    assert len(spans) >= 4  # resolve_project, validate_evidence, detect_anomalies, detect_duplicates
    
    # Verificar span principal
    main_span = next(s for s in spans if s.name == "resolve_project")
    assert main_span.attributes["project.id"] == "PRJ-001"
    assert main_span.attributes["project.route"] == "A"
    assert main_span.attributes["resolution.completed"] is True
    
    # Verificar span de validación
    evidence_span = next(s for s in spans if s.name == "validate_evidence")
    assert "evidence.stages_checked" in evidence_span.attributes
    assert "evidence.valid" in evidence_span.attributes
    
    # Verificar span de anomalías
    anomaly_span = next(s for s in spans if s.name == "detect_anomalies")
    assert "anomalies.found" in anomaly_span.attributes
    
    # Verificar span de duplicados
    duplicate_span = next(s for s in spans if s.name == "detect_duplicates")
    assert "duplicates.found" in duplicate_span.attributes

def test_telemetry_exports_to_console():
    """Valida que la telemetría pueda exportar a consola."""
    from opc_agents.telemetry.tracer import setup_tracer
    
    # Configurar para desarrollo (consola)
    provider = setup_tracer("test-service", "development")
    
    assert provider is not None
    
    # Limpiar para otros tests
    from opentelemetry import trace
    trace._TRACER_PROVIDER = None
