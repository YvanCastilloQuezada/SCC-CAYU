# Recepción de proyectos y enrutamiento de agentes SCC–OPC–CAYU

Fecha: 2026-12-25  
Estado: contrato de enrutamiento inicial implementado; ejecución integral de las rutas no declarada como E2E.

## Decisión arquitectónica

La recepción no debe convertir todos los proyectos en una evaluación de oportunidad ni asignar siempre el mismo equipo de cinco agentes.

- **SCC** conserva identidad, permisos, presupuesto, autorizaciones, decisiones, gates y aceptación.
- **OPC Agent Director** analiza el contexto, recomienda los especialistas del catálogo y compila prompts/manifiestos por proyecto y tarea.
- **CAYU 0.28.0** ejecuta los agentes, workflows, tareas, sesiones y herramientas autorizadas.
- **Project Director** conserva objetivos, planes y continuidad del proyecto.
- **Memory Manager** recupera y registra memoria contextual del proyecto dentro de sus límites de acceso.
- **Copilot** recibe la solicitud, mantiene el diálogo y coordina el trabajo autorizado.
- **Agent Selector** recomienda agentes a partir del catálogo y la cobertura requerida; la coincidencia léxica es una ayuda, no prueba semántica.
- **Prompt Director** compone instrucciones contextualizadas, versionadas y ligadas a proyecto/tarea.
- **QCID** supervisa evidencia, calidad, hallazgos, gates y mejora continua. No autoriza ejecución ni se autoaprueba.

Estas funciones son transversales; no son cinco agentes ejecutores ni sustituyen a los especialistas de OPC/CAYU.

## Los dos tipos de proyecto

La clasificación exige un dato explícito `project_kind`. No se infiere por lenguaje libre.

| Entrada | Ruta | Primera etapa | Objetivo |
|---|---|---|---|
| `NEW` | A | A1 — Estudio preliminar | Formular problema, usuarios, oportunidad, alternativas y evidencia inicial para un producto nuevo. |
| `EXISTING` | B | B1 — Diagnóstico y descubrimiento | Levantar línea base del activo existente sin modificar código, datos ni infraestructura. |
| Ausente / inválido | Sin ruta | Aclaración | No asignar ni ejecutar agentes hasta resolver si el activo es nuevo o existente. |

Ruta A tiene diez etapas. Ruta B tiene siete. Son expedientes, decisiones y criterios distintos; no se mezclan ni se renumeran entre sí.

## Asignación inicial

### Ruta A — Producto nuevo

Primera asignación:
- `sdlc.discovery`: problema, usuarios, necesidad, alcance inicial y oportunidad.
- `sdlc.customer_discovery`: hipótesis de usuario, evidencia de demanda, entrevistas/validación y necesidades por segmento.

El comité de oportunidad puede activarse por `new_product_proposal`, solicitud explícita o gate de oportunidad/inversión. No reemplaza las etapas A1–A10.

### Ruta B — Producto existente

Primera asignación:
- `sdlc.discovery`: propósito, usuarios, flujos, alcance y contexto actual.
- `sdlc.solution_architect`: arquitectura, repositorios, servicios, datos e integraciones.
- `sdlc.security`: seguridad, permisos, secretos (solo referencias), privacidad y riesgos.
- `sdlc.qa`: inventario de pruebas, cobertura y confiabilidad de la línea base.
- `sdlc.documentation`: inventario documental y referencias de evidencia.

B1 es estrictamente de solo lectura. No se ejecutan reparaciones, refactorizaciones, migraciones ni despliegues durante diagnóstico. La evaluación de viabilidad y la estrategia de intervención se desarrollan en B2 y B3, sujetas a revisión SCC.

La lista inicial es una propuesta de cobertura, no una asignación de permisos. Agent Director puede recomendar especialistas de dominio adicionales con el contexto real del proyecto. El catálogo y las restricciones de SCC prevalecen.

## El comité de cinco agentes: función y límites

El workflow `scc-opportunity-evaluation-five-phase` es una evaluación de oportunidad/viabilidad, no el equipo fijo para todas las etapas del proyecto.

| Rol | Agente | Responsabilidad |
|---|---|---|
| Estrategia | `opc.strategy` | Alineación, oportunidad, valor, objetivos y escenarios. |
| Viabilidad técnica | `sdlc.technical_feasibility` | Arquitectura, tecnología, dependencias, factibilidad y riesgos técnicos. |
| Viabilidad financiera | `sdlc.financial_feasibility` | CAPEX/OPEX, ingresos, caja, rentabilidad y sensibilidad. |
| Red Team | `sdlc.red_team` | Refutar dictámenes, encontrar contradicciones, supuestos débiles y riesgos omitidos. |
| Integrador | `sdlc.committee_moderator` | Integrar los dictámenes y objeciones; recomendar GO, NO_GO o PIVOT sin ocultar disenso. |

La ejecución existente realiza tres evaluaciones independientes en paralelo, después Red Team y finalmente Integrador. Verifica el dossier y publica el artefacto para revisión SCC. Requiere autorización SCC, Snapshot y medición completa de uso. El resultado exige decisión humana y no autoriza fondos, contratos ni efectos externos.

En proyectos existentes no se ejecuta automáticamente en B1. Puede activarse cuando se solicita expresamente o cuando la evaluación alcance un gate de viabilidad/inversión definido por SCC.

## Implementación de este cambio

Nuevo módulo: `packages/opc_agents/src/opc_agents/project_intake.py`

- `build_project_intake(event)` valida `project_id` y `request_id`.
- Selecciona Ruta A o B únicamente con `project_kind=NEW|EXISTING`.
- Devuelve la etapa inicial y los agentes iniciales existentes en el catálogo.
- Calcula por separado si la política existente exige comité.
- Devuelve `CLARIFICATION_REQUIRED` y cero asignaciones cuando falta el tipo de proyecto.
- Expone las funciones transversales como responsabilidades de gobierno/orquestación, no como agentes ejecutores.

Pruebas nuevas: `packages/opc_agents/tests/test_project_intake.py`
- Proyecto nuevo → Ruta A y comité de oportunidad.
- Proyecto existente → Ruta B y diagnóstico sin comité forzado.
- Proyecto existente en gate de viabilidad → comité requerido.
- Tipo ausente → aclaración, sin agentes asignados.
- Identidad de proyecto obligatoria.

## Qué está y qué no está conectado

**Existe en el repositorio:**
- Contratos de Ruta A (A1–A10) y Ruta B (B1–B7).
- Verificadores de expedientes y revisiones y `LifecycleGovernanceService`.
- Catálogo OPC, selección determinista, Agent Director, especificación de agentes y diseño de equipos.
- Workflow CAYU de cinco agentes para evaluación de oportunidades.
- Project Director, Memory Manager, Copilot, Agent Selector, Prompt Director y QCID como capacidades del ciclo de vida/gobierno.

**Límite de integración:**
- El módulo nuevo selecciona ruta y genera una propuesta inicial de asignación. No encola tareas CAYU ni ejecuta agentes.
- `maybe_enqueue_committee()` y `handle_committee_task()` son seams que requieren callables de CAYU; el trigger documenta que no es un registro nativo de task.
- `LifecycleGovernanceService` verifica y persiste transiciones, pero no ejecuta el trabajo de cada etapa.
- El paquete de Agent Director compila manifiestos y asignaciones, pero su documentación reconoce que el runtime assignment/CAYU registration no está implementado en ese paquete.
- No se afirma todavía una coordinación automática end-to-end que, desde una única recepción, ejecute todas las etapas A/B, convoque especialistas, recoja sus entregables y solicite la revisión SCC correspondiente.

## Validación

Comando previsto desde `packages/opc_agents`:

```bash
PYTHONPATH=src python -m pytest -q tests/test_project_intake.py
```

Los tests fueron añadidos al repositorio, pero no ejecutados durante este cambio. No declarar PASS, E2E ni despliegue operativo hasta ejecutar la suite y verificar la conexión con el worker CAYU 0.28.0 y el API SCC real.

## Próximo cierre técnico

1. Conectar la recepción autenticada de SCC a `build_project_intake`, usando el proyecto y Snapshot persistidos.
2. Persistir el plan de ruta/etapa/agentes en el registro canónico SCC, con digest e idempotencia; no crear una autoridad paralela.
3. Resolver agentes y perfiles aprobados mediante Agent Director y política SCC; Prompt Director compila manifiestos exactos.
4. Traducir cada asignación aprobada a tareas CAYU nativas con identidad de proyecto, etapa, tarea, Snapshot, autorización y límites.
5. Recibir resultados/artefactos; Project Director actualiza observaciones, QCID evalúa evidencia y Copilot comunica bloqueos/decisiones.
6. Avanzar solo mediante el gate SCC existente y aceptación del expediente exacto. Nunca por la mera finalización de una tarea CAYU.
7. Probar Ruta A y Ruta B en escenarios independientes, incluyendo rechazo, aclaración, reintento, recuperación y aislamiento entre proyectos.
