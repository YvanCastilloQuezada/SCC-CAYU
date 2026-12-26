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
