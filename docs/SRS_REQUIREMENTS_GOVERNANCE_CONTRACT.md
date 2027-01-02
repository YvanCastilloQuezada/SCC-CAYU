# Contrato de Especificación de Requisitos de Software (SRS) en SCC-CAYU

**Estado:** contrato de integración documental; no declara una implementación SRS completa.
**Fecha:** 2026-12-26
**Norma de referencia:** ISO/IEC/IEEE 29148:2018.
**Autoridad:** SCC.
**Ejecución:** CAYU 0.28.0.
**Persistencia:** SQLite existente.

## 1. Decisión arquitectónica

El SRS será el artefacto normativo de requisitos del proyecto. No se introduce un subsistema paralelo de requisitos, una base de datos nueva, un segundo registro de artefactos ni otro motor de workflow.

La implementación debe reutilizar el Design Standard de SCC:
- `DESIGN_ARTIFACTS` ya contiene `REQUIREMENTS_SPECIFICATION`.
- `design_artifacts` conserva contenido JSON, versión, digest, propietario, referencias de evidencia y estado de revisión.
- `design_artifact_reviews` conserva las decisiones de revisión.
- `design_snapshots` congela el manifiesto de diseño y su digest.
- Las rutas HTTP existentes `/v1/design/artifacts` y `/v1/design/artifact-reviews` proporcionan la superficie inicial.

Por tanto, **no crear `srs_documents` ni endpoints paralelos `/v1/srs`**. Esa propuesta anterior duplicaría el almacén y la autoridad que ya existen. El SRS se registra como artefacto `REQUIREMENTS_SPECIFICATION` dentro del paquete de diseño.

## 2. Contenido mínimo del SRS

El artefacto estructurado debe cubrir, como mínimo:

1. Identificación, versión, estado, propósito, alcance y exclusiones.
2. Contexto del producto y relaciones con sistemas externos.
3. Clases de usuario, responsabilidades y permisos.
4. Entorno operativo, restricciones, supuestos y dependencias.
5. Interfaces de usuario, hardware, software y comunicaciones.
6. Requisitos funcionales identificados de forma estable (`RF-...`).
7. Requisitos no funcionales identificados de forma estable (`RNF-...`), expresados con métricas, condiciones, umbrales y método de verificación.
8. Reglas de negocio (`RN-...`).
9. Criterios de aceptación y métodos de verificación.
10. Matriz de trazabilidad requisito → diseño/decisión → componente → prueba → evidencia → resultado.

La estructura JSON debe validarse mediante un schema versionado. Markdown puede conservarse como representación legible, pero el contenido autorizado debe tener una representación canónica estructurada y un digest reproducible. No se debe asumir que cualquier texto Markdown es un contrato verificable.

## 3. Identidad, versión e integridad

Cada SRS debe tener:
- `srs_id` estable;
- `project_id`;
- versión semántica o revisión monotónica explícita;
- lista de requisitos con IDs únicos dentro del documento;
- estado de revisión;
- digest calculado por el mecanismo canónico del Design Standard.

Los cambios no sobrescriben una versión aprobada. Se registra una nueva versión append-only, se somete a revisión y produce un nuevo Snapshot. El Snapshot congelado debe incluir el identificador, versión y digest del SRS en su manifiesto de artefactos.

La autorización de ejecución debe seguir vinculada al Snapshot exacto y su digest. Un cambio posterior del SRS exige un nuevo Snapshot y una autorización que cubra ese nuevo alcance. No se crea una autorización adicional durante dispatch ni recovery.

## 4. Trazabilidad y verificación

La matriz de trazabilidad no es un campo narrativo de un agente. Cada relación debe ser verificable:
- requisito;
- elemento de diseño/arquitectura que lo satisface;
- componente o interfaz afectada;
- prueba que lo verifica;
- evidencia persistida;
- resultado de la prueba;
- estado de cobertura y hallazgos.

Estados mínimos de cobertura: `COVERED`, `PARTIAL`, `NOT_COVERED`, `NOT_APPLICABLE`, `BLOCKED`. `NOT_APPLICABLE` requiere justificación y revisión; no equivale a PASS.

El reviewer independiente puede proponer cobertura y señalar ambigüedades, contradicciones y omisiones. No puede crear evidencia, declarar pruebas ejecutadas ni aprobar por sí solo un requisito. SCC verifica las referencias y los resultados contra evidencia persistida. Los requisitos críticos no cubiertos bloquean el gate aplicable.

## 5. Reparto de responsabilidades

- **Copilot:** ayuda a elicitar, aclarar y revisar requisitos; no aprueba.
- **Project Director:** mantiene vínculo con objetivos, alcance, plan, hitos y cambios del proyecto.
- **Prompt Director / Agent Selector:** distribuyen contexto y requisitos relevantes a los especialistas; no modifican el SRS autorizado.
- **Especialistas CAYU:** analizan requisitos dentro de sus competencias y entregan resultados con IDs de requisito.
- **Red Team:** busca contradicciones, ambigüedades, riesgos y requisitos omitidos.
- **Integrador:** consolida alternativas y recomendaciones sin sustituir la evidencia original.
- **Reviewer independiente:** revisa cobertura y consistencia; no es autoridad de aceptación.
- **QCID:** supervisa cobertura, defectos, tendencias y mejora; no autoriza ni se autoaprueba.
- **SCC:** mantiene el artefacto aprobado, revisiones, Snapshot, autorizaciones, decisiones, evidencia y aceptación.
- **CAYU 0.28.0:** ejecuta las tareas autorizadas; no es dueño del requisito ni de la decisión de aceptación.

## 6. Reglas para requisitos no funcionales

No mapear automáticamente un RNF a un límite de ejecución de SCC. Por ejemplo:
- P95 de API requiere un benchmark con carga, entorno y percentil definidos; `max_wall_seconds` no demuestra P95.
- 99.9% de disponibilidad requiere una ventana de observación, SLI/SLO y evidencia operativa; `deadline_at` no demuestra uptime.
- Argon2id/bcrypt y TLS son controles de diseño/seguridad que se verifican sobre implementación y configuración; `allowed_actions` no los demuestra.
- La concurrencia, consumo de tokens y duración de una ejecución son límites de recursos distintos de los objetivos de calidad del producto.

Cada RNF debe definir métrica, unidad, umbral, condiciones de medición, ambiente, tamaño de muestra o duración, método, evidencia y regla PASS/FAIL. Si falta alguno de esos elementos, debe marcarse como incompleto o ambiguo, no inventarse un valor.

## 7. Integración con el flujo de proyecto

1. Copilot y Project Director reciben la necesidad y el contexto.
2. Se elabora y valida el SRS durante definición del producto.
3. El SRS se registra como `REQUIREMENTS_SPECIFICATION` mediante Design Standard.
4. Se revisa y aprueba con identidad SCC y evidencia.
5. El Design Snapshot incluye el SRS aprobado y su digest.
6. Los agentes y CAYU reciben el Snapshot y las secciones autorizadas pertinentes.
7. Los artefactos, pruebas y resultados registran IDs de requisito.
8. El verificador contrasta cobertura con evidencia persistida.
9. QCID supervisa brechas y acciones correctivas.
10. SCC decide aceptación contra el Snapshot y los resultados verificados.

## 8. Condiciones antes de codificar extensiones

Antes de añadir código, inspeccionar y probar:
- validación del schema SRS;
- unicidad y versionado de requisitos;
- serialización canónica y digest;
- readback después de reabrir SQLite;
- inclusión del SRS en el manifiesto y digest del Snapshot;
- bloqueo de dispatch si el SRS/Snapshot cambió;
- trazabilidad requisito-prueba-evidencia;
- revisión independiente y autorización de aceptación;
- migración compatible con bases SQLite existentes.

Solo implementar extensiones que no estén ya cubiertas por el Design Standard, Snapshot, Evidence Verifier o stores existentes. Las tablas y endpoints adicionales deben justificarse con una brecha demostrada.

## 9. Estado de integración

| Elemento | Estado verificado |
|---|---|
| Tipo de artefacto `REQUIREMENTS_SPECIFICATION` | Existe en Design Standard |
| Almacén versionado de artefactos y digest | Existe en Design Standard |
| Revisión de artefactos | Existe en Design Standard |
| Snapshot y digest de manifiesto | Existe en Design Standard |
| Endpoint de artefactos de diseño | Existe en SCC API |
| Schema SRS específico y validación de RF/RNF | No verificado |
| Matriz de trazabilidad requisito-prueba-evidencia ejecutable | No verificada como capacidad SRS integral |
| IDs de requisitos propagados a outputs/observaciones CAYU | No verificado |
| Gate de aceptación que exige cobertura completa de requisitos críticos | No verificado como contrato SRS específico |
| Readback de SRS aprobado y digest tras reinicio | Requiere prueba específica |

**Conclusión:** la base arquitectónica para absorber el SRS ya existe. La integración correcta reutiliza Design Standard y Snapshot; la brecha pendiente es el contrato de datos, validación semántica, trazabilidad ejecutable y pruebas. No crear `srs_documents` ni duplicar stores.


## 10. Alineación normativa ampliada (corte: 2026-12-26)

La referencia principal de ingeniería de requisitos sigue siendo **ISO/IEC/IEEE 29148:2018**, edición publicada y confirmada en 2024. ISO ya tiene en desarrollo **ISO/IEC/IEEE DIS 29148, edición 3**, en etapa de consulta/votación (40.60 al corte de esta revisión); todavía no debe citarse como norma publicada ni reemplazar la edición vigente. El contrato debe mantener una matriz de vigilancia normativa y preparar una evaluación de impacto cuando se publique la nueva edición.

Normas complementarias que aplican según el tipo de producto:

| Norma | Aplicación en SRS / diseño / verificación | Estado al 2026-12-26 |
|---|---|---|
| ISO/IEC/IEEE 29148:2018 | Ingeniería, análisis, especificación, validación y gestión de requisitos | Publicada; confirmada en 2024; revisión DIS en curso |
| ISO/IEC/IEEE 12207 | Procesos del ciclo de vida del software | Referencia de ciclo de vida; aplicar edición vigente confirmada al aprobar el plan normativo del proyecto |
| ISO/IEC/IEEE 15288 | Procesos del ciclo de vida de sistemas | Aplicable cuando el alcance sea sistema/software intensivo |
| ISO/IEC 25010:2023 | Modelo de calidad del producto software/ICT; base para RNF medibles | Publicada |
| ISO/IEC 25019:2023 | Calidad en uso | Publicada |
| ISO/IEC 25059:2023 | Modelo de calidad específico para sistemas de IA | Publicada; FDIS de segunda edición en desarrollo; no anticipar conformidad con borrador |
| ISO/IEC TS 25058:2024 | Guía para evaluación de calidad de sistemas IA | Publicada como especificación técnica |
| ISO/IEC 5338:2023 | Procesos del ciclo de vida de sistemas de IA | Publicada |
| ISO/IEC 23894:2023 | Gestión de riesgos específicos de IA | Publicada |
| ISO/IEC 42001:2023 | Sistema de gestión organizacional de IA (AIMS) | Publicada |
| ISO/IEC 5259 (serie) | Calidad de datos para analítica e IA | Aplicar partes vigentes que correspondan al uso de datos |
| ISO 21502:2020 | Dirección y gestión del proyecto, incluida planificación y control | Publicada; guía de gestión de proyectos |

No se declara que todas las normas sean normativas obligatorias para todo proyecto. El Project Director debe determinar aplicabilidad, justificar exclusiones y registrar edición/estado consultados. La matriz normativa se aprueba como parte del plan del proyecto y se revisa ante cambios de alcance o publicación de nuevas ediciones.

### Requisitos específicos cuando el producto incorpora IA

El SRS debe identificar explícitamente si el sistema contiene IA, qué componentes la usan y para qué tareas. Cuando aplique, añadir requisitos verificables para:
- propósito previsto, usuarios afectados, contexto y límites de uso;
- datos: procedencia, derechos, calidad, representatividad, preparación, etiquetado, linaje, retención y controles de acceso;
- modelo: identidad/versionado, configuración, evaluación, límites conocidos, deriva y condiciones de actualización;
- rendimiento por tarea y segmento pertinente, calibración/incertidumbre cuando aplique, robustez y comportamiento ante entradas fuera de distribución;
- supervisión humana, intervención, reversión, escalamiento y modos degradados;
- transparencia, explicabilidad apropiada al riesgo, trazabilidad y registro de decisiones;
- seguridad, privacidad, ciberseguridad, sesgos/impactos y gestión de incidentes;
- evaluación predespliegue, monitorización en operación, reevaluación y retirada;
- consumo/costo computacional, latencia y sostenibilidad cuando sean objetivos pertinentes.

No convertir estos puntos en umbrales inventados. Cada requisito debe fijar contexto, población/dataset de evaluación, métrica, umbral aprobado, método, tamaño de muestra, responsable y evidencia. Las métricas de IA deben reflejar la tarea y el daño potencial; una sola métrica global no demuestra calidad ni confiabilidad.

### Separación SRS–cronograma

La SRS puede declarar fechas externas, ventanas, restricciones temporales y requisitos de calendario que condicionen al producto. **No es el repositorio del cronograma de ejecución del proyecto.** El cronograma maestro es un artefacto de gestión del proyecto, separado, controlado por SCC y vinculado al SRS y al Snapshot. La regla y su estructura se definen en `docs/PROJECT_MASTER_SCHEDULE_GOVERNANCE.md`.
