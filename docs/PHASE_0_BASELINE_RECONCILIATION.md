# Fase 0 — Baseline y reconciliación P1–P10

**Rama:** `feat/p1-p10-world-class-foundation`  
**PR:** #81 (Draft)  
**Alcance:** localizar y clasificar activos canónicos antes de añadir implementación funcional.  
**Estado:** baseline documental y catálogo tipado incorporados; ejecución de pruebas y CI del nuevo HEAD pendientes.

## Hallazgos confirmados en el código de la rama base

| P | Activos canónicos localizados | Decisión Fase 0 |
|---|---|---|
| P1 | `project_intake.py`, SCC SQLite `store.py` | Reutilizar clasificación existente; ampliar persistencia SCC para expediente de solicitud. |
| P2 | `lifecycle_service.py`, `route_b.py`, `route_c.py` | Reutilizar contratos A/B/C; agregar matriz de conformidad y pruebas, no otro router. |
| P3 | Contratos B/C, baseline de activos e interfaces | No se encontró un módulo dedicado de análisis de impacto en la búsqueda indexada; especificar el contrato sobre activos existentes. |
| P4 | CAYU task/worker lifecycle, SCC authorization | Recuperación durante ejecución activa sigue siendo una brecha conocida. No eludir restricciones nativas de CAYU. |
| P5 | `scc_authorization.py`, `GOVERNANCE.md` | Reutilizar identidad y autorización exacta; ampliar cobertura Zero Trust y pruebas negativas. |
| P6 | Workflow de especificación y documento rector | Integrar cinco referencias como capacidades metodológicas, no runtimes. |
| P7 | Documento de observabilidad, QCID | Reutilizar auditoría y evidencia; cerrar correlación E2E y vistas operativas. |
| P8 | Suites SCC Governance y OPC Agents | Reutilizar CI y pruebas; ligar cada resultado al SHA probado. |
| P9 | `cockpit/`, documentos funcionales | Evolucionar el cockpit existente, no construir otro. |
| P10 | Governance y criterios de aceptación | Crear matriz de madurez sustentada en evidencia y revisión independiente. |

## Reglas de reconciliación

1. `project_intake.py` ya selecciona A/B/C y valida partición híbrida. No es, sin embargo, un registro durable de solicitudes. P1 debe ampliar el almacenamiento SCC existente.
2. `lifecycle_service.py` compone contratos de ruta. Route B dispone de siete fases y Route C de doce fases; Route A tiene doce slots con gates dedicados A8–A12. P2 debe probar sus invariantes, no reemplazarlos.
3. Las rutas B/C ya contienen evidencia, cambios, workstreams y dependencias. P3 debe consumir esas fuentes y un baseline versionado.
4. La recuperación post-completado/replay no equivale a recuperación durante ejecución activa. P4 conserva esta última como brecha hasta que CAYU nativo la soporte y una prueba fault-injection lo demuestre.
5. Identidad, autorización de Snapshot exacto e idempotencia ya son reglas explícitas. P5 las endurece por frontera.
6. El QCID y la documentación de observabilidad existen. P7 no debe inventar otro sistema de auditoría.
7. El Cockpit actual incluye un prototipo browser-only. P9 debe conectar sus vistas a APIs canónicas; el prototipo no demuestra operación profesional.
8. Los resultados históricos de tests/CI no se heredan como evidencia de esta rama.

## Entregables de código de Fase 0

- `scc_core.phase_zero_baseline`: catálogo P1–P10 de activos canónicos, disposición REUSE/EXTEND/VERIFY/GAP, hallazgo y siguiente incremento.
- Pruebas unitarias de integridad del catálogo y de hallazgos críticos.
- Este informe de reconciliación.

## Criterio de salida

Fase 0 queda técnicamente preparada cuando:
- P1–P10 tienen propietario y activos canónicos identificados.
- Las brechas se distinguen de capacidades existentes.
- No se ha creado ningún runtime/store/worker duplicado.
- Las pruebas nuevas pasan en el HEAD de la PR y el CI del mismo SHA confirma el resultado.

**No se declara P1–P10 implementado ni se habilita producción con esta fase.**
