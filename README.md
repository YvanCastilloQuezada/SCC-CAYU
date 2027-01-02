# 🏛️ SCC-CAYU: Sistema de Gobernanza de IA de Clase Mundial

[![Tests](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/workflows/test.yml/badge.svg)](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/workflows/test.yml)

SCC-CAYU es una plataforma de gobernanza de IA de nivel empresarial para gestionar el ciclo de vida completo de expedientes técnicos con trazabilidad, resiliencia y seguridad de vanguardia.

## Arquitectura y límites de evidencia

- **SCC** es la autoridad de gobernanza, identidad, política y aceptación.
- **CAYU 0.37.0** es el único motor operativo de tareas y workers.
- **OPC Agents** aporta contratos, adaptadores y capacidades de agentes; no crea un segundo motor.
- Los almacenes canónicos conservan decisiones y evidencias. Los adaptadores no sustituyen a sus autoridades.

La existencia de una librería o configuración no demuestra su adopción en runtime. Los estados de seguridad, observabilidad, recuperación y producción se publican solo cuando existe evidencia verificable para el commit evaluado.

## Inicio rápido

Requisitos: Git, Python administrado por `uv`, `uv` 0.13.x y Docker Engine/Compose para la prueba de contenedor.

Clonar el repositorio y validar los paquetes por separado:

```bash
git clone https://github.com/YvanCastilloQuezada/SCC-CAYU.git
cd SCC-CAYU

# SCC Governance
cd packages/scc_governance
uv sync --extra test
uv run --extra test python -m pytest -q
cd ../..

# OPC Agents
cd packages/opc_agents
uv sync --extra test
uv run python -m pytest -q
cd ../..

# CAYU 0.37.0 + integración
cd cayu-app
uv sync
uv run python -m cayu check --fail-on warning --json
uv run python -m pytest -q
cd ..
```

Los comandos reflejan los paquetes y grupos declarados. La suite de CAYU requiere el entorno y servicios que indiquen sus propias pruebas; no equivale a un E2E empresarial SCC→CAYU. Para reproducir exactamente CI, usar el workflow [Tests](.github/workflows/test.yml).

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
