# 🏛️ SCC-CAYU: Sistema de Gobernanza de IA de Clase Mundial

[![Tests](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/workflows/test.yml/badge.svg)](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/workflows/test.yml)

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

## Programa de ingeniería de clase mundial

La mejora de SCC-CAYU se organiza en seis dimensiones transversales: confianza visible, métricas de entrega, seguridad y calidad, contribución, madurez operativa e integridad conceptual. Su integración, criterios de aceptación, estado inicial y secuencia de ejecución se mantienen en el [World-Class Engineering Roadmap](docs/WORLD_CLASS_ENGINEERING_ROADMAP.md). Este roadmap no declara certificación ni sustituye la evidencia de CI del SHA actual.

## 📜 Expedientes y estado de evidencia

| Expediente | Enfoque | Estado |
|------------|---------|--------|
| **70** | Resolvedor Global, Gates Criptográficos, Validación de Dossiers | Implementación existente; validar evidencia del HEAD actual |
| **71** | Observabilidad (Telemetría, Logs, Métricas) + DX | Parcial; falta demostrar instrumentación E2E distribuida |
| **72** | MLOps (Prompts, Evaluación) + Resiliencia | Requiere evidencia actual de gates y evaluación |
| **73** | Seguridad Avanzada (Vault, SBOM) | Parcial; revisar adopción runtime y validación CI |

---
*Estado de ingeniería sujeto a evidencia reproducible por commit; diciembre de 2026.*
