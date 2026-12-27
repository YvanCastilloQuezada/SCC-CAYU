# Route A: correspondencia entre fases de producto y contratos de transición

**Estado:** decisión arquitectónica de separación de conceptos; no es una declaración de equivalencia ni de cierre de implementación.  
**Fecha:** 2026-12-26  
**Rama:** `docs/intake-evaluation-sequence-20261226`

## Decisión

Las doce fases de `project_intake.py` son fases del proceso de producto y de gobernanza del encargo. Los diez contratos de `LifecycleGovernanceService` son contratos históricos de dossier/revisión para hitos de lifecycle y entrega.

No deben compartir un único contador ni tratarse como si A1–A12 fuera una renumeración de A1–A10. La relación es de cobertura de evidencia y dependencia, no de equivalencia ordinal. Se preservan los IDs históricos y los registros ya persistidos.

## Inventario de las doce fases canónicas

| Fase | Nombre canónico | Propósito de control |
|---|---|---|
| A1 | RECEPCION_NECESIDAD | Registrar necesidad y contexto; no aprobar inversión ni ejecución. |
| A2 | DISCOVERY_PRODUCTO | Investigar problema, usuarios, evidencia, alternativas y límites. |
| A3 | PREFACTIBILIDAD | Comparar opciones y descartar inviabilidad temprana. |
| A4 | FACTIBILIDAD | Validar factibilidad técnica, económica, operativa, legal y de entrega. |
| A5 | DECISION_INVERSION_SCC | Decisión SCC explícita: GO, CONDITIONAL_GO o NO_GO. |
| A6 | DEFINICION_PRODUCTO_REQUISITOS | Fijar alcance, requisitos, métricas y aceptación. |
| A7 | DISENO_UX_UI_ARQUITECTURA | Diseñar experiencia, interfaz y arquitectura. |
| A8 | SEGURIDAD_INTEGRACION_PRUEBAS | Cerrar amenazas, contratos, integración y estrategia de pruebas. |
| A9 | REVISION_FORMAL_DISENO | Revisión independiente del paquete de diseño. |
| A10 | ESPECIFICACION_LINEA_BASE | Congelar especificación y baseline verificable. |
| A11 | AUTORIZACION_SCC_EJECUCION_CAYU | Autorizar el Snapshot/digest exacto para despacho gobernado. |
| A12 | VERIFICACION_ACEPTACION_OPERACION | Verificar resultado, aceptar, operar o devolver a corrección. |

## Contratos históricos presentes en runtime

| Contrato de transición | Implementación | Alcance que se observa en el código |
|---|---|---|
| A1 | `preliminary_study.py` | Estudio preliminar y evidencia de descubrimiento temprano. |
| A2 | `preinvestment.py` | Evaluación de preinversión y recomendación de comité. |
| A3 | `product_blueprint.py` | Blueprint de producto, usuarios, requisitos y arquitectura conceptual. |
| A4 | `feasibility.py` | Dossier/revisión de factibilidad; exige evidencia de preinversión y blueprint anteriores. |
| A5 | `delivery_lifecycle.py` / `business_plan` | Plan de negocio. |
| A6 | `delivery_lifecycle.py` / `development` | Desarrollo y baseline de requisitos/arquitectura, código, integración, QA y seguridad. |
| A7 | `delivery_lifecycle.py` / `implementation` | Ejecución e implementación/despliegue. |
| A8 | `delivery_lifecycle.py` / `launch` | Lanzamiento y comercialización. |
| A9 | `delivery_lifecycle.py` / `operations` | Operación y mantenimiento. |
| A10 | `delivery_lifecycle.py` / `evolution` | Optimización y evolución. |

## Hallazgos de correspondencia

1. A1–A4 históricos no siguen el orden de las fases de producto: el contrato histórico A3 (blueprint) precede al contrato A4 (factibilidad), mientras que la secuencia canónica exige factibilidad A4 antes de decisión A5 y definición A6.
2. La fase canónica A5 es una decisión de inversión SCC; no debe confundirse con un artefacto de blueprint ni con la mera recomendación de comité de preinversión.
3. Las fases canónicas A6–A10 describen definición, diseño, seguridad, revisión formal y baseline. Parte de esa evidencia está distribuida entre los contratos A3, A6 y los servicios de Design Standard, no en cinco contratos equivalentes.
4. Las fases canónicas A11–A12 abarcan autorización de ejecución y aceptación/operación. No deben inferirse como cubiertas solo porque el lifecycle histórico tenga contratos A7–A10 de implementación, lanzamiento, operación y evolución.
5. Por tanto, el ledger secuencial A1–A10 actual garantiza el orden de sus diez contratos históricos, pero **no demuestra por sí solo** que las doce fases canónicas del proceso de producto se hayan completado en el orden normativo.

## Arquitectura objetivo

Mantener dos identidades explícitas:

- `RoutePhaseId`: A1–A12, identidad estable de la fase canónica de producto.
- `LifecycleContractId`: contratos históricos A1–A10, identidad estable de los contratos dossier/review.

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
- A: contratos históricos A1–A10 y doce fases de `DesignStandardStore`; A11/A12 no están registrados como contratos de transición en `LifecycleGovernanceService`. Sus operaciones de dominio están implementadas, pero su avance integrado en un ledger único de doce fases no está demostrado.
- La cobertura contractual de rutas no demuestra por sí sola la ejecución E2E SCC → CAYU → SCC. C15 permanece abierto hasta la prueba cross-process durable.

## Corrección de cardinalidad del ledger SCC — 2026-12-26

La inspección del código detectó una inconsistencia adicional: las tablas SQLite `governance_decisions` y `lifecycle_transitions` ya admitían stages 1–12 para A/B/C, pero `record_decision()` y `authorize_transition()` limitaban Route A a 10. Esto impedía registrar las decisiones/transition IDs A11 y A12 de la ruta canónica, aun cuando el esquema ya admitía esos valores.

Se corrigió el límite de Route A a 12 en ambos puntos de validación del Governance Gate. Se añadieron pruebas que recorren y persisten en orden los doce stages A1–A12, verifican la lectura posterior del ledger y rechazan A13.

**Límite de esta corrección:** amplía la cardinalidad del ledger de decisiones/transiciones; no crea por sí sola los dossier/review verifiers específicos de las fases canónicas A11/A12. El método `LifecycleGovernanceService.advance()` sigue exigiendo contratos A1–A10. Para A11/A12 se necesita completar el contrato de fase y su evidencia Snapshot/autorización/receipt antes de exponer una operación de transición de aplicación. No se debe invocar directamente `commit_transition()` como sustituto de esa validación de dominio.

Los nuevos tests requieren CI del HEAD actualizado; no se declaran aprobados hasta observar esos jobs.

## Corrección normativa: estructura contractual de las doce etapas — 2026-12-27

La siguiente estructura define el ciclo contractual canónico de las rutas A, B y C. Esta definición sustituye cualquier interpretación anterior que agrupe de forma ambigua Snapshot/autorización, dispatch/resultados o QCID/aceptación. No renumera ni cambia el significado de los contratos históricos.

| N.º | Etapa canónica | Responsabilidad principal |
|---:|---|---|
| 1 | Recepción y continuidad | Registrar solicitudes, contexto y continuidad del proyecto. |
| 2 | Investigación y clasificación | Comprender el problema y clasificar el encargo. |
| 3 | Discovery | Identificar oportunidades, necesidades y alternativas. |
| 4 | Prefactibilidad | Descartar opciones inviables preliminarmente. |
| 5 | Factibilidad | Evaluar viabilidad técnica, económica, operativa y de riesgos. |
| 6 | Decisión SCC | Resolver la decisión de gobierno correspondiente. |
| 7 | Definición y planificación | Establecer alcance, entregables, recursos y plan. |
| 8 | Snapshot y autorización | Congelar el contexto aprobado y emitir la autorización de ejecución. |
| 9 | Dispatch y ejecución | Entregar la autorización original al CAYU 0.28.0 y ejecutar. |
| 10 | Resultados y evidencia | Recuperar recibos, artefactos, métricas y evidencias verificables. |
| 11 | QCID y aceptación | Verificación independiente y aceptación gobernada. |
| 12 | Replanificación y continuidad | Gestionar correcciones, cambios y siguiente ciclo. |

### Reglas de interpretación y enforcement

1. Las doce etapas son identidades de proceso, no los diez contratos históricos de `LifecycleGovernanceService`, ni los índices internos de `DesignStandardStore`. No se permite inferir equivalencia por número.
2. Cada etapa debe tener contrato de entrada, evidencia mínima, responsable/autoridad de cierre, condición READY/BLOCKED y referencias durables al proyecto y solicitud. Los contratos existentes se reutilizan cuando su semántica coincide; se amplían o crean contratos solo para brechas demostradas.
3. La etapa 8 congela un Snapshot inmutable y vincula una autorización SCC existente al Snapshot ID y digest exactos. No se crea una autorización nueva durante dispatch, reintento o recuperación.
4. La etapa 9 consume esa autorización original y despacha a CAYU 0.28.0. La identidad del ejecutor, intent, Snapshot, digest y autorización deben quedar correlacionados en la evidencia de ejecución.
5. La etapa 10 recupera y reconcilia la evidencia durable de CAYU. Un estado SUCCEEDED sin recibo/proof durable y readback verificable no satisface la etapa.
6. La etapa 11 exige QCID independiente PASS sobre el digest de evidencia reconciliada, verificación de ejecución separada y aceptación SCC por una identidad distinta del verificador. La aceptación debe referirse al mismo Snapshot y digest.
7. La etapa 12 gobierna el resultado posterior: cierre/continuidad o apertura de un nuevo ciclo de replanificación con referencias a la versión anterior. No se modifica retroactivamente un Snapshot autorizado.
8. La decisión SCC de la etapa 6 no equivale a la autorización de ejecución de la etapa 8.
9. Las rutas A/B/C convergen en los mismos contratos de Snapshot, autorización original, dispatch, recibo, reconciliación, QCID, aceptación y replanificación; sus contratos previos pueden diferir según el tipo de encargo.
10. No se declara una etapa implementada por la mera existencia de un documento, fixture o registro de ledger. El cierre requiere enforcement ejecutable y pruebas sobre el almacén SQLite real.
11. La aceptación no debe confundirse con resultados/evidencia: etapa 10 produce y reconcilia la evidencia; etapa 11 la evalúa independientemente y decide aceptación.
12. La replanificación no reabre ni altera la autorización o Snapshot anteriores. Debe crear una nueva revisión/ciclo con trazabilidad al antecedente.

### Estado de correspondencia del código inspeccionado en PR #65

El `DesignStandardStore` inspeccionado contiene doce índices internos (0–11), pero sus nombres actuales (`INTAKE`, `DISCOVERY`, `PREFEASIBILITY`, `FEASIBILITY`, `INVESTMENT_DECISION`, `PRODUCT_DEFINITION`, `UX_UI_ARCHITECTURE`, `SECURITY_INTEGRATION_TESTS`, `FORMAL_DESIGN_REVIEW`, `TECHNICAL_SPECIFICATION_BASELINE`, `SCC_AUTHORIZATION_CAYU_EXECUTION`, `VERIFICATION_ACCEPTANCE_OPERATION`) no son equivalentes uno a uno a la estructura contractual aquí definida. En particular, no separan como etapas independientes dispatch/ejecución, resultados/evidencia y QCID/aceptación, ni expresan explícitamente replanificación/continuidad.

Por tanto, este documento fija la semántica objetivo, pero **no declara que el enforcement de las doce etapas ya esté alineado**. Antes de cambiar IDs o migrar datos se debe inventariar consumidores, persistencia y pruebas; definir una matriz explícita de cobertura; y conservar los IDs históricos. La brecha se cierra mediante contratos y pruebas integrados en SQLite SCC, sin crear un ledger paralelo ni duplicar responsabilidades de CAYU.

### Verificación CI del PR #65

El workflow `52071753113` terminó con los cinco jobs en `success`: `scc-container`, `opc_agents`, `cayu-app`, `scc_governance` y `cayu-web`. Este resultado valida el HEAD probado por ese workflow; no demuestra por sí mismo que la estructura contractual de esta sección ya esté implementada ni que exista una E2E cross-process SCC → CAYU → SCC.
