# 🏛️ SCC-CAYU: Sistema de Gobernanza de IA de Clase Mundial

[![Tests](https://img.shields.io/badge/tests-700%2B%20passing-brightgreen)]()
[![Coverage](https://img.shields.io/badge/coverage-Enterprise%20Grade-blue)]()

SCC-CAYU es una plataforma de gobernanza de IA de nivel empresarial para gestionar el ciclo de vida completo de expedientes técnicos con trazabilidad, resiliencia y seguridad de vanguardia.

## 🏆 5 Pilares de Clase Mundial

### 👁️ 1. Observabilidad (God-Mode)
- Trazabilidad distribuida con **OpenTelemetry** (trace_id inyectado automáticamente)
- Logging estructurado JSON con structlog
- Métricas de negocio/sistema para **Prometheus/Grafana**

### 🛡️ 2. Seguridad Zero-Trust
- Gestión de secretos con **HashiCorp Vault** (fallback a env vars)
- **SBOM** automático (SPDX + CycloneDX) para auditoría de cadena de suministro
- Integridad criptográfica con cadenas SHA-256

### 🧠 3. MLOps y Gobernanza de IA
- **Prompts como Código**: Versionado con PromptRegistry
- **Evaluación Continua**: Pipeline LLM-as-a-Judge con scoring automático
- **Circuit Breakers**: Protección contra fallos del LLM con fallback elegante

### ⚡ 4. Resiliencia Total
- **Idempotencia**: Decorador @idempotent anti-duplicados
- **Reintentos**: @retry_with_backoff con jitter exponencial
- **Rate Limiting**: Token Bucket para proteger API y LLM

### 🛠️ 5. Experiencia de Desarrollo (DX)
- Entorno reproducible con **DevContainers** (Python 3.13)
- Guardias de calidad: **Pre-commit** (Ruff + MyPy)
- Documentación API viva (docs/RESOLVER_GLOBAL_API.md)

## 🚀 Inicio Rápido

~~~bash
# Con DevContainer (recomendado): abrir en VS Code con extensión Dev Containers
# O localmente:
pip install -e .
pre-commit install
python -m pytest
~~~

## 📜 Expedientes Completados

| Expediente | Enfoque | Estado |
|------------|---------|--------|
| **70** | Resolvedor Global, Gates Criptográficos, Validación de Dossiers | ✅ 100% |
| **71** | Observabilidad (Telemetría, Logs, Métricas) + DX | ✅ 100% |
| **72** | MLOps (Prompts, Evaluación) + Resiliencia | ✅ 100% |
| **73** | Seguridad Avanzada (Vault, SBOM) | ✅ 100% |

---
*Arquitecto: Yvan Castillo | Certificado Enterprise-Grade | Diciembre 2026*
