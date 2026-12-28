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
