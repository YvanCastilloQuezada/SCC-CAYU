# ADR-0003: Integración gobernada de capacidades externas

**Estado:** Aceptado  
**Fecha:** 2026-12-23  
**Ámbito:** SCC-CAYU y AGENT-COMPONENTS-LAB

## Contexto

El ecosistema adopta una arquitectura de tres niveles: SCC como gobierno, CAYU 0.28.0 como único motor operativo y un paquete de capacidades subordinadas. El inventario de componentes no concede autoridad ni implica integración automática.

## Decisión

CAYU selecciona, combina y coordina las capacidades necesarias para cada tarea autorizada. Las capacidades son reemplazables y no compiten con CAYU como motor operativo ni con SCC como autoridad de gobierno.

### Responsabilidades

- **SCC:** identidad, contexto de proyecto, políticas, autorizaciones, límites, aprobaciones de negocio, auditoría y aceptación.
- **CAYU 0.28.0:** interpretación de tareas, selección y composición de capacidades, coordinación, ciclo operativo, ejecución y verificación.
- **Paquete de capacidades:** proveedores/modelos, IK_llama.cpp, OpenCode, agentes, frameworks, skills, MCP, herramientas y servicios externos.
- **AGENT-COMPONENTS-LAB:** inventario, entornos, versiones, dependencias, configuración y evidencia de los componentes.
- **SCC-CAYU Cockpit:** interfaz de operación; no altera la separación de autoridad.

### Rutas de capacidades

A. IK_llama.cpp para inferencia local.  
B. OpenCode para coding, edición, terminal, MCP y herramientas de desarrollo.  
C. Agentes y frameworks especializados.  
D. Otros proveedores, APIs, servicios e integraciones externas.

Las rutas pueden combinarse en una misma operación. OpenCode no es obligatorio para inferencia y IK_llama.cpp no es el único backend.

## Reglas de incorporación

1. CAYU es el único selector y coordinador operativo.
2. SCC determina la autoridad y las restricciones; una capacidad no puede ampliarlas.
3. Incorporar una capacidad solo con necesidad, contrato y evidencia.
4. Reutilizar interfaces públicas y mecanismos nativos de CAYU 0.28.0.
5. No crear un segundo motor de tareas, memoria, políticas o gobierno.
6. No conceder permisos por mera instalación o registro.
7. Cada capacidad declara funciones, versión, dependencias, requisitos, disponibilidad, límites y propietario.
8. Aplicar mínimo privilegio, aislamiento, timeouts, cancelación e idempotencia.
9. Mantener trazabilidad y correlación entre SCC, CAYU y la capacidad utilizada.
10. Poder deshabilitar o sustituir una capacidad sin corromper el estado de SCC o CAYU.

## Ciclo de incorporación

1. Registrar componente, versión, origen y licencia.
2. Identificar la capacidad aportada y solapamientos.
3. Definir interfaz, identidad, autorización, entradas/salidas y errores.
4. Instalar en entorno aislado.
5. Verificar seguridad y límites.
6. Registrar en el catálogo de capacidades de CAYU cuando exista integración real.
7. Probar disponibilidad, operación, interoperabilidad y recuperación.
8. Autorizar el uso productivo y conservar evidencia.

## Consecuencias

- Los productos instalados no son automáticamente capacidades integradas.
- El registro no concede autorización.
- CAYU decide qué capacidad usar y puede combinar varias.
- SCC mantiene la autoridad de gobierno en todas las rutas.
- No se mantienen motores ni routers paralelos.
- Las rutas sin pruebas de extremo a extremo permanecen identificadas como no validadas.

## Fuera de alcance

Esta ADR no autoriza cambios en el servidor, arranque/parada de servicios, sustitución de modelos, cambios de GPU, ni ejecución productiva de agentes externos. Esas acciones requieren reconciliación de la configuración del host y validación específica.
