# Ruta B — Intervención de producto existente

## Propósito y separación de rutas

Ruta B gobierna la intervención de un producto, plataforma o sistema que ya existe. No es una variante de la Ruta A: no vuelve a justificar la idea ni presupone la creación desde cero. La entrada es un producto identificado y su estado actual, que debe descubrirse mediante evidencia.

- Ruta A: crear un producto nuevo.
- Ruta B: diagnosticar, decidir e intervenir un producto existente.

Ambas rutas comparten el mismo principio de gobierno: SCC decide y acepta; CAYU ejecuta tareas bajo permisos y límites explícitos. Este contrato no incorpora un segundo motor de agentes ni ejecuta operaciones en repositorios.

## Secuencia obligatoria

| Etapa | Nombre | Resultado mínimo |
|---|---|---|
| B1 | Diagnóstico y descubrimiento | Línea base verificable del producto actual, inventarios y registro de evidencia. |
| B2 | Evaluación de estado y viabilidad | Diagnóstico de deuda, seguridad, calidad, costos, riesgos, valor y capacidad de recuperación. |
| B3 | Estrategia de intervención | Decisión explícita: CONTINUE, RECOVER, MODERNIZE, IMPROVE, TRANSFORM, REPLACE o CLOSE. |
| B4 | Arquitectura y plan objetivo | Estado destino, brechas, requisitos, migraciones, recursos, riesgos y criterios de aceptación. |
| B5 | Ejecución controlada | Paquetes de trabajo, cambios, migraciones, resultados, pruebas, despliegues y reversión documentados. |
| B6 | Validación y aceptación | Regresión, seguridad, integridad de datos, rendimiento, aceptación de usuario y preparación operativa. |
| B7 | Operación y evolución | Monitoreo, incidentes, mantenimiento, soporte, releases, métricas y evolución continua. |

## Gates y trazabilidad

1. B1 es la única entrada y no requiere un expediente predecesor.
2. B2–B7 exigen el expediente íntegro y la revisión SCC de la etapa inmediatamente anterior.
3. Cada entregable obligatorio tiene su propio mapa de referencias de evidencia.
4. Cada hito tiene responsable, fecha, criterios y evidencia.
5. Evidencia sin verificar, preguntas sin resolver o registro de evidencia vacío producen estado CONDITIONAL.
6. Sólo READY_FOR_SCC_REVIEW puede aceptarse.
7. Sólo ACCEPTED habilita la etapa siguiente; ACCEPTED_WITH_CONDITIONS no desbloquea la secuencia.
8. El proyecto, solicitud y producto deben coincidir a lo largo de toda la ruta.
9. La estrategia elegida en B3 queda fijada en los expedientes posteriores. Cambiarla requiere una nueva decisión gobernada en B3; no se permite cambiarla por un campo incidental en B4–B7.

## Estrategias posibles en B3

- CONTINUE: continuar el producto con cambios mínimos.
- RECOVER: recuperar un producto degradado, parcialmente inoperativo o con pérdida de control.
- MODERNIZE: modernizar tecnología, arquitectura, dependencias o plataforma.
- IMPROVE: mejorar capacidades, rendimiento, usabilidad, mantenibilidad o resultados.
- TRANSFORM: cambiar sustancialmente producto, arquitectura, modelo operativo o propuesta de valor.
- REPLACE: sustituir el producto por otra solución y gobernar transición y datos.
- CLOSE: cerrar ordenadamente, preservando datos, obligaciones, activos y trazabilidad.

CLOSE es una decisión terminal y no debe continuar hacia B4–B7 como si fuera una intervención activa. La implementación actual registra la estrategia, pero todavía requiere un gate terminal específico antes de considerarse completo el cierre.

## Límite ejecución vs. autorización

B5 registra evidencia de cambios y pruebas. No concede permisos de escritura, no hace merge, no despliega y no migra datos por sí mismo. Cada paquete de trabajo debe originarse como tarea CAYU con autorización SCC, identidad, alcance de repositorio, presupuesto, herramientas permitidas, límites de ejecución y condición de reversión. Acciones con impacto externo requieren aprobación explícita separada.

B6 no puede ser aceptada sólo porque los agentes reporten éxito: requiere referencias a resultados reproducibles, integridad de datos y aceptación de usuario. B7 requiere métricas operativas observadas, no sólo SLAs declarados.

## Límites criptográficos y de confianza

Los digests SHA-256 detectan cambios sólo cuando el digest esperado se conserva independientemente. No autentican al revisor, no prueban la fuente ni convierten el almacenamiento en inmutable. reviewer_ref es una referencia declarada; SCC debe autenticar y autorizar al actor, guardar expedientes y revisiones de forma durable y verificar las evidencias en sus sistemas de origen.

## Implementación

- Contratos: `packages/opc_agents/src/opc_agents/route_b.py`
- Pruebas: `packages/opc_agents/tests/test_route_b.py`
- Constructor: `build_route_b_dossier()`
- Revisión SCC: `record_route_b_review()`
- Verificación: `verify_route_b_dossier()`, `verify_route_b_review()`

Las pruebas están escritas pero todavía no se han ejecutado en el entorno objetivo. La ruta no está integrada con CAYU 0.28.0 runtime ni con una capa persistente SCC.
