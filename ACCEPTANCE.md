## Estado de integración vigente — 2026-12-27

Las quince capacidades transversales y de plataforma están declaradas **implementadas e integradas** en la línea canónica. La matriz y los límites de aceptación están centralizados en [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md), sección “Estado consolidado de capacidades”. No se deben reabrir como diseños pendientes ni duplicar sus motores.

**Distinción obligatoria:** integración de código no equivale a E2E aceptada. La ejecución integral SCC HTTP → CAYU HTTP → worker nativo → ArtifactStore/recibo v2 → readback/reconciliación y recovery continúa como gate de aceptación. No declarar E2E PASS ni producción habilitada hasta ejecutar esa corrida en el mismo SHA y conservar evidencia.

# Acceptance matrix

**Alcance:** esta matriz conserva los checks del scaffold CAYU 0.28.0. No es la matriz de aceptación integral de SCC–CAYU. La E2E gobernada entre procesos, worker nativo, recibo, readback y recuperación se rige por [00-RUTA-COMPLETA-E2E-SCC-CAYU.md](00-RUTA-COMPLETA-E2E-SCC-CAYU.md) y por el documento rector [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md).

| Gate | Test | Evidence required | State |
|---|---|---|---|
| Version | `uv run cayu version` | exact 0.28.0 | Not run |
| Scaffold integrity | `cayu inspect --json` | valid generated manifest | Not run |
| Static app check | `cayu check --fail-on warning --json` | zero warnings/errors | Not run |
| Unit tests | `uv run pytest -q` | full passing output | Not run |
| Behavioral eval | `uv run cayu eval run` | report with pass/fail details | Not run |
| Live provider | provider smoke script | actual completed inference | Blocked: provider not selected |
| Persistence | restart test | same task/session state after restart | Not run |
| Approval | gated side-effect test | effect not run before approval | Not run |
| Docker | Compose build and health | container health and logs | Not run |
| Security | auth/loopback/network tests | observed settings and denied unauthorized requests | Not run |

No item may be marked PASS based on successful file creation alone.


## Acceptance gate — native CAYU task creation receipt

A governed E2E is not accepted as replay-safe until the SCC operation identity and request digest are passed through a supported public CAYU boundary that invokes native `TaskCreationOperation` and returns its durable receipt. The current public scoped `POST /tasks` route invokes `TaskStore.create_task`; deterministic task IDs and existing-task lookup do not prove atomic create/replay after an ambiguous timeout. Required tests: exact replay, conflicting content under the same operation ID, restart recovery, cancellation after commit and receipt-write rollback.


## Acceptance gate — intake y lifecycle

La aceptación del flujo requiere pruebas que acrediten:

1. Copilot recibe y conserva la solicitud original sin exigir requisitos prematuros.
2. SCC registra el encargo en estado pendiente y no lo marca como aprobado.
3. Memory Manager recupera contexto con procedencia y no sustituye hechos faltantes por supuestos.
4. La clasificación A/B/C es trazable y puede corregirse con nueva evidencia.
5. Discovery, prefactibilidad y factibilidad preceden a la definición formal y la decisión SCC queda registrada.
6. Una decisión desfavorable bloquea definición/ejecución en el alcance correspondiente.
7. Una decisión favorable no equivale por sí sola a autorización de ejecución.
8. La autorización queda vinculada al Snapshot/digest exactos; un cambio material invalida el despacho anterior según política.
9. QCID/SCC no aceptan automáticamente por el estado terminal de una tarea CAYU.

Estos criterios están documentados; no se marcan PASS hasta que existan pruebas ejecutadas con evidencia reproducible.


## Blocking gate — secuencia persistente de lifecycle

Los siguientes controles son bloqueantes y permanecen **NOT VERIFIED**:

- Ruta A: correspondencia inequívoca entre sus doce fases canónicas y los diez contratos históricos A1–A10; Discovery, prefactibilidad, factibilidad y decisión SCC deben ocurrir en el orden normativo antes de la definición formal.
- Ruta A/B/C: el almacén SCC debe rechazar una transición que no tenga predecesor aceptado, que cambie de ruta indebidamente o que intente avanzar desde una etapa rechazada/devuelta/bloqueada.
- La comprobación de predecesor debe ejecutarse dentro de la misma transacción que persiste la transición, con aislamiento frente a carreras concurrentes.
- La idempotencia debe devolver el mismo resultado ante replay exacto y rechazar reutilización de clave con contenido distinto.
- Reapertura del almacén y recuperación deben preservar el orden y la integridad de la cadena.

La inspección de `SQLiteGovernanceStore.commit_transition()` encontró validación de decisión exacta e idempotencia, pero no una comprobación visible del predecesor. No marcar estos controles PASS hasta añadir pruebas reproducibles y ejecutarlas.
