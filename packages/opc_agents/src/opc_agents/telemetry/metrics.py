from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

intake_analysis_total = Counter('scc_intake_analysis_total', 'Total intake analyses', ['recommendation'])
resolver_anomalies_total = Counter('scc_resolver_anomalies_total', 'Total anomalies detected', ['anomaly_type', 'severity'])
resolve_duration_seconds = Histogram('scc_resolve_duration_seconds', 'Time spent resolving', buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0])

def get_metrics() -> str: return generate_latest().decode('utf-8')
def get_content_type() -> str: return CONTENT_TYPE_LATEST
