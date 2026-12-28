# OPC Agents → SCC Design Package: integración de especificaciones

**Estado:** adaptador implementado; integración de escritura y aceptación pendiente.  
**Autoridad:** SCC conserva la propiedad del Design Package, revisiones, controles, baseline, Snapshot y autorización.  
**Runtime:** no se introduce un motor ni almacenamiento nuevo.

## Qué se implementó

`packages/opc_agents/src/opc_agents/design_package_bridge.py` incorpora un adaptador puro que transforma un `SpecificationBundle`, su `SpecificationAnalysis` y sus casos de verificación planificados en el payload exacto de `DesignStandardStore.record_artifact()` para el artefacto existente `REQUIREMENTS_SPECIFICATION`.

El adaptador:
- verifica el digest y los metadatos del bundle;
- vuelve a calcular el análisis y exige que corresponda al bundle exacto;
- rechaza análisis `BLOCKED`, pero conserva los hallazgos `REVIEW_REQUIRED` para revisión;
- valida identidad proyecto/solicitud/ruta y digest de contribución en cada caso;
- exige cobertura uno-a-uno de cada criterio de aceptación;
- conserva referencias de evidencia declaradas por los especialistas;
- marca los casos como `PLANNED_NOT_EXECUTED`, sin afirmar ejecución ni cobertura real.

## Límite deliberado

El adaptador **no escribe** en SQLite, no invoca la API SCC, no crea una fase 5, no revisa ni aprueba artefactos, no congela baseline y no autoriza ejecución. Es una frontera de transformación comprobable; no una segunda autoridad.

La fase 5 del Design Standard requiere además alcance consolidado, métricas de éxito, elementos fuera de alcance, priorización y trazabilidad. Esos datos no se sintetizan automáticamente a partir de requisitos de especialistas cuando la fuente no los declara. La fase debe ser completada y registrada por el flujo de definición/gobierno SCC con evidencia válida.

## Pruebas añadidas

`packages/opc_agents/tests/test_design_package_bridge.py` cubre la creación de payload, identidad de bundle/análisis, integridad de casos, rechazo de digest adulterado y bloqueo ante ciclos. Las pruebas están añadidas al repositorio, pero no se declara que hayan pasado: requieren ejecución en CI o entorno de pruebas.

## Siguiente integración

1. Conectar el payload al punto existente que registra artefactos SCC, reutilizando el `DesignStandardStore` y su base SQLite canónica.
2. Mantener revisión independiente mediante `review_artifact`.
3. Completar la fase 5 solo con datos de definición explícitos y evidencias verificables.
4. Mapear otros artefactos (arquitectura, contratos de integración y estrategia de pruebas) únicamente cuando existan contribuciones tipadas y fuentes suficientes; no clasificar automáticamente toda contribución como esos artefactos.
5. Ejecutar tests de paquete y CI en el HEAD exacto antes de declarar validación.

## Trazabilidad

`SpecificationBundle.digest_sha256` identifica el conjunto consolidado. El análisis contiene el mismo digest; los casos conservan el digest de su contribución. El artefacto resultante conserva el digest de bundle, análisis, contribuciones, casos y referencias de evidencia. La revisión SCC sigue siendo independiente del autor del artefacto.

## Conexión con el flujo nativo CAYU

El coordinador existente `cayu-app/operations/specification_coordinator.py` ahora construye el cuerpo `scc_design_artifact_request` y lo incorpora **dentro del mismo bundle** que ya publica y verifica en el ArtifactStore CAYU. No se crea un segundo artefacto ni otro almacén.

El cuerpo tiene exactamente los campos aceptados por el endpoint existente `POST /v1/design/artifacts`:
- `project_id`
- `artifact_type`
- `content`
- `evidence_refs`

El endpoint existente obtiene `owner_id` de la identidad principal autenticada por SCC; el payload del agente no puede suplantar al autor ni proporcionar una identidad de gobierno. La escritura efectiva sigue requiriendo el permiso `design:manage`. El adaptador no realiza esa llamada ni posee credenciales SCC: entrega una solicitud trazable dentro del artefacto durable para que la capa de integración autenticada la presente al endpoint.

La prueba del coordinador verifica que el bundle publicado contiene ese cuerpo, que el digest coincide y que el estado de verificación sigue siendo `PLANNED_NOT_EXECUTED`.


## Idempotencia en la frontera de persistencia SCC

Se endureció el `DesignStandardStore` existente para que el reintento exacto de un artefacto no cree una versión duplicada:

- La identidad de repetición se determina por proyecto, tipo de artefacto y digest del contenido canónico.
- La operación usa `BEGIN IMMEDIATE` en SQLite para serializar la comprobación y la inserción frente a reintentos concurrentes.
- Si contenido y referencias de evidencia coinciden, devuelve el `artifact_id` ya persistido.
- Si el contenido coincide pero cambian las referencias de evidencia, devuelve conflicto; no altera silenciosamente la trazabilidad.
- Si cambia el contenido (incluido el digest del bundle fuente), crea una nueva versión append-only.

Esto protege la persistencia ante reintentos idénticos, pero **no implementa todavía el consumidor HTTP de CAYU ni ejecuta el POST**. La llamada debe seguir entrando por SCC con un principal autenticado y permiso `design:manage`. La siguiente pieza es conectar ese cliente autenticado ya configurado en el deployment, no añadir credenciales ni identidad al payload de CAYU.

Se añadió una prueba de store para replay idéntico, conflicto de evidencia y nueva versión por contenido modificado. La prueba aún requiere ejecución; no se declara PASS en este commit.


## Consumidor autenticado OPC/CAYU → SCC

Se añadió a `SCCDispatchClient` el método asíncrono `record_design_artifact()`. Reutiliza el transporte HTTP y la configuración de identidad ya existentes (`SCC_API_BASE_URL`, `SCC_API_BEARER_TOKEN` y las variables `SCC_WORKLOAD_*`); para `POST /v1/design/artifacts` emite un token HMAC de un solo uso en `X-SCC-Workload-Token`. SCC sigue resolviendo el principal y sus permisos en el servidor. El payload no puede declarar ni elegir su propio `owner_id`.

`execute_specification_plan()` acepta ahora un `scc_design_client` opcional. Cuando se inyecta, después de publicar y verificar el bundle en el ArtifactStore de CAYU, envía exactamente `scc_design_artifact_request` a SCC y exige un `artifact_id` en la respuesta. El recibo de coordinación distingue explícitamente `scc_design_artifact_persisted` y `scc_design_artifact_id`. Si no se inyecta el cliente, no se intenta escribir en SCC y esos campos indican que no hubo persistencia.

Se añadió una prueba del handoff que comprueba el payload exacto y el identificador devuelto. Esta prueba usa un cliente simulado; **no demuestra conectividad HTTP real, validez de credenciales del deployment ni readback SCC**. La inyección del cliente en el punto de composición/ejecución de la aplicación y la validación con el principal de workload configurado siguen pendientes. Se añadieron además pruebas del transporte de `record_design_artifact()` que inspeccionan URL, método, Bearer, token HMAC, payload exacto y rechazo de `owner_id`/campos extra. Estas pruebas están pendientes de ejecución CI; no prueban un servidor SCC real ni el readback del DesignStandardStore.
