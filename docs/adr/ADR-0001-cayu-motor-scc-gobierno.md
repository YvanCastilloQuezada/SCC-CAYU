# ADR-0001 — CAYU es el motor operativo; SCC es el gobierno

- **Estado:** Aceptado
- **Fecha:** 2026-12-17; arquitectura de capacidades aclarada el 2026-12-23
- **Versión operativa objetivo:** CAYU 0.28.0

## Decisión

La arquitectura canónica es **SCC → CAYU → Capacidades**.

### SCC — Gobierno
SCC conserva la autoridad sobre identidad, contexto y alcance de proyectos, políticas, permisos, autorizaciones, aprobaciones de negocio, límites, auditoría, aceptación y continuidad. Las capacidades no pueden ampliar ni eludir esa autoridad.

### CAYU 0.28.0 — Motor operativo único
CAYU interpreta las tareas autorizadas, selecciona las capacidades necesarias, decide si utiliza una o varias, coordina su ejecución, gestiona el ciclo operativo, verifica resultados y produce evidencia operativa. CAYU no delega la autoridad de selección a OpenCode ni a un framework externo.

### Paquete de capacidades
El paquete agrupa capacidades especializadas que CAYU puede seleccionar y combinar:

| Ruta | Capacidad | Uso |
|---|---|---|
| A | IK_llama.cpp | Inferencia local de modelos y GPU. |
| B | OpenCode | Coding, edición de código, terminal, MCP y herramientas de desarrollo. |
| C | Agentes y frameworks | Agentes especializados, skills y delegación. |
| D | Otros proveedores e integraciones | Modelos/APIs externos, servicios y herramientas. |

Las rutas no son motores independientes ni excluyentes. Ejemplos: CAYU → IK_llama.cpp; CAYU → OpenCode → IK_llama.cpp; CAYU → agente → OpenCode; CAYU → agente → proveedor externo.

### Límites de autoridad
- SCC gobierna todas las rutas y conserva las decisiones de negocio.
- CAYU selecciona y coordina; las capacidades ejecutan.
- La instalación o registro de una capacidad no le concede permisos.
- OpenCode no es intermediario obligatorio de toda inferencia.
- IK_llama.cpp no es el único backend.
- Ninguna capacidad puede convertirse en un motor operativo paralelo ni en una autoridad de gobierno.

## Desacoplamiento
CAYU puede continuar dentro de autorizaciones previamente emitidas y límites válidos si SCC no está disponible; no puede ampliar alcance ni iniciar una operación que requiera una autorización no verificable. SCC conserva sus registros y decisiones si CAYU está detenido. SCC no accede directamente a la base interna de CAYU: la integración se realiza mediante interfaces autenticadas y contratos estables.

## Consecuencias
- El Model Registry de modelos locales permanece en SCC como módulo de gobierno y descubrimiento. No sustituye el catálogo de modelos de CAYU.
- El catálogo de capacidades que utilice CAYU describe funciones, versiones, disponibilidad y requisitos; no concede autorización.
- CAYU selecciona capacidades mediante interfaces comunes, con trazabilidad y límites.
- Las rutas se habilitan progresivamente con pruebas específicas; esta ADR no afirma que las cuatro rutas ya estén operativas.
