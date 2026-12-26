# Ruta A — Etapas especializadas 5 a 10

Este documento describe contratos de entrega secuencial para la **Ruta A: creación de un producto nuevo**. Es una especificación especializada subordinada al mapa corporativo de doce fases A1–A12 de `00-SCC-CAYU-REFINAL.md`, secciones 6.2 y 22. No constituye una segunda ruta ni sustituye las fases de discovery, prefactibilidad, factibilidad, decisión de inversión, autorización o aceptación.

## Correspondencia con las doce fases canónicas

| Etapa especializada de este documento | Correspondencia canónica | Regla de interpretación |
|---|---|---|
| Etapa 5 — Plan de negocio | Insumos de A2–A4 y decisión A5 | El plan aporta evidencia comercial/financiera a prefactibilidad y factibilidad. No equivale por sí solo a la decisión de inversión SCC de A5. |
| Etapa 6 — Desarrollo | A6–A10 | Agrupa definición/requisitos, UX/UI/arquitectura, seguridad/integración/pruebas, revisión formal y baseline. No habilita ejecución antes de A11. |
| Etapa 7 — Ejecución e implementación | A11 | Solo se ejecuta contra Snapshot/digest y autorización SCC exactos, mediante CAYU dentro del alcance autorizado. |
| Etapa 8 — Lanzamiento y comercialización | A12, después de aceptación | El lanzamiento externo requiere aceptación y autorización explícita; no se infiere de completar la implementación. |
| Etapa 9 — Operación y mantenimiento | A12 | La operación comienza con ownership, controles y criterios de aceptación; SLA declarados no demuestran desempeño. |
| Etapa 10 — Optimización y evolución | A12 y eventual nuevo ciclo | La mejora continua conserva trazabilidad. Una iniciativa mayor abre un ciclo gobernado nuevo sin sobrescribir el historial. |

Las etapas 5–10 son agrupaciones de trabajo especializadas, no una renumeración de A5–A10. En caso de aparente discrepancia prevalece la secuencia A1–A12 del documento rector; los controles específicos de este documento se conservan y se aplican dentro de la fase canónica correspondiente.

## Regla común de gobierno

Cada etapa requiere el expediente íntegro y la revisión SCC de la etapa inmediatamente anterior. El constructor valida el digest, el proyecto, la solicitud, el número de etapa y la decisión. La decisión de entrada debe ser exactamente `ACCEPTED`; una aceptación condicionada no habilita la siguiente etapa. Cada entregable obligatorio debe tener su propia referencia de evidencia; además, cada hito debe incluir al menos una referencia de evidencia.

Cada expediente contiene:
- Entregables obligatorios específicos de la etapa.
- Hitos con responsable, fecha, criterios de aceptación y referencias de evidencia.
- Riesgos, dependencias y criterios de aceptación de la etapa.
- Preguntas pendientes y referencias de evidencia.
- Digest SHA-256, decisión humana requerida y bloqueos de autorización.

Cada hito debe incluir al menos una referencia de evidencia; un hito sin evidencia invalida el expediente. Las marcas temporales de expedientes y revisiones deben incluir zona horaria explícita. Las referencias de cada entregable y de cada hito deben resolverse dentro del registro de evidencia de la etapa; una referencia declarada pero ausente bloquea la construcción del expediente. Los entregables vacíos, triviales o marcadores como TBD/TODO se rechazan. La falta de evidencia a nivel de etapa o la existencia de preguntas sin resolver produce `CONDITIONAL`. Solo `READY_FOR_SCC_REVIEW` puede recibir una decisión de aceptación, y únicamente `ACCEPTED` habilita la etapa siguiente. `ACCEPTED_WITH_CONDITIONS` no desbloquea la secuencia. La aceptación SCC debe quedar ligada al digest exacto.

**Límites de seguridad:** `reviewer_ref` es una referencia declarada, no una identidad autenticada. SCC debe autenticar y autorizar al revisor, almacenar de forma durable el expediente y la revisión, y conservar la evidencia. Los digests no son firmas digitales ni almacenamiento inmutable. Ninguna etapa autoriza fondos, contratos, compras, despliegues, publicación ni acciones externas.

## Etapa 5 — Plan de negocio

Define cómo el producto crea, entrega y captura valor y cómo será financiado y comercializado.

Entregables obligatorios:
- Estrategia de mercado y segmentos de clientes.
- Propuesta de valor.
- Modelo de ingresos y estrategia de precios.
- Estructura de costos.
- Proyección financiera.
- Requerimientos de inversión y estrategia de financiación.
- Estrategia de salida al mercado.
- Modelo operativo.

El contrato exige contenido explícito para cada entregable, hitos, criterios de aceptación, riesgos, dependencias y evidencia. No calcula VAN, TIR, punto de equilibrio ni valida automáticamente supuestos financieros.

## Etapa 6 — Desarrollo

Convierte el plan y el anteproyecto aprobados en un producto implementado y verificable.

Entregables obligatorios:
- Línea base de requisitos y arquitectura.
- Alcance de implementación.
- Código fuente y configuración.
- Resultados de integración.
- Aseguramiento de calidad.
- Seguridad y privacidad.
- Documentación técnica.
- Candidato de versión.

El contrato registra los resultados y sus referencias. Cada hito requiere evidencia referenciada y cada entregable debe describirse explícitamente. No ejecuta compilaciones, pruebas, análisis de seguridad ni inspecciones del repositorio; estos deben ser ejecutados por CAYU y verificados por los controles de SCC.

## Etapa 7 — Ejecución e implementación

Prepara y realiza la transición controlada desde el producto desarrollado al entorno de destino.

Entregables obligatorios:
- Plan de despliegue.
- Preparación de infraestructura.
- Configuración.
- Migración de datos.
- Integración y corte (cutover).
- Capacitación.
- Reversión y continuidad.
- Preparación operativa.

El contrato no despliega ni migra datos. Toda ejecución requiere autorización externa explícita, controles de acceso, plan de reversión y evidencia verificable.

## Etapa 8 — Lanzamiento y comercialización

Autoriza la preparación de la salida al mercado y la incorporación de clientes, después de la aceptación de implementación.

Entregables obligatorios:
- Posicionamiento.
- Oferta comercial.
- Canales de venta.
- Campañas de marketing.
- Habilitación comercial.
- Incorporación de clientes.
- Soporte de lanzamiento.
- Métricas de lanzamiento.

El contrato no publica campañas, procesa ventas, crea cuentas ni compromete al negocio. SCC debe gobernar las autorizaciones y CAYU ejecutar tareas permitidas.

## Etapa 9 — Operación y mantenimiento

Establece las capacidades para prestar el servicio, mantenerlo seguro y sostener su continuidad.

Entregables obligatorios:
- Niveles de servicio.
- Monitoreo y alertas.
- Gestión de incidentes.
- Soporte al cliente.
- Mantenimiento preventivo.
- Copias de seguridad y recuperación.
- Operaciones de seguridad.
- Continuidad del negocio.
- Indicadores operativos.

Los objetivos de servicio deben medirse con datos operativos reales. Declarar un SLA o una métrica no demuestra su cumplimiento.

## Etapa 10 — Optimización y evolución

Gestiona la mejora continua, la priorización de inversiones y la evolución o eventual retiro del producto.

Entregables obligatorios:
- Revisión de rendimiento.
- Retroalimentación de clientes.
- Hoja de ruta.
- Backlog de optimización.
- Plan de deuda técnica.
- Portafolio de innovación.
- Prioridades de inversión.
- Criterios de retiro o reemplazo.

La etapa 10 no es un cierre automático: establece el ciclo de revisión y evolución del producto. Una nueva iniciativa mayor puede abrir un nuevo ciclo de gobierno, sin perder el historial de decisiones y versiones.

## API del contrato

Módulo: `packages/opc_agents/src/opc_agents/delivery_lifecycle.py`

- `StageDeliveryInput`
- `DeliveryMilestone`
- `build_stage_delivery_dossier()`
- `verify_stage_delivery_dossier()`
- `record_stage_delivery_review()`
- `verify_stage_delivery_review()`
- Atajos: `build_stage5_business_plan()` hasta `build_stage10_evolution()`

Pruebas: `packages/opc_agents/tests/test_delivery_lifecycle.py`

Ejecutar desde `packages/opc_agents`:

    PYTHONPATH=src python -m pytest -q

**Estado de validación:** las pruebas se han añadido al repositorio, pero no se han ejecutado en el entorno Python 3.14.4. No declarar estas etapas validadas hasta ejecutar la suite y revisar sus resultados.
