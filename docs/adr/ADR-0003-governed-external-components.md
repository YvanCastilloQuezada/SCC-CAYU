# ADR-0003: Integración gobernada de componentes externos

**Estado:** Propuesto para adopción  
**Fecha:** 2026-12-21  
**Ámbito:** SCC-CAYU y AGENT-COMPONENTS-LAB

## Contexto

El laboratorio AGENT-COMPONENTS-LAB centraliza herramientas y productos de agentes, memoria, evaluación, desarrollo y observabilidad. La presencia de estos productos en el laboratorio no les concede autoridad para ejecutar tareas ni implica que deban incorporarse al núcleo de CAYU.

El repositorio SCC-CAYU establece que CAYU 0.28.0 es el motor operativo y SCC es la capa de gobierno. Esta decisión preserva esa frontera y evita crear un segundo runtime.

## Decisión

Los productos externos se tratarán como capacidades subordinadas y reemplazables, integradas mediante interfaces explícitas. No se les otorgará autoridad de gobierno ni acceso implícito a datos, credenciales o recursos.

### Responsabilidades

- **SCC:** identidad de negocio/proyecto, políticas, autorizaciones, límites financieros, aprobaciones humanas, aceptación y auditoría de gobierno.
- **CAYU 0.28.0:** agentes, tareas, sesiones, workers, proveedores de modelos, herramientas, memoria y ejecución.
- **OpenCode:** mecanismos técnicos de extensión cuando sean necesarios: CLI, MCP, plugins, skills y adaptadores.
- **AGENT-COMPONENTS-LAB:** inventario, entornos, versiones, dependencias, configuración y evidencia de los productos centralizados.

### Reglas de incorporación

1. **Necesidad demostrada:** incorporar un producto solo si resuelve una capacidad requerida que no está cubierta adecuadamente por CAYU u otra capacidad ya adoptada.
2. **No duplicación:** no introducir un segundo orquestador, motor de tareas, almacén de memoria o sistema de políticas que compita con CAYU o SCC.
3. **Adaptador aislado:** preferir adaptadores con contratos versionados antes que modificar el núcleo de SCC o CAYU.
4. **Autoridad mínima:** cada adaptador recibe únicamente las credenciales, permisos, datos y recursos necesarios para su función.
5. **Gobierno en SCC:** toda operación con impacto de negocio, financiero, legal, productivo o externo queda sometida a las políticas y aprobaciones de SCC.
6. **Ejecución en CAYU:** las tareas y su ciclo de vida se gestionan mediante las interfaces públicas soportadas por CAYU; no se accede directamente a su base de datos ni a módulos privados.
7. **Evidencia verificable:** instalación, disponibilidad, operación e integración son estados separados. Cada transición requiere evidencia conservada.
8. **Reversibilidad:** una integración debe poder deshabilitarse o sustituirse sin comprometer el estado canónico de SCC ni el almacenamiento propio de CAYU.
9. **Seguridad por defecto:** credenciales fuera del repositorio; sin acceso implícito al host, socket Docker, claves SSH o repositorios completos.
10. **Compatibilidad explícita:** registrar versión, interfaz, propietario, límites, dependencias, procedimiento de actualización y recuperación.

## Ciclo de incorporación

1. Registrar producto, versión, repositorio y licencia.
2. Identificar la capacidad que aporta y comprobar solapamientos con CAYU, SCC y OpenCode.
3. Definir datos de entrada/salida, identidad, autorización, errores, timeouts e idempotencia.
4. Instalar en entorno aislado y fijar dependencias.
5. Evaluar seguridad y límites de acceso.
6. Validar operación e interoperabilidad en una fase autorizada.
7. Registrar evidencia, responsable técnico y procedimiento de reversión.
8. Aprobar su uso en producción mediante la autoridad correspondiente.

## Consecuencias

- El inventario de 24 productos no equivale a 24 integraciones aprobadas.
- Los productos pueden permanecer instalados sin estar habilitados para ejecución.
- CAYU conserva la autoridad operativa sobre el ciclo de tareas.
- SCC conserva la autoridad de gobierno y aceptación.
- Los adaptadores reducen acoplamiento y facilitan sustitución.
- Los productos duplicados o sin una necesidad demostrada no se integran por el mero hecho de estar disponibles.

## Fuera de alcance

Esta ADR no autoriza despliegues, cambios de configuración, acceso a datos de producción, ejecución de agentes externos ni modificaciones de repositorios de terceros. Tampoco declara aprobados individualmente los productos del inventario.
