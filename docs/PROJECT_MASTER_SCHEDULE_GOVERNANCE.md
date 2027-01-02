# Gobernanza del Cronograma Maestro del Proyecto SCC-CAYU

**Estado:** contrato de planificación y control; no declara todavía un cronograma operativo cargado ni fechas aprobadas.
**Fecha de definición:** 2026-12-26
**Propietario del plan:** Project Director
**Autoridad de aprobación y control:** SCC
**Motor de ejecución:** CAYU 0.28.0
**Persistencia:** stores y artefactos SQLite existentes; no introducir PostgreSQL ni un planificador paralelo.

## 1. Propósito y decisión

Todo proyecto gestionado por SCC-CAYU debe tener un **Cronograma Maestro del Proyecto (CMP)**. Este cronograma es el instrumento que gobierna la secuencia temporal del trabajo desde recepción hasta aceptación, operación y mejora. No es una lista informativa de tareas ni un Gantt desconectado de las autorizaciones.

El CMP se registra como artefacto gobernado del Design Standard, versionado, revisado y vinculado al SRS, al presupuesto, a los riesgos, a los responsables, a la estructura de trabajo y al Design Snapshot. No se crea un subsistema de planificación, base de datos o API paralelos antes de demostrar que las capacidades existentes no lo soportan.

**Separación de artefactos:**
- SRS: qué debe cumplir el producto y cómo se verificará.
- CMP: qué trabajo se hará, en qué orden, por quién, con qué recursos y cuándo.
- Presupuesto: cuánto recurso económico está autorizado y consumido.
- Snapshot: congela el conjunto exacto de artefactos que sustentan una autorización.
- SCC: aprueba línea base, cambios, gates y aceptación.
- Project Director: elabora, integra, mantiene y pronostica el CMP.
- CAYU: ejecuta tareas autorizadas y devuelve estados/evidencias; no cambia la línea base por sí mismo.
- QCID: verifica calidad de datos del avance, desviaciones, defectos y acciones de mejora; no autoriza cambios.

## 2. Referencias normativas

Aplicar de forma proporcional al contexto y alcance:
- ISO 21502:2020 — guía de dirección y gestión de proyectos; referencia principal para planificación y control del proyecto.
- ISO/IEC/IEEE 29148:2018 — ingeniería de requisitos y contenido/gestión de los artefactos de requisitos; no define por sí sola el cronograma del proyecto.
- ISO/IEC/IEEE 12207 y 15288 — procesos del ciclo de vida de software y sistemas, según alcance y ediciones vigentes.
- ISO/IEC 25010:2023 e ISO/IEC 25019:2023 — calidad del producto y calidad en uso, que generan actividades de verificación/validación.
- Cuando haya IA: ISO/IEC 5338:2023 (ciclo de vida IA), ISO/IEC 23894:2023 (riesgos IA), ISO/IEC 42001:2023 (gestión organizacional IA), ISO/IEC 25059:2023 y TS 25058:2024 (calidad/evaluación de sistemas IA), además de partes aplicables de ISO/IEC 5259 (calidad de datos).

La revisión ISO/IEC/IEEE DIS 29148 en desarrollo y cualquier FDIS/DIS de otras normas son material de vigilancia, no base para declarar conformidad con una norma aún no publicada. Registrar edición, estado y fecha de consulta en la matriz normativa del proyecto.

## 3. Ubicación dentro del ciclo de vida

El CMP se crea durante planificación, después de disponer de una definición inicial de alcance, objetivos, entregables, restricciones, riesgos y estimación de recursos. Se aprueba antes de iniciar ejecución comprometida. Su cobertura abarca todo el ciclo de vida:
1. Recepción y continuidad.
2. Investigación y clasificación.
3. Definición.
4. Planificación.
5. Preparación del encargo.
6. Ejecución.
7. Supervisión y verificación.
8. Aceptación y entrega.
9. Replanificación y continuidad.

En las rutas A/B/C, el CMP mantiene una estructura común, pero adapta actividades y dependencias:
- A / producto nuevo: discovery, prefactibilidad, factibilidad, decisión, SRS, diseño, construcción, verificación y operación.
- B / sistema existente: diagnóstico de solo lectura, línea base técnica, análisis de brechas, decisión de intervención, cambios controlados, regresión y aceptación.
- C / híbrido: workstreams NEW/EXISTING/SHARED, hitos de integración, compatibilidad y dependencias cruzadas.

Las nueve etapas transversales del ciclo de vida no sustituyen los desgloses A/B/C ni las fases especializadas del Design Standard. El CMP debe mapear cada actividad a la ruta y fase correspondiente sin mezclar sus taxonomías.

## 4. Contenido mínimo obligatorio del CMP

Cada actividad o paquete de trabajo debe contener:
- identificador estable (WBS/Activity ID);
- proyecto, ruta, etapa y gate relacionados;
- descripción y entregable verificable;
- responsable único y participantes;
- duración estimada y unidad;
- fecha de inicio/fin planificada y calendario aplicable;
- predecesoras, tipo de dependencia y restricciones;
- recursos/capacidad y costo estimado cuando aplique;
- criterio de terminado y método de verificación;
- requisitos SRS relacionados (IDs RF/RNF/RN);
- riesgos, supuestos y restricciones;
- estado, porcentaje físico ganado y evidencia;
- inicio/fin real, duración real y pronóstico;
- variación respecto de la línea base y causa;
- decisión/cambio SCC que autorizó cualquier modificación.

El CMP debe incluir además: diccionario WBS, hitos, ruta crítica, calendario laboral, buffers/reservas aprobadas, asignación de recursos, presupuesto temporalizado, dependencias externas, riesgos de calendario, criterios de replanificación y reglas de medición.

## 5. Línea base, seguimiento y cambios

1. Project Director prepara el cronograma inicial a partir del alcance y entregables descompuestos.
2. Especialistas estiman esfuerzo, duración, dependencias y riesgos; las estimaciones deben indicar método, supuestos y confianza.
3. QCID revisa integridad, trazabilidad, consistencia de dependencias y verificabilidad de entregables.
4. SCC registra la decisión de aprobación y congela la versión del CMP junto con SRS, presupuesto y demás artefactos en el Snapshot.
5. CAYU recibe únicamente tareas incluidas en el alcance autorizado y comunica eventos/recibos correlacionados con actividad, Snapshot, digest, autorización, tarea y ejecutor.
6. Project Director actualiza avance real y pronóstico; no reescribe la línea base aprobada.
7. Desviaciones que afecten alcance, hitos, costo, calidad, riesgos o ruta crítica generan una solicitud de cambio evaluada por impacto.
8. SCC aprueba/rechaza/aplaza el cambio. Si afecta la línea base autorizada, se emite nueva versión y Snapshot; la autorización existente no se amplía silenciosamente.
9. Se conserva historial de baseline, pronósticos, cambios, razones y aprobaciones.

El avance no se calcula contando tareas ni sumando porcentajes subjetivos. Debe basarse en reglas de valor ganado o hitos ponderados con criterios objetivos y evidencia de aceptación. Separar:
- avance físico verificado;
- esfuerzo consumido;
- costo real;
- plazo transcurrido;
- pronóstico de terminación;
- calidad y defectos abiertos.

No declarar una actividad terminada por el mero hecho de que CAYU haya devuelto estado SUCCEEDED: se requiere evidencia y criterio de aceptación correspondiente.

## 6. Indicadores mínimos

El CMP debe permitir calcular, cuando los datos estén disponibles:
- hitos cumplidos a tiempo / hitos vencidos;
- variación de inicio y fin (SV temporal) y desviación de duración;
- SPI/CPI solo cuando exista una línea base de valor/costo válida;
- estimación de fecha de terminación (EAC/forecast) con método explícito;
- trabajo bloqueado y antigüedad del bloqueo;
- tareas reabiertas y defectos por severidad;
- cobertura de requisitos críticos y pruebas;
- riesgo de ruta crítica y holgura;
- cambios aprobados, rechazados y pendientes.

No inventar SPI, CPI, EAC, P95 ni porcentajes de avance cuando falten datos. Mostrar N/D y la causa.

## 7. Reglas de control y bloqueos

- No iniciar ejecución comprometida sin CMP aprobado y Snapshot vigente.
- No despachar tareas fuera de la WBS/alcance autorizado.
- No permitir que un agente/CAYU cambie fechas base, dependencias, responsables aprobados o presupuesto.
- No aceptar hitos sin entregable y evidencia verificable.
- No cerrar etapa si los criterios de salida, requisitos críticos o controles aplicables siguen incumplidos.
- Cambios que alteren alcance, ruta crítica, hitos contractuales, costo, seguridad o riesgo requieren decisión SCC.
- El cronograma no puede reducir pruebas, controles o requisitos críticos para aparentar recuperación de plazo.
- Las replanificaciones conservan baseline anterior y motivo; no borran el historial de desviación.

## 8. Relación con SRS y trazabilidad

Cada requisito debe vincularse con una o más actividades de análisis, diseño, implementación, prueba y aceptación. Cada actividad que produce o verifica un requisito debe registrar sus IDs. Cambios al SRS disparan análisis de impacto sobre WBS, dependencias, duración, recursos, costo, pruebas y fecha objetivo.

La matriz de trazabilidad bidireccional será:
requisito → entregable/diseño → actividad WBS → componente → prueba → evidencia → resultado → hito/gate.

Una actividad sin requisito puede ser válida (gestión, seguridad transversal, infraestructura, capacitación, operación); debe tener justificación y entregable definido.

## 9. Datos y persistencia

Antes de implementar campos, tablas o endpoints, inspeccionar Design Standard, Project Director, lifecycle governance, artefactos, snapshots, evidence verifier y stores existentes. Reutilizar las estructuras existentes y SQLite. Añadir extensiones solo cuando una prueba de brecha demuestre que no se puede representar:
- WBS y dependencias;
- baseline y versiones;
- actuals y forecasts;
- recursos/costos temporalizados;
- cambios y aprobaciones;
- lectura consistente tras cierre/reapertura SQLite;
- auditoría y correlación de evidencias.

La persistencia debe sobrevivir reinicio y permitir reconstruir exactamente baseline, versión, digest, pronóstico y decisiones. No usar archivos efímeros como fuente de verdad.

## 10. Plantilla de registro de actividad

| Campo | Ejemplo de forma (no son datos reales) |
|---|---|
| activity_id | A-DEF-010 |
| name | Validar requisitos no funcionales |
| owner | rol/persona identificada |
| planned_start / planned_finish | fechas ISO 8601 aprobadas |
| duration | número + unidad |
| predecessors | IDs de actividades |
| deliverable | artefacto verificable |
| acceptance_criteria | condición objetiva |
| requirement_ids | RF-001, RNF-004 |
| status | NOT_STARTED / READY / IN_PROGRESS / BLOCKED / DONE / ACCEPTED |
| actual_start / actual_finish | fechas reales |
| percent_complete | medición sustentada |
| evidence_refs | referencias persistidas |
| baseline_version | versión congelada |
| variance_reason | causa y decisión asociada |

Los valores son ilustrativos; no deben persistirse como cronograma del proyecto real.

## 11. Estado de implementación

| Capacidad | Estado |
|---|---|
| Design Standard con artefactos y Snapshot | Existe como base reutilizable |
| Project Director y lifecycle governance | Existen; ProjectMonitoringService integra lecturas del plan y cronograma |
| ProjectScheduleStore SQLite | Implementado: revisiones DRAFT/PUBLISHED, pertenencia, timezone y lectura |
| Protección append-only de revisión publicada | Implementada mediante triggers SQLite |
| Proyección de fechas planificadas en supervisión | Implementada por ProjectMonitoringService |
| Digest canónico del cronograma e inclusión obligatoria en Snapshot | No verificado |
| Aprobación SCC de baseline y change control integral | No verificado |
| Actuals autenticados, evidencia de inicio/fin y avance ganado | No implementado/verificado; actuals permanecen null |
| Trazabilidad WBS ↔ requisito ↔ prueba ↔ evidencia ↔ aceptación | No verificada como flujo integral |
| Despacho CAYU correlacionado con WBS y baseline aprobado | No verificado |
| Dashboard Gantt con evidencia real y pronóstico | No verificado como capacidad integral |

**No se afirma que exista un cronograma operativo ni se asignan fechas ficticias.** El paso de implementación es inspeccionar las capacidades existentes, cerrar las brechas mínimas y cargar un CMP real cuando el alcance, recursos y estimaciones del proyecto estén sustentados.

## 12. Fuentes normativas consultadas

- ISO/IEC/IEEE 29148:2018: https://www.iso.org/standard/72089.html
- ISO/IEC/IEEE DIS 29148 (en desarrollo): https://www.iso.org/standard/94091.html
- ISO/IEC 5338:2023: https://www.iso.org/standard/81118.html
- ISO/IEC 42001:2023: https://www.iso.org/standard/42001
- ISO/IEC 23894:2023: https://www.iso.org/standard/77304.html
- ISO/IEC 25010:2023: https://www.iso.org/standard/25010
- ISO/IEC 25059:2023: https://www.iso.org/standard/80655.html
- ISO/IEC TS 25058:2024: https://www.iso.org/standard/82570.html
- ISO 21502:2020: https://www.iso.org/standard/74947.html
