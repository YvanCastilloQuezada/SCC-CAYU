# Route A: correspondencia entre fases de producto y contratos de transición

**Estado:** decisión arquitectónica de separación de conceptos; no es una declaración de equivalencia ni de cierre de implementación.  
**Fecha:** 2026-12-26  
**Rama:** `docs/intake-evaluation-sequence-20261226`

## Decisión

Ruta A tiene doce fases y `LifecycleGovernanceService` debe exponer doce slots contractuales A1–A12. Se corrige el runtime para que la cardinalidad contractual coincida con la ruta canónica. Los slots A1–A10 conservan sus verificadores dossier/review existentes; A11 y A12 son contratos de tipo especializado que remiten a las puertas SCC de autorización Snapshot y verificación/aceptación independiente.

La diferencia de tipo no justifica mantener un catálogo de solo diez fases. La relación entre fase, evidencia y puerta de gobierno sigue siendo explícita; no se permite que A11/A12 pasen por el validador genérico de entregables.

## Inventario de las doce fases canónicas

| Fase | Nombre canónico | Propósito de control |
|---|---|---|
| A1 | RECEPCION_NECESIDAD | Registrar necesidad y contexto; no aprobar inversión ni ejecución. |
| A2 | DISCOVERY_PRODUCTO | Investigar problema, usuarios, evidencia, alternativas y límites. |
| A3 | PREFACTIBILIDAD | Comparar opciones y descartar inviabilidad temprana. |
| A4 | PREFACTIBILIDAD | Evaluar alternativas y descartar inviabilidad temprana. |
| A5 | FACTIBILIDAD | Validar factibilidad técnica, económica, operativa, legal y de entrega. |
| A6 | DECISION_SCC | Decisión SCC explícita: GO, CONDITIONAL_GO o NO_GO. |
| A7 | DEFINICION_Y_PLANIFICACION | Elaborar la especificación de requisitos, alcance, métricas, criterios de aceptación, plan y paquete de diseño. |
| A8 | SEGURIDAD_INTEGRACION_PRUEBAS | Cerrar amenazas, contratos, integración y estrategia de pruebas. |
| A9 | REVISION_FORMAL_DISENO | Revisión independiente del paquete de diseño. |
| A10 | ESPECIFICACION_LINEA_BASE | Congelar especificación y baseline verificable. |
| A11 | AUTORIZACION_SCC_EJECUCION_CAYU | Autorizar el Snapshot/digest exacto para despacho gobernado. |
| A12 | VERIFICACION_ACEPTACION_OPERACION | Verificar resultado, aceptar, operar o devolver a corrección. |

## Catálogo contractual Route A A1–A12 en runtime

| Contrato de transición | Implementación | Alcance que se observa en el código |
|---|---|---|
| A1 | `preliminary_study.py` | Estudio preliminar y evidencia de descubrimiento temprano. |
| A2 | `preinvestment.py` | Evaluación de preinversión y recomendación de comité. |
| A3 | `product_blueprint.py` | Blueprint de producto, usuarios, requisitos y arquitectura conceptual. |
| A4 | `preinvestment.py` / prefactibilidad | Evaluación de alternativas y recomendación de preinversión. |
| A5 | `feasibility.py` | Dossier/revisión de factibilidad. |
| A6 | SCC governance gate | Decisión explícita de inversión GO/CONDITIONAL_GO/NO_GO; no es un contrato histórico de entrega. |
| A7 | Specification Engineering | Elaborar y publicar como DRAFT la especificación de requisitos y planificación, más UX/UI, arquitectura y ADR; no implica aceptación. |
| A7 | `delivery_lifecycle.py` / `implementation` | Ejecución e implementación/despliegue. |
| A8 | `delivery_lifecycle.py` / `launch` | Lanzamiento y comercialización. |
| A9 | `delivery_lifecycle.py` / `operations` | Operación y mantenimiento. |
| A10 | `delivery_lifecycle.py` / `evolution` | Optimización y evolución. |
| A11 | `route_a_a11.py` / autorización Snapshot SCC | Autoriza el Snapshot y digest exactos; no es un dossier de entrega genérico. |
| A12 | `route_a_a12.py` / verificación y aceptación | Verifica ejecución, evidencia QCID independiente y aceptación humana separada. |

## Hallazgos de correspondencia

1. A1–A4 históricos no siguen el orden de las fases de producto: el contrato histórico A3 (blueprint) precede al contrato A4 (factibilidad), mientras que la secuencia canónica exige factibilidad A4 antes de decisión A5 y definición A6.
2. La fase canónica A6 es una decisión de inversión SCC; A5 exige factibilidad completa y no puede aceptarse por la sola existencia de un plan de negocio.
3. Las fases canónicas A7–A10 describen definición y planificación, preparación del Snapshot/autorización, ejecución/entrega de resultados y evidencia; la aceptación QCID permanece en A11. Parte de esa evidencia está distribuida entre los contratos A3, A6 y los servicios de Design Standard, no en cinco contratos equivalentes.
4. Las fases canónicas A11–A12 abarcan autorización de ejecución y aceptación/operación. No deben inferirse como cubiertas solo porque el lifecycle histórico tenga contratos A7–A10 de implementación, lanzamiento, operación y evolución.
5. Por tanto, el catálogo contractual y el ledger canónico deben cubrir A1–A12. La existencia de doce slots no demuestra por sí sola que las doce evidencias hayan sido verificadas y aceptadas en orden; cada gate conserva su propia autoridad y prueba.

## Arquitectura objetivo

Mantener dos identidades explícitas:

- `RoutePhaseId`: A1–A12, identidad estable de la fase canónica de producto.
- `LifecycleContractId`: slots contractuales A1–A12; A1–A10 son dossier/review y A11/A12 son gates SCC especializados.

Una fase canónica puede requerir varios contratos, servicios y evidencias. Un contrato puede contribuir evidencia a más de una fase. La relación debe expresarse en una matriz versionada de dependencias/evidencias, nunca por igualdad numérica.

Antes de añadir un nuevo ledger o migración:
1. Inventariar los expedientes históricos y sus artefactos por `project_id`, `request_id`, route, stage y digest.
2. Definir qué evidencia satisface cada RoutePhaseId y qué autoridad aprueba su cierre.
3. Identificar fases sin enforcement persistente (en particular recepción, decisión de inversión, revisión formal, baseline, autorización y aceptación).
4. Implementar el registro de fases canónicas sobre el almacén SCC existente, sin duplicar el ledger de decisiones ni cambiar el significado de los contratos históricos.
5. Probar salto, rechazo, replay, cambio de ruta por replanificación, concurrencia y recuperación tras reabrir SQLite.

## Estado de verificación

- CI de PR #56 en HEAD `f0c3e28f5c0f80230290ef06891ed3762fbb23b7`: workflow completo en `success`; los cuatro jobs (opc_agents, cayu-app, scc_governance y scc-container) terminaron en `success`.
- El CI valida los contratos existentes y la nueva secuencialidad del ledger histórico; no demuestra que las doce RoutePhaseId estén persistidas individualmente.
- No se declara E2E integral, ejecución productiva ni cierre de la brecha de identidad criptográfica del worker.

## Extensión de correspondencia: rutas B y C

La inspección de `project_intake.py`, `route_b.py` y `route_c.py` confirma que las rutas no tienen la misma cardinalidad:

- Route A: 12 fases canónicas de producto frente a 10 contratos históricos de lifecycle.
- Route B: 7 fases canónicas frente a 7 contratos de intervención.
- Route C: 12 fases canónicas integradas frente a 12 contratos integrados.

La igualdad numérica de B y C no elimina la distinción semántica entre fase, contrato y decisión SCC.

### Route B

| Fase canónica | Contrato histórico | Cobertura principal |
|---|---|---|
| B1 DIAGNOSTICO_DESCUBRIMIENTO | B1 `diagnosis` | Inventario del producto, repositorio, arquitectura, datos, usuarios, infraestructura y evidencia. |
| B2 EVALUACION_ESTADO_FACTIBILIDAD | B2 `assessment` | Salud técnica, deuda, seguridad, datos, pruebas, operación, coste y viabilidad. |
| B3 ESTRATEGIA_INTERVENCION | B3 `intervention_strategy` | Alternativas, estrategia, alcance, reversibilidad, coste-beneficio y decisiones humanas. |
| B4 ARQUITECTURA_PLAN_OBJETIVO | B4 `target_architecture_plan` | Arquitectura objetivo, brechas, requisitos, migración, interfaces, plan y aceptación. |
| B5 EJECUCION_CONTROLADA | B5 `controlled_execution` | Cambios, migraciones, integración, pruebas, seguridad, rollback y trazabilidad. |
| B6 VALIDACION_ACEPTACION | B6 `validation_acceptance` | Pruebas, reconciliación, rendimiento, recuperación, UAT y recomendación de aceptación. |
| B7 OPERACION_EVOLUCION | B7 `operations_evolution` | Baseline aceptada, runbooks, SLO/SLA, soporte, continuidad y evolución. |

### Route C

| Fase canónica | Contrato integrado | Cobertura principal |
|---|---|---|
| C1 RECEPCION_ENCARGO_HIBRIDO | C1 `hybrid_intake` | Mandato, sponsor, resultado, activos existentes y capacidad nueva. |
| C2 CLASIFICACION_PARTICION_WORKSTREAMS | C2 `workstream_partition` | Partición NEW/EXISTING/SHARED, responsables y dependencias. |
| C3 DISCOVERY_CAPACIDAD_NUEVA | C3 `new_capacity_discovery` | Problema, usuarios, alternativas, hipótesis y evidencia. |
| C4 DIAGNOSTICO_ACTIVOS_EXISTENTES | C4 `existing_asset_diagnosis` | Baseline AS-IS, componentes, datos, interfaces, pruebas y operación. |
| C5 FACTIBILIDAD_INTEGRADA | C5 `integrated_feasibility` | Escenarios, TCO, recursos, calendario, riesgos e integración. |
| C6 DECISION_SCC_POR_WORKSTREAM | C6 `scc_workstream_decisions` | Decisiones SCC por workstream, integración, presupuesto y límites. |
| C7 REQUISITOS_ARQUITECTURA_INTEGRADA | C7 `integrated_requirements_architecture` | Trazabilidad, arquitectura AS-IS/TO-BE, límites de confianza y propiedad de datos. |
| C8 SEGURIDAD_MIGRACION_INTEGRACION_PRUEBAS | C8 `security_migration_integration_tests` | Threat model, contratos, compatibilidad, migración, rollback y pruebas. |
| C9 REVISION_FORMAL_MULTIDISCIPLINARIA | C9 `multidisciplinary_review` | Revisión, hallazgos, excepciones, revisores y conflictos. |
| C10 DESIGN_PACKAGE_BASELINE_INTEGRADA | C10 `integrated_design_baseline` | Design Package, interfaces, baselines, orden de ejecución y Snapshot/digest. |
| C11 AUTORIZACION_EJECUCION_GOBERNADA | C11 `governed_execution_authorization` | Referencias de autorización e intención de despacho, workstreams y plan de receipts. |
| C12 VERIFICACION_ACEPTACION_OPERACION | C12 `integrated_verification_acceptance` | Verificación integrada, reconciliación, QCID, aceptación SCC y traspaso operativo. |

### Endurecimiento de alcance A11/A12 — 2026-12-27

`DesignStandardStore.record_phase()` ahora comprueba que el Snapshot de A11 pertenece al mismo `project_id` y `route` de la fase antes de consumir la autorización SCC existente. A12 verifica la aceptación mediante join con `design_snapshots`, exigiendo identidad de proyecto, ruta, digest y estado terminal `ACCEPTED`; una aceptación válida de otro proyecto ya no puede cerrar la fase. Se añadieron pruebas de regresión para ambos cruces de identidad. Esto endurece las puertas SQLite existentes; no crea un segundo contrato, ledger ni autorización. La integración A11/A12 continúa residiendo en `DesignStandardStore` y en sus servicios de ejecución/QCID, no en `LifecycleGovernanceService.advance()`. La validación de estos cambios depende del CI del HEAD actual.

### Regla de transición para aceptación condicional — 2026-12-27

Route C distingue `ACCEPTED_WITH_CONDITIONS` de `ACCEPTED`, igual que Route B. Una revisión condicional debe registrar al menos una condición explícita y queda vinculada al digest exacto del dossier; **no desbloquea la fase siguiente ni una autorización de ejecución**. Para avanzar, el responsable debe resolver las condiciones, producir/revisar el expediente corregido y obtener una nueva decisión SCC `ACCEPTED` sobre el digest exacto. Las decisiones `CONDITIONAL` por workstream en C6 siguen siendo distintas: solo los workstreams `APPROVED` pueden entrar al scope autorizado de C11.

### Consecuencias para el modelo persistente

1. La clave de fase debe incluir al menos `project_id`, `request_id`, `route` y `phase_id`; no se debe identificar una fase únicamente con un entero.
2. Las fases B y C tienen contratos homónimos por ordinal, pero su aprobación debe seguir vinculada al digest exacto del dossier/review y a la decisión SCC correspondiente.
3. Route C ya cuenta con un registro durable de dossiers, reviews y bindings de decisión en `SQLiteRouteCStore`, dentro del archivo SQLite canónico. La futura persistencia de fase debe referenciar esos registros; no duplicar su contenido.
4. Route A necesita especial cuidado: sus contratos históricos no cubren de manera individual las doce fases canónicas. La cobertura deberá aceptar referencias múltiples y explícitas, sin fabricar equivalencias.
5. C6 (decisiones de workstream) no equivale a C11 (autorización de ejecución). C10 congela el Snapshot; C11 autoriza su scope exacto. C12 exige verificación, receipts y aceptación.
6. En Route A, la decisión de inversión A5 no equivale a la autorización de ejecución A11. Ninguna transición de fase debe inferir una de la otra.
7. El orden secuencial del ledger histórico no sustituye el control de fases canónicas. Los dos registros deben compartir autoridad, digest y transacción cuando una operación deba actualizar ambos.

## Registro consolidado de contratos A/B/C — 2026-12-27

Este registro consolida la localización y alcance de los contratos existentes. No crea un segundo motor ni renumera fases.

| Ruta | Contrato de dominio | Secuencia | Verificación | Persistencia y gobierno |
|---|---|---:|---|---|
| A — producto nuevo | `DesignStandardStore` y contratos históricos de producto/entrega | A1–A12 | A1–A4: `preliminary_study.py`, `preinvestment.py`, `product_blueprint.py`, `feasibility.py`. A5–A10: `delivery_lifecycle.py`. A11–A12: operaciones Snapshot/autorización/verificación/aceptación de `DesignStandardStore`; no contratos históricos A11/A12. | SQLite SCC; `LifecycleGovernanceService` enlaza A1–A10. A11–A12 se gobiernan por `DesignStandardStore` y servicios de ejecución; `advance()` no las cubre aún. |
| B — intervención existente | `scc.route_b.stage.v1` y `scc.route_b.review.v1` | B1–B7 | `build_route_b_dossier`, `verify_route_b_dossier`, `record_route_b_review`, `verify_route_b_review`. | `LifecycleGovernanceService` instala siete contratos y `SQLiteGovernanceStore` persiste decisiones/transiciones. B1 es read-only; B5 concentra cambios; efectos externos requieren autorización SCC. |
| C — incorporación híbrida | `scc.route_c.stage.v1` y `scc.route_c.review.v1` | C1–C12 | `build_route_c_dossier`, `verify_route_c_dossier`, `record_route_c_review`, `verify_route_c_review`. | `LifecycleGovernanceService` instala doce contratos; `SQLiteRouteCStore` conserva dossiers/reviews/bindings. C6 decide por workstream; C10 fija Snapshot; C11 limita autorización a workstreams aprobados; C12 verifica y acepta. |

### Invariantes comunes obligatorios

1. `project_route_id` solo admite A/B/C y no se reutiliza como `capability_route_id` del runtime.
2. La selección de ruta por intake no aprueba fases ni crea autorización de ejecución.
3. Cada revisión verifica el digest del dossier exacto y su identidad de proyecto/solicitud.
4. Las decisiones SCC se persisten en el ledger común. Los dossiers específicos pueden mantener su registro durable existente, pero no crean un ledger de decisiones paralelo.
5. Las rutas A/B/C convergen en el mismo contrato de Snapshot, autorización original, dispatch, recibo CAYU, readback, reconciliación, QCID y aceptación independiente.
6. El éxito de ejecución no equivale a aceptación. QCID, verificador de ejecución y aceptante SCC deben respetar separación de identidad.
7. Los contratos de ruta no autorizan por sí mismos efectos externos, despliegues ni ejecución productiva.

### Cobertura demostrada y brechas que permanecen

- B: pruebas de siete fases secuenciales, digest-bound, predecesor aceptado, evidencia obligatoria, estrategia de intervención, cambios B5 y restricciones de efectos externos.
- C: pruebas de doce fases secuenciales, partición NEW/EXISTING/SHARED, dependencias, decisiones C6 por workstream, Snapshot C10, autorización C11 y binding de revisión.
- A: `LifecycleGovernanceService` expone doce slots A1–A12. A1–A10 conservan los verificadores dossier/review existentes; A11 y A12 están representados por slots especializados y bloqueados frente a `advance()` genérico, porque sus puertas reales son la autorización Snapshot de SCC y la verificación/aceptación independiente.
- La cobertura contractual de rutas no demuestra por sí sola la ejecución E2E SCC → CAYU → SCC. C15 permanece abierto hasta la prueba cross-process durable.

## Corrección de cardinalidad del ledger SCC — 2026-12-26

La inspección del código detectó una inconsistencia adicional: las tablas SQLite `governance_decisions` y `lifecycle_transitions` ya admitían stages 1–12 para A/B/C, pero `record_decision()` y `authorize_transition()` limitaban Route A a 10. Esto impedía registrar las decisiones/transition IDs A11 y A12 de la ruta canónica, aun cuando el esquema ya admitía esos valores.

Se corrigió el límite de Route A a 12 en ambos puntos de validación del Governance Gate. Se añadieron pruebas que recorren y persisten en orden los doce stages A1–A12, verifican la lectura posterior del ledger y rechazan A13.

**Límite de esta corrección:** amplía la cardinalidad del ledger de decisiones/transiciones; no crea por sí sola los dossier/review verifiers específicos de las fases canónicas A11/A12. El método `LifecycleGovernanceService.advance()` sigue exigiendo contratos A1–A10. Para A11/A12 se necesita completar el contrato de fase y su evidencia Snapshot/autorización/receipt antes de exponer una operación de transición de aplicación. No se debe invocar directamente `commit_transition()` como sustituto de esa validación de dominio.

Los nuevos tests requieren CI del HEAD actualizado; no se declaran aprobados hasta observar esos jobs.


## Endurecimiento canónico A1–A7 — 2026-12-27

Se incorpora `SQLiteRouteALedger.accept_design_phase()` como puerta de aceptación para las siete primeras fases canónicas. La operación exige una fila persistida en `design_phase_evidence` para el mismo `project_id`, ruta A y ordinal cero-based (A1→0 … A7→6); el estado debe ser `READY`, el digest SHA-256 debe coincidir exactamente y el decisor debe coincidir con `recorded_by`. Solo después se registra la decisión inmutable A1–A7 en el ledger canónico. La API queda expuesta por `RouteAGovernanceService.accept_design_phase()`.

La operación falla cerrada ante evidencia ausente, fase BLOCKED, digest distinto o actor distinto. No sustituye la revisión de dominio de cada fase: consume la evidencia ya validada por `DesignStandardStore.record_phase()`. Los contratos históricos A1–A10 mantienen identidad separada. Se añadieron pruebas para A1–A7, evidencia huérfana, digest/actor discordantes y fase bloqueada. La validación queda pendiente del CI del HEAD que contiene estos cambios.


### Cierre del bypass directo A1–A7

La API pública `SQLiteRouteALedger.accept()` ahora rechaza A1–A7. La única entrada de aceptación para esas fases es `accept_design_phase()`, que primero verifica evidencia persistida; el método interno de inserción no se expone como API de servicio. Se conserva la independencia entre quien registra la evidencia de diseño y quien toma la decisión SCC. Las pruebas cubren el intento de bypass directo. Los jobs disparados por los commits de esta serie aún deben terminar en el HEAD final antes de declarar CI verde.


## Endurecimiento A8–A11 — 2026-12-27

- **A8:** la aceptación canónica requiere evidencia READY persistida de la fase 7 de DesignStandard, digest idéntico y presencia de threat model, contratos de integración, estrategia de pruebas, clasificación de datos, controles de seguridad, privacidad, modos de fallo, observabilidad y referencias de evidencia. Se rechazan campos de control vacíos.
- **A9:** la aceptación exige que `review_id` resuelva a una revisión formal persistida, `APPROVED`, del mismo proyecto y ruta A. La fase 8 READY aislada no basta.
- **A10:** la aceptación exige un Snapshot técnico persistido para el mismo proyecto/ruta A, en estado congelado o posterior permitido, y recalcula SHA-256 del manifiesto para comprobar su integridad.
- **A11:** el gate de autorización ahora requiere A1–A10, no A1–A11. Tras emitir la autorización SCC, el flujo persiste evidencia A11 canónica ligada a `snapshot_id`, digest exacto, `authorization_id` y `request_id`; comprueba decisión ALLOW, revocación, expiración y scope de Snapshot antes de aceptar A11. La API pública del ledger no puede insertar A8–A11 directamente.

La autorización no se considera A11 aceptada antes de existir. El control de fase A11 se registra después de la autorización real. Las pruebas de estos cambios requieren cierre del CI en el HEAD final.


## Corrección de implementación A1–A12 — verificación directa de código (2026-12-28)

La inspección de `route_a_ledger.py`, `route_a_governance.py` y `design_standard.py` precisa el alcance de las notas anteriores:

- `ROUTE_A_PHASE_IDS` contiene A1–A12 y `SQLiteRouteALedger` es el ledger canónico durable.
- `accept_design_phase()` admite A1–A10, no solamente A1–A7. Comprueba evidencia `READY` de `design_phase_evidence` en el mismo proyecto y ruta A, digest exacto y coincidencia entre `recorded_by` y `decided_by`; además aplica validaciones específicas a A8, A9 y A10.
- La correspondencia de evidencia para A6 es el índice cero-based 5 (`PRODUCT_DEFINITION`, requisitos/alcance/métricas/aceptación); para A7 es índice 6 (`UX_UI_ARCHITECTURE`, UX/UI/arquitectura/ADR/accesibilidad/validación). Ambos usan la misma puerta existente, sin contratos nuevos.
- A11 se acepta mediante `accept_authorization_phase()`, que valida autorización SCC activa y el Snapshot exacto. A12 dispone de aceptación separada y debe mantenerse vinculada a verificación/aceptación.
- `RouteAGovernanceService` es un wrapper de estas operaciones. La inspección de `api.py` no encontró una ruta HTTP para invocarlo; la puerta está disponible a nivel de servicio/ledger, no se ha demostrado como endpoint de aplicación.
- `DesignStandardStore.record_phase()` exige evidencia estructurada, pero no genera esa evidencia ni invoca Agent Director/CAYU. Es un registro/verificador de evidencia, no el caller de Specification Engineering.

La nota anterior «Endurecimiento canónico A1–A7» es histórica y su alcance quedó ampliado por la implementación A1–A10. No debe leerse como límite actual de `accept_design_phase()`.

**Conclusión de integración:** A6/A7 ya tienen persistencia, contrato de evidencia y gate SCC. Falta el productor/caller de aplicación que obtenga contexto autoritativo del proyecto, compile la especificación con Agent Director, ejecute la contribución nativa existente, publique el artefacto DRAFT y convierta su evidencia validada en `design_phase_evidence` para aceptación independiente. No se conectará una invocación automática hasta encontrar el owner que posee ese contexto y request lifecycle. La API tampoco expondrá aprobación automática ni se añadirá un endpoint duplicado.

 
## Rectificación de separación de funciones — 2026-12-28

La afirmación anterior de que el decisor debía coincidir con `recorded_by` era incorrecta. El principio documentado de independencia entre productor de evidencia y decisor SCC prevalece. El gate A1–A10 ahora exige `recorded_by != decided_by` y rechaza la misma identidad para ambos roles. El digest, proyecto, ruta, fase y estado READY siguen verificándose exactamente.

Esta comparación no autentica al decisor: la API/host debe obtener `decided_by` exclusivamente de un `AuthenticatedPrincipal` resuelto por un proveedor confiable, nunca del body. La fachada `RouteAGovernanceService` todavía no está compuesta en `create_app()`; por tanto, el gate permanece interno y no es una aprobación HTTP habilitada.


## Endurecimiento del cierre A12 contra aceptación genérica — 2026-12-28

La revisión del coordinador `route_a_a12.py` y del ledger encontró que la API pública `SQLiteRouteALedger.accept()` rechazaba A1–A11, pero permitía A12 mediante un digest suministrado por el caller. Esto abría un camino alternativo que no exigía ejecutar `accept_route_a_execution()` ni completar sus verificaciones de ejecución, reconciliación, QCID y aceptación SCC.

Corrección incorporada:
- `SQLiteRouteALedger.accept()` rechaza ahora A1–A12 y exige la puerta especializada correspondiente.
- `accept_route_a_execution()` conserva la secuencia válida: `verify_execution()`, aceptación exacta en `DesignStandardStore`, persistencia de evidencia A12 READY y, finalmente, inserción del registro A12 mediante el método interno del ledger.
- Se añadió una prueba negativa que intenta aceptar A12 directamente con un digest arbitrario y verifica que no se crea registro terminal.
- Se mantiene el mismo SQLite canónico, ledger, store QCID y coordinador. No se añade endpoint, store, worker ni autoridad.

**Límite:** el método interno `_accept_verified()` sigue siendo una primitiva de persistencia para los gates especializados; no es una API de aplicación. La protección debe mantenerse en los callers y en la futura composición autenticada. La comparación de identificadores no sustituye autenticación del principal SCC.

Commits de código y prueba: `a991ed519538154db340cee0502ee72baf71a72a`, `fa80b746747effc061ca9e6c292190b5514a6904`, `0710eb4468bb3ffc90a333a4bf04149ea4a53c00` y precisión de la aserción `29541b53637efd2d8643dc9047c5a8330d7be23f`. CI del HEAD final todavía no observado; no declarar la prueba ni el pipeline aprobados.


## A12: identidad confiable en la API existente — 2026-12-28

La revisión adicional precisó un límite importante. El coordinador Python `accept_route_a_execution()` recibe `verified_by` y `accepted_by` como cadenas y, por sí solo, no autentica esos valores. Sin embargo, la API Design Standard existente sí tiene una frontera autenticada para sus operaciones constituyentes: `POST /v1/design/verifications` deriva `verified_by` de `principal_resolver` y exige `design:verify`; `POST /v1/design/acceptance` deriva `accepted_by` del principal resuelto y exige `design:accept`. El body no admite campos de identidad. `DesignStandardStore.accept()` verifica además que el aceptante sea distinto del verificador persistido.

Se añadieron pruebas HTTP que comprueban ambos bindings de identidad, rechazan identidad añadida al body, rechazan falta de principal y rechazan permisos insuficientes. Esto demuestra el control de identidad de las operaciones API individuales bajo un resolver confiable; no demuestra que el coordinador A12 esté compuesto como endpoint ni que la secuencia completa se ejecute automáticamente desde la transición Route A. No se debe invocar el coordinador con strings proporcionados por un caller no confiable.

**Estado:** prueba añadida en `packages/scc_governance/tests/test_scc_api.py`; ejecución CI del HEAD que contiene la prueba pendiente. No se añade endpoint ni se habilita aprobación productiva.


### A12 exige principales autenticados — 2026-12-28

Se endureció `accept_route_a_execution()`: dejó de aceptar `verified_by` y `accepted_by` como cadenas arbitrarias. Ahora requiere dos `AuthenticatedPrincipal` distintos, uno con `design:verify` y otro con `design:accept`; los IDs persistidos se derivan de `principal_id`. Se añadieron pruebas para rechazar strings, permisos ausentes y colapso de roles. El docstring aclara que esos DTO deben provenir del `principal_resolver` confiable del host; construirlos desde datos del request no autentica al actor.

Esta mejora cierra la aceptación de strings directos en el contrato Python, pero **no completa el wiring de aplicación**: no se ha localizado un caller de producción que recupere dos identidades autenticadas y componga el coordinador. Tampoco convierte `AuthenticatedPrincipal` en un mecanismo de autenticación por sí mismo. No se añadió endpoint, proveedor de identidad ni permiso nuevo. CI queda pendiente para el HEAD resultante.

Commits de código y pruebas: `2e344af1bcbc8152991ed51d3ed306a444772fd9`, `6dc757a4fc20522c7bc2244df5801817add23c88`, `868f8c4480d15751f0358f088c312762e276f342`, `febe75665a3efbe9a14b8ee679b63adc7a5cd659`.


### Corrección de parametrización de pruebas Route A — 2026-12-28

CI del commit `63f65fa7da542a76e8107061b03e7e3b49fd85ad` encontró un error de colección preexistente en `test_route_a_ledger.py`: `@pytest.mark.parametrize("bad_digest", ...)` estaba asociado a la prueba de separación de actores, que no recibe ese argumento, en lugar de la prueba de digest canónico. Se movió el decorador a `test_route_a_rejects_noncanonical_phase_digest`; no se alteró lógica de producción ni el criterio de independencia. Corrección: `fc5f1e7b467160b5e48ebe11bf8d89453b48c9e7`. CI para este HEAD quedó encolado (run 3693) al verificarlo; resultado pendiente.


### Correcciones CI: retorno de rutas Design y validación del ledger — 2026-12-28

La ejecución #3697 pasó la colección y reportó 5 fallos (801 tests aprobados, 48 subtests): tres pruebas de validación de identidad invocaban `accept()` genérico con A12, pero ese entrypoint ahora bloquea correctamente A1–A12 antes de validar campos; las pruebas se ajustaron para probar validación de campos en `_accept_verified()`, la primitiva interna usada por gates especializados. Los otros dos fallos mostraron que las rutas `/v1/design/*` y QCID procesaban la operación pero luego caían en el router genérico y terminaban como 404. Se añadió retorno WSGI inmediato tras completar esas rutas, preservando autenticación, permisos y validaciones. Commits de código: `4a8bc59d15cd2cfbd949c9d78f0d1276fa133470` (retorno API) y `9899cee25799c5bb6220acf16fb9aed4c3229614` (prueba de validación). No se relajó el bloqueo A1–A12 ni la separación de actores. CI del HEAD posterior pendiente.


## A12 durable decision readback — 2026-12-28

A12 now performs an explicit readback of both immutable governance decisions from the canonical SCC SQLite database before writing phase-11 evidence to the Route A ledger. `DesignStandardStore.get_execution_verification()` and `get_acceptance()` return the persisted scope, digest, evidence and actor. `accept_route_a_execution()` compares those values against the exact Snapshot, authorization, dispatch intent, QCID evidence, verifier principal and independent acceptor principal supplied to the coordinator. A missing or mismatched persisted record fails closed; the generic ledger entrypoint remains unable to accept A12.

This closes the read-after-write integrity gap in the coordinator. It does not yet establish an application-level caller that composes two separately authenticated HTTP decisions into A12, nor a live cross-process restart test against the production deployment. Existing restart tests use a controlled store double to simulate a crash after durable writes; they are not a production E2E claim. Production remains disabled.


## A12 finalization from independent authenticated decisions — 2026-12-28

Added `finalize_route_a_execution()` as the closeout path after the existing authenticated `POST /v1/design/verifications` and `POST /v1/design/acceptance` operations. It consumes the immutable verification and acceptance IDs, reads both records from the canonical DesignStandard SQLite store, derives the verifier identity only from the persisted verification, and requires the current trusted `design:accept` principal to match the persisted acceptance actor. It validates the exact project/request/Snapshot/authorization/intent scope, the accepted decision, independent actors and QCID lineage, then writes A12 phase evidence and the existing Route A ledger record. It does not create a new endpoint, identity provider, store, queue, authorization, Snapshot or dispatch.

Tests cover successful finalization from independently persisted decision records and rejection when the authenticated finalizer differs from the persisted acceptor. This is a service-level composition contract; a production application caller and cross-process HTTP E2E remain to be demonstrated. The existing all-green CI run #3716 validates the preceding HEAD `8380083`; the new commits require their own CI run.


### A12: vinculación canónica del proyecto y dispatch — 2026-12-28

El finalizador ahora lee el Snapshot por `snapshot_id + project_id`, comprueba Route A y digest, y recupera autorización e intent desde `ExecutionGovernanceStore`. Valida que ambos registros pertenezcan al proyecto, al Snapshot y al digest exactos, y que el intent consuma la autorización indicada. Código: `f8b44c5a1194a6d2ec5ea80f3c1c77b852eaeee4`; pruebas adaptadas: `c230fbabef5b225e3e270adfaed1f9938b450129`.

Pendiente: verificar con evidencia A10/A11 que el `request_id` de la finalización sea propietario del Snapshot/ejecución. Hasta entonces, el vínculo proyecto-Snapshot-dispatch está reforzado, pero el scope proyecto-solicitud no está cerrado. No habilitar caller HTTP ni declarar A12 terminado.


### A12: vínculo de solicitud validado mediante A10/A11 — 2026-12-28

El finalizador requiere ahora A10 y A11 aceptadas en el ledger Route A bajo el mismo `project_id + request_id`. Reconstruye el digest canónico A11 y exige que coincida con el registro persistido para el Snapshot y la autorización exactos. A10 también debe existir y estar aceptada bajo esa solicitud; su gate de aceptación comprueba la evidencia contra el Snapshot congelado.

Código: `77a77d3be0dc54a0d2f221cd12e778972f729022`. Pruebas: `f5117f0d0e1e05e82e85e50f63303154fe697746`, `a97e86ea1409ce057c844e836df0c5f582cc6780`. Sigue pendiente el caller autenticado de aplicación y el E2E HTTP multiproceso.


### A12: caller HTTP autenticado conectado — 2026-12-28

El endpoint existente `POST /v1/design/acceptance` ahora llama al finalizador Route A después de persistir una aceptación `ACCEPTED`, usando el mismo principal autenticado resuelto por el host. `finalize_route_a_acceptance()` obtiene `project_id + request_id` desde la única evidencia A11 persistida que coincide con Snapshot, digest y autorización; recupera intent y verification desde la aceptación durable. Después vuelve a validar A10/A11 y toda la cadena de evidencia antes de registrar A12. No se añade endpoint, identidad ni autoridad. El hook solo aplica a Route A y al SQLite canónico file-backed.

Commits: `6feb57596da58023b59f17c7cd814cc3c2f254c9`, `9d07fcebabd444da23e7e950750f38b4e76d3463`, `2a351b3bf845488403d68494d7723e989f5e8dcf`, `ba117893f514e2ed139d8d5ddddc19f073228039`.

Pendiente: prueba integrada HTTP con SQLite real, reintento tras fallo entre aceptación y A12, y E2E multiproceso. No declarar cierre productivo hasta que CI del nuevo HEAD y esas pruebas pasen.


### Vinculación request-scoped de evidencia Route A — 2026-12-28

Toda evidencia Route A registrada mediante DesignStandard debe incluir request_id en su payload canónico. El ledger Route A compara ese valor con el request_id de la fase y recalcula SHA-256 sobre el JSON recuperado antes de aceptar A1-A10. A12 conserva también el request_id en su evidencia de aceptación; A11 ya lo persistía.

Esto protege la frontera entre la evidencia DesignStandard, indexada por proyecto/ruta/fase, y el ledger canónico, indexado por proyecto/solicitud/fase. El control no añade una tabla ni permite varias evidencias simultáneas para la misma clave de proyecto/ruta/fase.

Las filas históricas sin request_id no se completan por inferencia ni se aceptan retroactivamente. Permanecen sin verificación hasta que exista una reconstrucción válida y gobernada. El control de scope y digest no cierra la brecha de recuperación de expedientes completos A5-A10 ni demuestra por sí solo el resolvedor global A/B/C.

### Reconciliación operativa A5 → A6 → A7 y activación de Specification Engineering — 2026-12-28

La numeración de los contratos históricos A1–A10 **no es** una clave válida para activar las fases canónicas A1–A12. En particular:
- El slot histórico A5 verifica el contrato de entrega `business_plan`; no constituye la decisión canónica A5.
- La decisión canónica A6 es una decisión SCC explícita y queda vinculada a la evidencia persistida de Design Standard mediante `SQLiteRouteALedger.accept_design_phase(..., phase_id="A6")`, que verifica `decision_ref` contra `governance_decisions` y `lifecycle_transitions` de SCC.
- El contrato histórico A3 (`product_blueprint`) aporta insumos a la definición y planificación canónica A7; no significa que A3 histórico sea A3 canónico ni que una aceptación histórica por ordinal autorice A6/A7.
- `LifecycleGovernanceService.advance()` valida contratos históricos y decisiones asociadas a sus slots. No es un disparador correcto de Specification Engineering A6/A7 por simple comparación de `stage`.

#### Reglas de elegibilidad de activación

1. **A7**: solo puede prepararse después de que la fase canónica A6 (decisión SCC) conste como `ACCEPTED` en `SQLiteRouteALedger`, con `project_id`, `request_id`, digest y decisión exactos. La salida de Specification Engineering incluye `REQUIREMENTS_SPECIFICATION` y, cuando existan propuestas verificadas, `UX_UI_DESIGN`, `ARCHITECTURE_DESIGN` y `ADR_REGISTER`, todos en estado DRAFT. La publicación no acepta A7 ni crea Snapshot ni autorización.
2. La aceptación de A7 exige una decisión SCC independiente sobre el paquete de definición y planificación completo, vinculada al digest de los artefactos y la revisión exactos. El Agent Director y los especialistas deben producir las tres propuestas tipadas `UX_UI_DESIGN`, `ARCHITECTURE_DESIGN` y `ADR_REGISTER`; el publisher existente solo publica propuestas verificadas como DRAFT. No se infieren estos artefactos desde una contribución genérica.
3. La activación se identifica por `project_id + request_id + canonical_phase_id + source_decision_or_acceptance_digest + plan_id + task_id`. Repetir la solicitud con el mismo scope debe recuperar/reutilizar la ejecución y publicación existentes; cualquier digest o identidad distinta debe bloquear el replay.
4. La recuperación debe consultar los registros persistidos SCC/CAYU y reanudar únicamente el trabajo pendiente. No se añade un ledger de decisiones, un coordinador ni un worker paralelo.
5. La llamada externa a CAYU no debe ejecutarse dentro de la transacción de decisión SCC. El punto de emisión debe ser recuperable y no puede convertir un fallo del worker en una segunda decisión, ni aprobar artefactos, congelar Snapshot, autorizar o despachar producción.
6. La aceptación de A7 sigue siendo una decisión SCC separada de la decisión de inversión A6. La generación y publicación DRAFT no constituyen aprobación.

#### Consecuencia para la implementación

El caller debe residir en la composición de aplicación SCC/CAYU ya existente y consumir el ledger canónico, la evidencia Design Standard y el contexto workload-authenticated `POST /v1/specification/context`. No debe engancharse a `LifecycleGovernanceService.advance()` mediante un mapeo ordinal. Antes de implementar emisión recuperable se debe identificar el punto de escritura/confirmación de A5/A6 en la capa SCC que comparte la base SQLite canónica; la activación debe ser derivable de esos registros y deduplicable por su digest. La ejecución de CAYU y el readback permanecen fuera de la transacción de decisión.

Esta reconciliación corrige la ambigüedad de activación; no declara implementado el caller ni cerrado el flujo A6/A7.
