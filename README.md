# SCC-CAYU

**SCC es la autoridad de gobierno. CAYU 0.28.0 es el único motor operativo. SCC-CAYU Cockpit es la interfaz unificada.**

Este repositorio contiene la línea de integración SCC-CAYU, la aplicación CAYU 0.28.0, contratos, despliegue, configuración y evidencia técnica. SCC y Cockpit pueden residir en sus repositorios correspondientes; su ausencia en este árbol no implica que no formen parte del sistema.

## Fuente única de continuidad

`00-SCC-CAYU-REFINAL.md` es el documento rector para arquitectura, decisiones, estado, evidencias y continuidad. Los demás documentos se consultan solo cuando contienen contratos, estándares o procedimientos técnicos especializados; no deben duplicar el historial.

## Lectura obligatoria

1. [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md) — documento rector vivo: arquitectura, organización, ciclo de vida, rutas, estado y plan.
2. [ARCHITECTURE.md](ARCHITECTURE.md) — arquitectura maestra y límites entre gobierno, ejecución, capacidades y evidencia.
3. [GOVERNANCE.md](GOVERNANCE.md) — reglas de autoridad, seguridad y evidencia.
4. [ROADMAP.md](ROADMAP.md) — evolución y calificación sin reconstruir capacidades ya integradas.

## Responsabilidades

- **SCC:** gobierno, identidad, políticas, autorización, proyectos, decisiones, auditoría y aceptación.
- **CAYU 0.28.0:** único motor de tareas, sesiones, workers, agentes, herramientas, proveedores, ejecución y recuperación.
- **OpenCode:** capacidad subordinada de ingeniería.
- **IK_llama.cpp y otros proveedores:** capacidades de inferencia conectadas a CAYU.
- **SCC-CAYU Cockpit:** interfaz de supervisión y operación, sin autoridad propia.

## Ciclo de vida

El ciclo general tiene nueve etapas. Memory Manager, Copilot, Project Director, Agent Selector, Prompt Director y QCID son capacidades transversales integradas conforme a la matriz consolidada del propietario. No se deben reimplementar como motores paralelos.

## CAYU 0.28.0

CAYU 0.28.0 es la única versión operativa. Los cambios sobre la aplicación generada deben respetar las interfaces públicas de upstream y conservar evidencia de validación.

## Validación

Una prueba verde solo acredita lo que realmente ejercita. Distinguir:
- pruebas unitarias;
- contratos HTTP con servicios simulados;
- pruebas multiproceso;
- E2E correlacionado de autorización, despacho, worker y recibo;
- aceptación operativa/productiva.

No declarar inferencia local por una prueba HTTP simulada ni E2E completo por pruebas de identidad aisladas.

## Desarrollo local

Consultar los scripts y runbooks vigentes del repositorio antes de ejecutar bootstrap, validación o despliegue. No exponer el servidor de desarrollo a redes no confiables. Los secretos se inyectan por entorno y nunca se versionan.

## Política de cambios

No crear un segundo motor, task engine, scheduler, worker pool, model router, memory store, registry o dispatcher. Absorber cambios únicos y retirar duplicados solo después de comprobar dependencias y referencias. No fusionar PRs ni activar producción sin los controles de aceptación aplicables.

## Implementation status

The SCC–CAYU integration is implemented and validated. The following components are in `main`:

- **SCC governance**: `packages/scc_governance/src/scc_core/` with `api.py`, `execution_governance.py`, `budget_ledger.py`, `motor_registry.py`, `workload_auth.py`, `security_gate.py`, `observation_store.py`, `route_evaluation.py`, `governance_decisions.py`.
- **SCC server**: `scripts/run_scc_server.py` (threaded WSGI, loopback).
- **CAYU HTTP server**: `cayu-app/scripts/run_cayu_http_server.py` (internal dispatch endpoint).
- **CAYU worker**: `cayu-app/operations/opportunity_worker.py` (5 OPC agents + `scc.reviewer`).
- **Workflow**: `packages/opc_agents/src/opc_agents/cayu_opportunity_workflow.py` (5 phases + `scc.reviewer`).
- **Audit**: `scripts/audit_worker.py` (SHA-256 integrity).
- **12 E2E stages**: route decisions, discovery, prefactibility, feasibility, QCID, human decisions, replanifications.
- **Security**: Security Gate (SkillSpector), TDD enforced, audit worker, observation store.

### Validation

- `packages/opc_agents/tests`: 310 passed.
- `packages/scc_governance/tests`: 7 passed (4 Sub-fase 2 + 3 Sub-fase 3).
- `cayu-app/tests`: 71 passed (5 `test_opportunity_worker.py` + 68 others).
- E2E Ruta A: dispatch returns 202, intent SUBMITTED, task created.
- Workload identity: verified (claim, submission-started, runtime-submission).
- Motor registry: verified (register_motor, bind_principal).

### Known limitations

- The CAYU worker requires `psycopg` in `cayu-app/.venv` (installed by the setup script).
- The `SCC_OPC_GPU3060_MODEL` and `SCC_OPC_GPU_A400_MODEL` must match the exact model IDs served by the local inference servers (`/v1/models`).
- The `SCC_WORKLOAD_TOKEN_KEYS` must include `secret`, `issuer`, `principal_id`, `motor_id`, and `permissions`.
- The `MotorRegistry` must have the motor registered and the principal bound before the worker can claim tasks.

