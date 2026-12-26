# Diseño de persistencia de fases canónicas A/B/C

**Estado:** especificación técnica previa a implementación; no es enforcement runtime.  
**Fecha:** 2026-12-26  
**Rama:** `docs/intake-evaluation-sequence-20261226`

## 1. Objetivo y límites

Persistir el avance de las fases canónicas declaradas por `project_intake.py` sin alterar ni renumerar los contratos históricos de `LifecycleGovernanceService`, sin duplicar el ledger de decisiones SCC y sin convertir el registro de intake en una aprobación.

Identidades distintas:

- `RoutePhaseId`: identidad estable de la fase de proceso (A1–A12, B1–B7, C1–C12).
- `LifecycleContractId`: identidad de contrato histórico de dossier/review (A1–A10, B1–B7, C1–C12).
- `GovernanceDecisionId`: decisión humana SCC registrada y digest-verificada.
- `ExecutionAuthorizationId`: autorización SCC para ejecución, con alcance y Snapshot exactos.

## 2. Fuente de verdad

El almacén SQLite canónico de SCC sigue siendo la única base de datos de gobernanza:

- `governance_decisions` es la fuente de verdad de las decisiones.
- `lifecycle_transitions` es el ledger de contratos históricos.
- `route_c_dossiers`, `route_c_reviews` y `route_c_review_decision_bindings` conservan los registros durables de C.
- El servicio SCC de execution governance conserva autorizaciones e intents.

El registro de fases no copia cuerpos de decisión, dossiers, reviews ni autorizaciones. Debe conservar referencias, digests y alcance para verificar esos objetos desde su fuente canónica.

## 3. Modelo de persistencia propuesto

No implementar como una fila mutable `current_status` que pueda reescribirse. Se propone un ledger append-only `route_phase_events`, con un evento por fase y decisión de cierre, y campos mínimos:

| Campo | Propósito |
|---|---|
| `event_id` | Identificador único del evento de fase. |
| `idempotency_key` | Replay seguro y detección de reutilización conflictiva. |
| `project_id`, `request_id` | Scope obligatorio de la solicitud. |
| `route` | A, B o C; inmutable salvo evento explícito de replanificación. |
| `phase_id` | ID canónico, por ejemplo `A5_DECISION_INVERSION_SCC`. |
| `phase_sequence` | Orden de la fase dentro de su ruta; validado contra catálogo versionado. |
| `phase_catalog_version` | Versión del catálogo de fases y reglas. |
| `phase_event_type` | `PHASE_ACCEPTED`, `PHASE_RETURNED`, `PHASE_REPLANNED` u otro tipo cerrado. |
| `evidence_refs_json` | Referencias verificables a artefactos/evidencias, no copias. |
| `contract_refs_json` | Contratos/dossiers/reviews que aportan evidencia. |
| `decision_id`, `decision_record_digest_sha256` | Decisión SCC exacta y digest íntegro. |
| `snapshot_id`, `snapshot_digest_sha256` | Obligatorios en fase de baseline/autorización según ruta. |
| `authorization_id`, `dispatch_intent_id` | Obligatorios en fase de autorización de ejecución. |
| `actor_id`, `actor_type`, `created_at` | Auditoría de identidad y tiempo. |
| `event_digest_sha256` | Integridad del evento y de su payload canónico. |

La secuencia actual y el estado derivado se calculan desde el ledger; no se actualizan contadores por separado. Deben existir índices únicos por `idempotency_key` y por cierre aceptado de `project_id/request_id/route/phase_id/phase_catalog_version`, con semántica de replanificación definida antes de activar el índice.

## 4. Reglas de aceptación y orden

1. La primera fase de una ruta no puede omitirse; las fases sucesivas requieren el prefijo completo de predecesoras aceptadas.
2. El replay con la misma clave y payload íntegro devuelve el mismo evento; la misma clave con payload diferente falla.
3. Una fase no se acepta por el simple hecho de crear un intake, dossier o asignación de agente.
4. Solo una decisión SCC humana `APPROVED`, vinculada al mismo proyecto, solicitud, ruta, fase/alcance y digest de evidencia, puede cerrar una fase que requiere decisión.
5. `REJECTED` o `RETURNED` no avanzan la secuencia. Se conservan como decisiones/eventos auditables, no se convierten en aceptación.
6. La aprobación de inversión (A5) no autoriza ejecución (A11). Son alcances y decisiones independientes.
7. En A11/C11 se exige autorización SCC activa para el Snapshot/digest exactos y el scope autorizado. La decisión anterior no sustituye esa autorización.
8. A12/C12 requieren receipts vinculados al Snapshot, digest, autorización, intent y ejecutor, además de verificación independiente, QCID y aceptación SCC.
9. Los eventos de cambio de ruta/replanificación deben indicar decisión autorizante, ruta previa/nueva, fases invalidadas o preservadas, nueva baseline y dependencias. Sin ese contrato, el runtime debe seguir rechazando cambios de ruta.
10. Las correcciones/retrabajos no borran la aceptación previa. Se registran como eventos nuevos con referencia al hallazgo y a la fase reabierta.

## 5. Matriz de autoridad y evidencia

| Fase | Autoridad/cierre mínimo |
|---|---|
| A1/B1/C1 recepción/diagnóstico inicial | Registro validado y evidencia de origen; sin aprobación de inversión ni ejecución. |
| A2–A4 / B2–B4 / C2–C5 | Dossier, evidencias y revisión de fase; decisiones de descarte/continuidad donde aplique. |
| A5 / C6 | Decisión humana SCC de inversión o por workstream; no autoriza despacho. |
| A6–A10 / B5–B6 / C7–C10 | Requisitos, arquitectura, seguridad, revisión formal y baseline; cada fase ligada a sus artefactos y decisiones de alcance. |
| A11 / C11 | Autorización SCC de ejecución + dispatch intent + Snapshot/digest exactos + límites de ejecución. |
| A12 / C12 / B7 | Receipts correlacionados, pruebas, reconciliación, QCID, aceptación SCC y handoff operativo. |

Route B no tiene una fase de inversión equivalente a A5/C6: la decisión de intervención debe usar su alcance contractual propio y no se debe inventar una aprobación de inversión por correspondencia numérica.

## 6. Atomicidad y compatibilidad

La implementación debe:

- usar la misma base file-backed de SCC y la misma configuración SQLite de integridad/locking;
- abrir una transacción de escritura `BEGIN IMMEDIATE` para verificar predecesoras y persistir evento;
- verificar dentro de la transacción la decisión SCC exacta, su digest y el scope;
- evitar una transacción falsa entre bases de datos separadas;
- mantener los contratos y registros históricos intactos;
- definir migración versionada, idempotente y no destructiva;
- no autocompletar fases históricas a partir de números de contratos;
- producir un informe de compatibilidad de expedientes históricos con evidencia explícita, sin inferencias de aceptación.

La emisión de autorización en el servicio de execution governance puede tener una frontera transaccional distinta. La fase de autorización solo debe cerrarse tras recuperar y verificar los registros persistidos de autorización e intent, no por una intención en memoria.

## 7. Pruebas obligatorias antes de habilitar

- Catálogo: IDs desconocidos, ruta incorrecta, versión desconocida.
- Orden: salto, duplicado, retroceso, cierre sin predecesoras.
- Autoridad: decisión ausente, rechazada, scope incorrecto, actor no humano, digest incorrecto.
- Separación: A5 no habilita A11; C6 no habilita C11; intake no es aceptación.
- Snapshot: ID/digest distintos, autorización revocada/caducada, scope de workstreams diferente.
- Receipts: receipt huérfano, identidad ejecutora incorrecta, digest/authorization mismatch.
- Replay: mismo payload idempotente y payload conflictivo.
- Concurrencia: dos aceptaciones incompatibles de la misma fase; exactamente una puede persistir.
- Recuperación: cierre/reapertura SQLite y reanudación de la secuencia.
- Replanificación: ruta diferente bloqueada sin evento formal y aprobaciones exactas.
- Histórico: expedientes con huecos, duplicados o contratos A1–A10 que no prueban RoutePhaseId.

## 8. Criterio de salida

La especificación no se considera implementada hasta que existan migración y código, pruebas unitarias y de integración ejecutadas, CI verde sobre el commit exacto y documentación de compatibilidad histórica. La aprobación de CI de otros cambios no acredita este diseño como enforcement.

**Estado actual:** diseño documentado; no existe todavía tabla `route_phase_events`, servicio runtime ni enforcement de RoutePhaseId.
