# Arquitectura canónica SCC → CAYU → Capacidades

**Estado:** Decisión arquitectónica aceptada; integración técnica progresiva.  
**Versión operativa fijada por `cayu-app/pyproject.toml`:** CAYU 0.37.0

## 1. Modelo

La arquitectura del ecosistema tiene tres niveles:

1. **SCC — Gobierno.** Mantiene identidad, contexto de proyecto, políticas, autorizaciones, límites, aprobaciones de negocio, auditoría y aceptación.
2. **CAYU — Motor operativo.** Recibe el trabajo autorizado, interpreta la tarea, selecciona las capacidades necesarias, decide su combinación, coordina su ejecución, gestiona el ciclo operativo y verifica los resultados.
3. **Paquete de capacidades — Ejecución especializada.** Contiene proveedores de modelos, runtimes de inferencia, entornos de desarrollo, agentes, frameworks, herramientas y servicios externos.

CAYU es quien elige qué capacidad usar. Las capacidades no se convierten en motores operativos independientes ni adquieren autoridad de gobierno.

## 2. Rutas de capacidades

Las rutas son combinables, no excluyentes:

| Ruta | Capacidad | Responsabilidad |
|---|---|---|
| A | IK_llama.cpp | Inferencia local de modelos, normalmente sobre GPU. |
| B | OpenCode | Desarrollo, coding, edición de código, terminal, MCP, plugins y herramientas de desarrollo. |
| C | Agentes y frameworks | Capacidades especializadas, skills y delegación a agentes. |
| D | Otros proveedores e integraciones | Modelos/API externos, servicios y herramientas adicionales. |

Ejemplos de composición:
- CAYU → IK_llama.cpp → GPU.
- CAYU → OpenCode → IK_llama.cpp.
- CAYU → agente especializado → IK_llama.cpp.
- CAYU → agente especializado → OpenCode.
- CAYU → proveedor externo o servicio.
- CAYU → OpenCode → agente especializado.

La ruta concreta depende de la tarea, capacidades registradas, disponibilidad, coste, latencia, restricciones técnicas y autorización.

## 3. Gobierno y límites de autoridad

- Toda operación conserva el contexto y las restricciones de SCC.
- CAYU puede seleccionar y coordinar capacidades, pero no ampliar permisos ni convertir una instalación en autorización.
- Un agente, proveedor, framework, plugin, MCP o herramienta no puede saltarse SCC.
- Los efectos externos, productivos, financieros o destructivos requieren la autorización que corresponda.
- Los registros de SCC conservan la evidencia de gobierno; CAYU conserva el estado operativo y la evidencia de ejecución.
- No se permite acceso directo de integraciones a bases de datos internas o módulos privados de CAYU.

## 4. Contratos comunes requeridos

La integración debe converger en contratos comunes para:
- catálogo/registro de capacidades y sus versiones;
- declaración de funciones, modelos, herramientas y requisitos;
- disponibilidad y comprobación de salud;
- selección y composición de capacidades por CAYU;
- identidad, permisos y restricciones derivadas de SCC;
- límites de recursos, timeouts, cancelación y recuperación;
- trazabilidad, correlación, idempotencia y recibos;
- evidencias de ejecución y resultado.

El registro describe capacidades; no concede permisos. La selección de CAYU debe validar disponibilidad y restricciones antes de despachar.

## 5. Estado de implementación y límites de esta versión

La arquitectura anterior es la decisión canónica. La dependencia fijada actualmente por `cayu-app/pyproject.toml` es CAYU 0.37.0. Las referencias a CAYU 0.28.0 en documentos anteriores son históricas y no representan la versión operativa actual. Esto no implica que las cuatro rutas estén ya integradas de extremo a extremo.

En el código actual existe una configuración de proveedor de modelo por proceso de aplicación. La ruta IK_llama.cpp puede exponerse mediante su API compatible con OpenAI usando el adaptador genérico de chat completions. Eso habilita una conexión de inferencia local configurada explícitamente, pero no demuestra todavía selección dinámica entre varias rutas en una misma operación.

OpenCode, agentes/frameworks y proveedores externos deben integrarse como capacidades mediante interfaces verificadas de CAYU 0.37.0. No se deben introducir un segundo motor de tareas, un segundo sistema de gobierno ni un router paralelo que compita con CAYU.

## 6. Principios de evolución

1. CAYU selecciona; las capacidades ejecutan.
2. SCC gobierna; CAYU no sustituye la autoridad de SCC.
3. Una capacidad puede combinarse con otra cuando la tarea lo requiera.
4. IK_llama.cpp es una ruta de inferencia local, no el único proveedor.
5. OpenCode es una capacidad de desarrollo, no un intermediario obligatorio para toda inferencia.
6. Agentes y frameworks son capacidades subordinadas, no autoridades independientes.
7. Se reutilizan interfaces públicas y mecanismos nativos de CAYU 0.37.0.
8. No se declara una ruta operativa sin pruebas y evidencia de extremo a extremo.
9. La activación en el servidor se realiza después de revisar la configuración real del host; no se sobrescriben procesos, modelos, puertos ni ajustes GPU por inferencia.
