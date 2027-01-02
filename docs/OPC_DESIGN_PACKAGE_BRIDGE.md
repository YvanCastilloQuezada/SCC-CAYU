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

El endpoint existente obtiene `owner_id` del principal de workload verificado por SCC cuando la solicitud incluye `X-SCC-Workload-Token`; el payload del agente no puede suplantar al autor ni proporcionar una identidad de gobierno. Para esta frontera se usa el permiso específico `design:submit`, no `design:manage`. El principal de workload solo puede crear `REQUIREMENTS_SPECIFICATION` en estado `DRAFT`. El permiso humano `design:manage` y las operaciones de revisión, Snapshot, autorización y aceptación permanecen separados.

La prueba del coordinador verifica que el bundle publicado contiene ese cuerpo, que el digest coincide y que el estado de verificación sigue siendo `PLANNED_NOT_EXECUTED`.


## Idempotencia en la frontera de persistencia SCC

Se endureció el `DesignStandardStore` existente para que el reintento exacto de un artefacto no cree una versión duplicada:

- La identidad de repetición se determina por proyecto, tipo de artefacto y digest del contenido canónico.
- La operación usa `BEGIN IMMEDIATE` en SQLite para serializar la comprobación y la inserción frente a reintentos concurrentes.
- Si contenido y referencias de evidencia coinciden, devuelve el `artifact_id` ya persistido.
- Si el contenido coincide pero cambian las referencias de evidencia, devuelve conflicto; no altera silenciosamente la trazabilidad.
- Si cambia el contenido (incluido el digest del bundle fuente), crea una nueva versión append-only.

Esto protege la persistencia ante reintentos idénticos. La conexión HTTP se describe en la sección posterior de consumidor autenticado; la escritura de un artefacto de especificación por CAYU usa `design:submit` y no hereda permisos de revisión o aprobación.

Se añadió una prueba de store para replay idéntico, conflicto de evidencia y nueva versión por contenido modificado. La prueba aún requiere ejecución; no se declara PASS en este commit.


## Consumidor autenticado OPC/CAYU → SCC

Se añadió a `SCCDispatchClient` el método asíncrono `record_design_artifact()`. Reutiliza el transporte HTTP y la configuración de identidad ya existentes (`SCC_API_BASE_URL`, `SCC_API_BEARER_TOKEN` y las variables `SCC_WORKLOAD_*`); para `POST /v1/design/artifacts` emite un token HMAC de un solo uso en `X-SCC-Workload-Token`. SCC sigue resolviendo el principal y sus permisos en el servidor. El payload no puede declarar ni elegir su propio `owner_id`.

`execute_specification_plan()` acepta ahora un `scc_design_client` opcional. Cuando se inyecta, después de publicar y verificar el bundle en el ArtifactStore de CAYU, envía exactamente `scc_design_artifact_request` a SCC y exige un `artifact_id` en la respuesta. El recibo de coordinación distingue explícitamente `scc_design_artifact_persisted` y `scc_design_artifact_id`. Si no se inyecta el cliente, no se intenta escribir en SCC y esos campos indican que no hubo persistencia.

Se añadió una prueba del handoff que comprueba el payload exacto y el identificador devuelto. Esta prueba usa un cliente simulado; **no demuestra conectividad HTTP real, validez de credenciales del deployment ni readback SCC**. La inyección del cliente en el punto de composición/ejecución de la aplicación y la validación con el principal de workload configurado siguen pendientes. Se añadieron además pruebas del transporte de `record_design_artifact()` que inspeccionan URL, método, Bearer, token HMAC, payload exacto y rechazo de `owner_id`/campos extra. Estas pruebas están pendientes de ejecución CI; no prueban un servidor SCC real ni el readback del DesignStandardStore.


## Cierre de la frontera de identidad OPC → SCC — 2026-12-28

Se conectó el transporte workload existente a los endpoints Design Package existentes, sin añadir endpoint ni almacén:
- `POST /v1/design/artifacts`: cuando llega `X-SCC-Workload-Token`, SCC usa `workload_principal_resolver`, comprueba el binding activo en Motor Registry y exige `design:submit`. Solo acepta el contrato exacto de cuatro campos y el tipo `REQUIREMENTS_SPECIFICATION`; fuerza `DRAFT` y deriva `owner_id` del principal verificado.
- `GET /v1/design/artifacts/{artifact_id}`: acepta workload autenticado con `design:read` y binding activo; conserva también el acceso de lectura mediante principal humano confiable cuando no se presenta token de workload.
- Las rutas humanas de revisión, baseline, Snapshot, autorización, verificación y aceptación siguen usando `principal_resolver`. El workload no obtiene autoridad humana.

La respuesta de escritura se complementa con readback remoto a través de `SCCDispatchClient.get_design_artifact()`; el servicio compara ID, proyecto, tipo, digest del contenido, referencias de evidencia y estado DRAFT con el recibo del coordinador. Los tests de API verifican permisos separados, binding, payload cerrado y rechazo de elevación a APPROVED. La prueba HTTP multiproceso con el cliente real y SQLite canónica queda como gate de integración siguiente; no se declara validada por pruebas unitarias aisladas.
