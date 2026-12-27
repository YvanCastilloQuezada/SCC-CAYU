## Estado de integración vigente — 2026-12-27

Las quince capacidades transversales y de plataforma están declaradas **implementadas e integradas** en la línea canónica. La matriz y los límites de aceptación están centralizados en [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md), sección “Estado consolidado de capacidades”. No se deben reabrir como diseños pendientes ni duplicar sus motores.

**Distinción obligatoria:** integración de código no equivale a E2E aceptada. La ejecución integral SCC HTTP → CAYU HTTP → worker nativo → ArtifactStore/recibo v2 → readback/reconciliación y recovery continúa como gate de aceptación. No declarar E2E PASS ni producción habilitada hasta ejecutar esa corrida en el mismo SHA y conservar evidencia.

# Roadmap SCC-CAYU

**Fuente de dirección:** [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md), edición 1.6.0. Este roadmap organiza la evolución; no reabre capacidades ya confirmadas como implementadas.

## Línea 0 — Consolidación e integración documental/arquitectónica

- [x] Establecer SCC como gobierno y CAYU 0.28.0 como único motor operativo.
- [x] Definir el ciclo general de nueve etapas.
- [x] Consolidar las doce fases canónicas de las rutas A, B y C, mapeando especificaciones históricas especializadas sin crear rutas competidoras.
- [x] Ordenar el flujo: recepción y registro → contexto/clasificación → Discovery → prefactibilidad → factibilidad → decisión SCC → definición → diseño → Snapshot/autorización → ejecución → aceptación.
- [x] Definir AI Software Factory (14 etapas / 12 gates) y su mapeo a las rutas.
- [x] Reconocer como integradas las capacidades transversales consolidadas por el propietario.
- [x] Establecer documento rector y precedencia documental.
- [x] Sincronizar los documentos rectores y especializados revisados; separar decisiones vigentes de evidencia histórica y registrar la precedencia documental. La revisión futura se limita a documentos nuevos o afectados por cambios, no a repetir auditorías sin causa.

## Línea 1 — Integración técnica gobernada

- [x] Reconciliar documentalmente registro administrativo, evaluación de necesidad, decisión de inversión, definición del encargo y autorización del Snapshot.
- [ ] Verificar en runtime que cada transición del intake y lifecycle conserva estado, autoridad, evidencia y bloqueo ante falta de aprobación.

- [x] Desarrollar los componentes de identidad, autorización, intent, dispatch, worker nativo y correlación descritos en la matriz consolidada.
- [x] Mantener la única autorización vinculada al Snapshot exacto.
- [ ] Demostrar la cadena completa SCC+CAYU en E2E multiproceso: autorización existente, intent/digest, dispatch, worker nativo, tarea/ejecución real, recibo durable, readback y recuperación sin duplicados.
- [ ] Verificar el arranque coordinado con los entrypoints canónicos existentes, sin crear motor o supervisor paralelo.
- [ ] Cerrar las incidencias reales que surjan de la E2E y conservar evidencia reproducible.

## Línea 2 — Operación controlada

- [ ] Confirmar proveedor/modelo y ejecutar inferencia real.
- [ ] Validar persistencia y recuperación de tareas/sesiones tras reinicio.
- [ ] Validar autenticación, permisos por proyecto y límites de recursos.
- [ ] Validar despliegue, backup/restore, observabilidad y respuesta a incidentes.
- [ ] Aceptación operativa por SCC con QCID y verificación independiente.

## Línea 3 — AI Software Factory

- [ ] Aplicar Ruta A completa al piloto de calculadora científica, incluyendo estudios preliminares y gates pertinentes.
- [ ] Aplicar Ruta B a la evolución de software existente.
- [ ] Demostrar entregas repetibles con requisitos, arquitectura, pruebas, seguridad, documentación, operación y mejora.
- [ ] Medir calidad, tiempo, costo, defectos, recuperación y satisfacción.

## Línea 4 — Productos y comercialización

- [ ] Validar OPC AI Operating System y AI Software Factory como usos internos.
- [ ] Pilotear ARE Project Intelligence, Urban Intelligence, WebAR Station Management y AI Research Operations.
- [ ] Productizar únicamente cuando haya evidencia de valor, demanda, soporte y sostenibilidad.

## Regla de avance

Un elemento se marca completo cuando existe evidencia apropiada. No se marca como pendiente una capacidad que el propietario ya declaró desarrollada e integrada; se verifica solo la conexión o comportamiento específico que corresponda. No fusionar PRs ni activar producción sin autorización explícita.


## Bloqueos técnicos identificados en revisión de lifecycle — 2026-12-26

- [ ] Reconciliar Ruta A: doce fases canónicas de intake frente a diez contratos históricos A1–A10; definir equivalencias sin alterar silenciosamente IDs ni artefactos existentes.
- [x] Implementación inicial de enforcement transaccional en `SQLiteGovernanceStore.commit_transition()`; falta ejecutar suites y validar recuperación/compatibilidad con historiales existentes.
- [ ] Añadir pruebas de rechazo de saltos, cambios de ruta, etapa rechazada, carreras concurrentes, replay exacto y recuperación tras reabrir SQLite.
- [ ] Ejecutar suites afectadas y documentar SHA, entorno y resultados. No declarar cierre por inspección estática.


## Decisión de arquitectura Route A — 2026-12-26

Se separan formalmente las doce `RoutePhaseId` del proceso de producto de los diez `LifecycleContractId` históricos. No son equivalentes por número ni deben renumerarse. El ledger actual garantiza la secuencia de los contratos históricos, pero no acredita por sí solo el cierre de las doce fases canónicas. La matriz de cobertura y el plan de implementación están en [docs/ROUTE-A-PHASE-CONTRACT-MAPPING.md](docs/ROUTE-A-PHASE-CONTRACT-MAPPING.md). El registro persistente de las fases canónicas y sus autoridades sigue siendo trabajo técnico por implementar y probar.
