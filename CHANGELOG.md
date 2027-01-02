# 📜 Changelog

## [2026.12.31] - Certificación Clase Mundial

### 🏆 Expediente 73: Seguridad Avanzada
- VaultClient con fallback automático a env vars
- SecretManager centralizado (DB, LLM, JWT)
- Generador SBOM (SPDX + CycloneDX)

### ⚡ Expediente 72: MLOps y Resiliencia
- PromptRegistry para versionado de prompts
- Evaluación continua LLM-as-a-Judge
- CircuitBreaker, @idempotent, @retry_with_backoff, RateLimiter

### 👁️ Expediente 71: Observabilidad y DX
- OpenTelemetry en IntakeAnalyzer y GlobalResolver
- structlog con inyección automática de trace_id
- Endpoint /metrics para Prometheus
- .devcontainer + .pre-commit-config.yaml (Ruff + MyPy)

### 🏛️ Expediente 70: Gobernanza Base
- Resolvedor Global (4 pilares de detección)
- Gates criptográficos (Anteproyecto + Factibilidad)
- 700+ tests pasando
