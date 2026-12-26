# Ruta B — Intervención de producto existente

## Posición dentro de la ruta corporativa canónica

Este documento desarrolla siete **agrupaciones funcionales especializadas** para intervenir un producto, servicio o sistema existente. La ruta corporativa normativa sigue siendo B1–B12, definida en `00-SCC-CAYU-REFINAL.md`, secciones 6.3 y 22. Las siete agrupaciones no constituyen una ruta alternativa, abreviada ni una segunda máquina de estados.

| Etapa especializada | Fases canónicas cubiertas | Delimitación |
|---|---|---|
| B1 — Diagnóstico y descubrimiento | B1–B3 | Recepción/identificación, discovery de solo lectura y baseline as-is con evidencia. |
| B2 — Evaluación de estado y viabilidad | B4–B6 | Diagnóstico de salud/deuda, prefactibilidad de intervención y factibilidad/escenarios. |
| B3 — Estrategia de intervención | B7 | Decisión SCC explícita sobre el destino del activo y sus condiciones. |
| B4 — Arquitectura y plan objetivo | B8–B10 | Requisitos/to-be, diseño de migración/seguridad/pruebas, revisión formal y baseline/Snapshot. |
| B5 — Ejecución controlada | B11 | Ejecución CAYU de cambios exactos autorizados por SCC. |
| B6 — Validación y aceptación | B12 (verificación y aceptación) | Verificación de todos los cambios y criterios; no incorpora cambios nuevos. |
| B7 — Operación y evolución | B12 (transferencia y operación) | Transferencia operativa, métricas y evolución posterior a aceptación. |

B6 y B7 son dos controles consecutivos dentro de la fase canónica B12, no fases canónicas B13/B14. La transición de B6 a B7 requiere aceptación formal; la operación no se presume por el mero cierre técnico de cambios. Los controles y entregables específicos de cada agrupación se mantienen íntegros.

## Propósito y separación de rutas

La Ruta B gobierna la intervención de un producto, servicio o sistema que ya existe. No es una variante abreviada de la Ruta A: su punto de partida es un activo con historia, usuarios, datos, comportamiento, dependencias y operación que deben preservarse o retirarse de forma controlada.

La Ruta A crea un producto nuevo. La Ruta B diagnostica y decide el destino de uno existente. Ambas pueden reutilizar gobierno SCC, catálogo OPC, comité, modelos, herramientas y ejecución CAYU, pero conservan expedientes, decisiones, estados y criterios de aceptación propios. Una intervención aprobada no debe reescribirse como si fuera un producto nuevo.

## Secuencia de siete etapas

| Etapa | Nombre | Resultado de salida |
|---|---|---|
| B1 | Diagnóstico y descubrimiento | Línea base verificable del producto existente |
| B2 | Evaluación de estado y viabilidad | Diagnóstico técnico, operativo, económico y de riesgo |
| B3 | Estrategia de intervención | Decisión de continuar, recuperar, modernizar, mejorar, transformar, reemplazar o cerrar |
| B4 | Arquitectura y plan objetivo | Estado objetivo, brechas, secuencia, recursos y criterios de aceptación |
| B5 | Ejecución controlada | Cambios ejecutados con trazabilidad, control de cambios y reversibilidad |
| B6 | Validación y aceptación | Evidencia de regresión, seguridad, datos, rendimiento y aceptación |
| B7 | Operación y evolución | Transferencia operativa, métricas, soporte y ciclo de mejora |

Cada etapa consume el expediente de la etapa previa y su decisión SCC vinculada a la versión exacta. Solo una decisión ACCEPTED desbloquea la siguiente etapa. ACCEPTED_WITH_CONDITIONS, CHANGES_REQUESTED y REJECTED no autorizan el avance.

## B1 — Diagnóstico y descubrimiento

### Inventario obligatorio
- Identidad del producto, propietario, propósito, historial y estado del ciclo de vida.
- Repositorios, ramas relevantes, versiones, licencias y procedencia del código.
- Lenguajes, frameworks, dependencias, servicios, APIs, integraciones y procesos batch.
- Módulos, funcionalidades, casos de uso y flujos críticos.
- Modelo de datos, almacenes, migraciones, integridad, retención y clasificación de datos.
- Usuarios, roles, permisos, volúmenes, perfiles de uso y necesidades.
- Infraestructura, redes, dominios, certificados, secretos (solo referencias; nunca valores), despliegue y ambientes.
- Operación: disponibilidad, incidentes, respaldos, recuperación, monitoreo, costos y proveedores.
- Documentación existente, pruebas, automatizaciones y responsables.

### Línea base obligatoria
Cada hallazgo debe tener identificador, descripción, fuente, fecha de observación, método, alcance, severidad, confianza, impacto y referencia de evidencia. Las ausencias de información deben registrarse como desconocidas, no como resultados negativos.

El diagnóstico no debe modificar código, datos ni infraestructura. B1 es de solo lectura, salvo autorización separada para acciones de descubrimiento que tengan efectos.

Salida: inventario versionado, mapa de contexto y dependencias, capacidades y flujos identificados, registro de evidencia, vacíos de información, riesgos iniciales y línea base de estado.

## B2 — Evaluación de estado y viabilidad

Evalúa, como mínimo:
- Calidad y mantenibilidad del código; deuda técnica.
- Arquitectura, acoplamiento, escalabilidad y obsolescencia.
- Seguridad: vulnerabilidades, exposición, identidad, secretos, permisos y superficie de ataque.
- Calidad, integridad, privacidad, propiedad y portabilidad de datos.
- Cobertura, fiabilidad y reproducibilidad de pruebas.
- Capacidad operativa, observabilidad, continuidad y recuperabilidad.
- Costos actuales y proyectados, licencias, infraestructura y dependencia de proveedores.
- Valor comercial, adopción, satisfacción y criticidad para usuarios.
- Viabilidad técnica, económica, legal, operativa y temporal de las opciones.

Los resultados deben distinguir mediciones de estimaciones y supuestos. Cada evaluación debe apuntar a la línea base B1 y a evidencia. Las vulnerabilidades críticas, riesgos de pérdida de datos o incumplimientos bloqueantes no se pueden neutralizar con una puntuación agregada.

Salida: matriz de salud, deuda técnica priorizada, registro de riesgos, evaluación de viabilidad, escenarios y asuntos no resueltos.

## B3 — Estrategia de intervención

El expediente debe comparar explícitamente las opciones pertinentes:
- CONTINUE: continuar sin cambios estructurales relevantes.
- RECOVER: recuperar un producto degradado o fuera de servicio.
- MODERNIZE: actualizar plataforma, arquitectura o componentes.
- IMPROVE: mejorar capacidades sin alterar el núcleo.
- TRANSFORM: cambiar sustancialmente producto, arquitectura o modelo operativo.
- REPLACE: sustituirlo por otra solución, con transición y conservación de datos necesarias.
- CLOSE: cerrar de forma ordenada, incluyendo obligaciones, datos y usuarios.

La recomendación debe justificar la opción elegida frente a alternativas, costo total, beneficios, riesgos, reversibilidad, impacto a usuarios, continuidad, dependencias y condiciones de salida. Puede proponerse una estrategia híbrida por componente, pero cada componente debe tener un destino inequívoco.

Salida: estrategia elegida, opciones descartadas y razones, alcance, restricciones, criterios de éxito y decisiones que requieren autoridad humana.

## B4 — Arquitectura y plan objetivo

Debe incluir:
- Arquitectura actual contrastada con B1 y arquitectura destino.
- Matriz de brechas, componentes afectados y trazabilidad a hallazgos.
- Requisitos funcionales y no funcionales, seguridad y privacidad.
- Estrategia de datos: compatibilidad, migración, reconciliación, respaldo y rollback.
- Integraciones, contratos de API y dependencias.
- Descomposición del trabajo, hitos, responsables y estimaciones.
- Plan de pruebas y criterios de aceptación medibles.
- Plan de transición, despliegue progresivo, observabilidad y reversión.
- Recursos, presupuesto estimado y riesgos residuales.

Salida: arquitectura objetivo y plan autorizado para ejecución. La aprobación del plan no equivale a autorización de gasto ni despliegue externo.

## B5 — Ejecución controlada

Todo cambio debe registrarse como una unidad de cambio vinculada a hallazgos B1/B2, objetivo B3, componente y requisito B4. Cada unidad incluye:
- Identificador y descripción del cambio.
- Responsable/agente y herramienta de ejecución.
- Archivos, servicios, datos o infraestructura afectados.
- Versión base y versión resultante.
- Pruebas ejecutadas y resultados con referencias de evidencia.
- Riesgo, impacto, respaldo y estrategia de reversión.
- Estado de revisión y aprobación correspondiente.

Las operaciones con efectos externos —producción, compras, contratación, envío de comunicaciones, publicación, cambios de DNS, migraciones destructivas o modificación de datos reales— requieren autorización explícita de SCC y, cuando corresponda, del propietario humano. Los agentes no pueden autorizar sus propios cambios ni aprobar su propia evidencia.

Ejecución parcial no se declara completada. Los cambios fallidos se registran y deben terminar en reversión verificada o aceptación explícita del riesgo.

## B6 — Validación y aceptación

La validación compara el resultado con la línea base y los criterios B4:
- Pruebas unitarias, integración, sistema, regresión y aceptación de usuario.
- Seguridad y cierre o aceptación explícita de hallazgos.
- Integridad y reconciliación de datos; conteos, invariantes y muestreos.
- Rendimiento, capacidad, disponibilidad y comportamiento bajo carga pertinente.
- Compatibilidad de interfaces y sistemas dependientes.
- Respaldo y recuperación, rollback y continuidad.
- Documentación, observabilidad, manuales y capacitación.
- Aceptación funcional del propietario del producto o delegado autorizado.

Un resultado sin prueba ejecutada y evidencia no se marca como aprobado. Las pruebas no aplicables requieren justificación y aceptación SCC. Los defectos críticos, datos no reconciliados o regresiones bloqueantes impiden la aceptación.

Salida: informe de validación, defectos residuales, riesgos aceptados, evidencias, decisión de aceptación o retorno controlado a B5. B6 debe identificar explícitamente todos los IDs de cambio registrados en B5 mediante `validated_change_ids`; no puede omitir cambios ni introducir cambios nuevos en la etapa de validación.

## B7 — Operación y evolución

Requiere un servicio operativo identificado, responsables, SLO/SLA, alertas, gestión de incidentes, soporte, mantenimiento, respaldos, recuperación, seguridad, costos e indicadores.

Debe registrar la versión aceptada, configuración de referencia, dependencias, runbooks, riesgos residuales, calendario de mantenimiento y backlog. Las mejoras mayores pueden iniciar un nuevo ciclo B1 manteniendo historial y trazabilidad, o derivar en una nueva iniciativa Ruta A si el resultado realmente es un producto nuevo.

## Controles transversales

- Trazabilidad: B1 -> B2 -> B3 -> B4 -> B5 -> B6 -> B7; cada etapa conserva el digest del expediente anterior.
- Evidencia: referencias por hallazgo, componente, cambio y criterio de aceptación. Las fechas de observación, creación y revisión deben incluir zona horaria explícita. Cada referencia de entregable debe resolver a un registro de evidencia único; las fuentes duplicadas se rechazan. B5 exige que las pruebas de cada cambio resuelvan a evidencia marcada como verificada. El digest no verifica la autenticidad del origen.
- Calidad del expediente: los entregables no pueden ser vacíos ni marcadores de posición como TBD/TODO; las etapas incompletas permanecen condicionales y no pueden aceptarse.
- No destrucción: no borrar ni sobrescribir repositorios, datos, respaldos o entornos productivos durante diagnóstico.
- Seguridad: secretos solo como identificadores/referencias; nunca incluir credenciales en expedientes o logs.
- Separación de funciones: agente ejecutor distinto del revisor; SCC autentica y autoriza revisores.
- Autoridad: CAYU ejecuta tareas dentro de permisos; SCC gobierna; el propietario humano conserva decisiones críticas.
- No autoaprobación: el autor/ejecutor de un entregable no puede emitir la aceptación SCC.
- Auditoría: decisiones, cambios, resultados, fallos, excepciones y aprobaciones deben persistirse en SCC.

## Estado de implementación y límites de integración

El contrato de expedientes/revisiones de Ruta B está implementado en
`packages/opc_agents/src/opc_agents/route_b.py`, con constructores,
verificadores y registro verificable de revisiones. La selección inicial de
Ruta B para un proyecto existente está en
`packages/opc_agents/src/opc_agents/project_intake.py`.

Esto **no** significa que todo el proceso B1–B7 esté automatizado:
- B1–B7 tienen contratos de expediente y revisión, no un conjunto completo
  de herramientas autónomas de diagnóstico, ejecución y operación.
- `LifecycleGovernanceService` verifica y persiste transiciones; no ejecuta
  los trabajos de cada etapa ni crea por sí mismo las asignaciones CAYU.
- La asignación inicial B1 es una propuesta de cobertura de solo lectura.
  No inicia agentes, concede permisos ni modifica activos existentes.
- La conexión autenticada de intake SCC, Agent Director/Prompt Director,
  tareas CAYU nativas y lectura de entregables por Project Director/QCID
  requiere integración y pruebas E2E específicas.
- Ruta B mantiene contratos y persistencia separados de Ruta A.

La matriz de recepción y responsabilidades se mantiene en el documento
canónico `docs/PROJECT_INTAKE_AND_AGENT_ROUTING.md`.

## Additional verifier invariants

- Change execution records are permitted only in B5; B1 remains read-only and B2–B4/B6–B7 cannot smuggle execution records into their dossiers.
- The dossier verifier independently checks the exact change-record schema, non-empty identifiers and rollback reference, unique change IDs, list-valued affected assets/test references, and a real boolean `external_effect`.
- B6 requires explicit acceptance criteria. Its builder binds the complete `validated_change_ids` set to the immediately preceding B5 dossier; the standalone dossier verifier can validate structure and digest, but cannot independently prove predecessor-set equality without loading that predecessor.
- B5 test-evidence references must resolve to records marked `VERIFIED`; a digest alone does not establish that the underlying test actually ran.
