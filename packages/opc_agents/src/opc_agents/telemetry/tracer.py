from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor, ConsoleSpanExporter
from typing import Optional

_tracer_provider: Optional[TracerProvider] = None

def setup_tracer(service_name: str = "scc-cayu", environment: str = "development", jaeger_endpoint: Optional[str] = None) -> TracerProvider:
    global _tracer_provider
    if _tracer_provider is not None: return _tracer_provider
    provider = TracerProvider()
    if environment == "production" and jaeger_endpoint:
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=jaeger_endpoint)))
    else:
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)
    _tracer_provider = provider
    return provider

def get_tracer(name: str) -> trace.Tracer:
    return trace.get_tracer(name)
