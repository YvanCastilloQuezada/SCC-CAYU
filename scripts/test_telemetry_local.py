import sys
sys.path.insert(0, 'packages/opc_agents/src')

from opc_agents.telemetry.tracer import setup_tracer
from opc_agents.intake_analyzer_instrumented import IntakeAnalyzer
from opc_agents.global_resolver_instrumented import GlobalResolver

print("🔧 Configurando OpenTelemetry para salida en consola (JSON)...")
setup_tracer(service_name="scc-cayu-test", environment="development")

print("\n🚀 Probando IntakeAnalyzer instrumentado...")
analyzer = IntakeAnalyzer()
result = analyzer.analyze_intake("El sistema debe ser 100% offline pero sincronizar en tiempo real con AWS.")
print(f"✅ Resultado: {result.recommendation} (Score: {result.overall_clarity_score})")

print("\n🚀 Probando GlobalResolver instrumentado...")
resolver = GlobalResolver(governance_store=None, route_a_ledger=None)
anomalies = resolver.resolve_project(project_id="PRJ-TEST-001", route="A")
print(f"✅ Anomalías detectadas: {len(anomalies)}")

print("\n🎉 ¡Telemetría funcionando! Revisa la salida de arriba para ver los JSON de las trazas (spans).")
