# Metodología de evaluación técnica

## 1. Objetivo

Determinar qué capacidad real aporta cada producto, su madurez, coste operativo, límites, riesgos, solapamientos y viabilidad de integración en SCC-CAYU. La evaluación no busca acumular herramientas: busca identificar capacidades útiles, no redundantes y gobernables.

## 2. Fases

1. **Identidad y procedencia:** nombre, proyecto upstream, URL, licencia, versión, commit, rama, mantenedor y fecha de captura.
2. **Localización:** ruta local, repositorio Git, remotos, estado del árbol de trabajo, submódulos y relación con otras copias.
3. **Inspección estática:** README, documentación, estructura, APIs públicas, módulos, tests, configuración, dependencias y modelos de ejecución.
4. **Mapa de capacidades:** capacidades declaradas frente a implementadas, probadas y observadas en operación.
5. **Arquitectura:** componentes internos, flujo de datos, persistencia, interfaces, extensiones, permisos y puntos de fallo.
6. **Seguridad y privacidad:** secretos, permisos, ejecución de código, red, aislamiento, cadena de suministro, telemetría y tratamiento de datos.
7. **Solapamiento:** comparación con capacidades nativas de CAYU 0.28.0, gobierno de SCC y extensiones existentes de OpenCode.
8. **Evaluación funcional autorizada:** pruebas aisladas, reproducibles y acotadas; nunca se deducen a partir de documentación.
9. **Decisión:** conservar, adaptar, integrar mediante adaptador, mantener en laboratorio, investigar más o descartar.
10. **Evidencia y revisión:** guardar comandos, versiones, resultados, logs saneados y límites de validez.

## 3. Estados de evidencia

| Estado | Significado |
|---|---|
| DECLARADO | La documentación afirma la capacidad. |
| IMPLEMENTADO | El código contiene una implementación identificable. |
| PROBADO | Una prueba verificable cubre la capacidad y su resultado está registrado. |
| OPERATIVO | La capacidad se ejecutó realmente en un entorno identificado. |
| NO_VERIFICADO | La evidencia disponible no permite concluir. |
| NO_ENCONTRADO | Se buscó en el alcance documentado y no se encontró; no prueba ausencia absoluta. |

No se debe elevar un estado sin evidencia. Una prueba unitaria no demuestra por sí sola operación en producción. La existencia de un endpoint no demuestra que el flujo completo funcione.

## 4. Reglas de evidencia

Cada afirmación material debe registrar:

- archivo y ruta dentro del repositorio;
- símbolo, función, clase, endpoint o configuración;
- líneas o fragmento identificable;
- clase de evidencia;
- fecha y versión/commit inspeccionado;
- nivel de confianza;
- limitaciones y explicaciones alternativas.

Separar hechos observados, afirmaciones del upstream, inferencias y recomendaciones. Nunca atribuir al producto una función no observada.

## 5. Artefactos obligatorios por componente

Cada componente tendrá una carpeta `components/<categoria>/<slug>/evaluation/` y estos entregables:

1. `component_identity.json`
2. `technical_analysis.md`
3. `capabilities.json`
4. `dependencies.json`
5. `integration_opportunities.md`
6. `limitations.md`
7. `evidence.json`
8. `evaluation.json`

Además, conservar metadatos de origen: URL, commit, rama, licencia, fecha de inspección y huella del contenido cuando proceda.

## 6. Categorías de decisión

- `UTILIZABLE`
- `UTILIZABLE_CON_ADAPTACIONES`
- `INVESTIGACION_ADICIONAL`
- `NO_RECOMENDADO`
- `NO_DETERMINABLE`

La decisión debe explicar valor incremental, solapamientos, coste de mantenimiento, riesgos, reversibilidad y evidencia faltante.

## 7. Política de ejecución

Durante inventario e inspección estática no se permite, sin autorización expresa:

- instalar o actualizar dependencias;
- iniciar servicios, contenedores o agentes;
- ejecutar herramientas externas con efectos secundarios;
- migrar o modificar bases de datos;
- modificar código upstream;
- enviar datos a servicios externos;
- borrar, mover o sobrescribir repositorios;
- ejecutar pruebas funcionales o benchmarks.

Las pruebas posteriores se harán en entornos aislados, con datos no sensibles, límites de recursos y plan de reversión.

## 8. Criterio de integración SCC-CAYU

1. Verificar primero si CAYU 0.28.0 ya ofrece la capacidad.
2. Si no existe, evaluar si una extensión/adaptador aislado la aporta sin duplicar el runtime.
3. SCC conserva la autoridad de políticas, identidad, aprobación y auditoría.
4. CAYU conserva el ciclo operativo de tareas y agentes.
5. Ningún componente externo adquiere autoridad por estar instalado.
6. Preferir interfaces públicas versionadas, mínimo privilegio y reversibilidad.
