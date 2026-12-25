# Arquitectura maestra SCC-CAYU

**Versión:** 1.4.0  
**Fecha:** 2026-12-25  
**Autoridad de gobierno:** SCC  
**Motor operativo único:** CAYU 0.28.0  
**Interfaz:** SCC-CAYU Cockpit

## 1. Modelo de autoridad

- **SCC gobierna:** organización, portafolio, proyectos, ciclo de vida, identidad, políticas, autorización, presupuestos de negocio, decisiones, auditoría y aceptación.
- **CAYU ejecuta:** tareas, sesiones, agentes, workers, workflows, herramientas, proveedores de modelos, memoria operativa, recuperación, artefactos y telemetría.
- **OpenCode** es una capacidad subordinada de ejecución técnica; no es autoridad ni motor de gobierno.
- **IK_llama.cpp** y otros proveedores son capacidades de inferencia conectadas a CAYU; no constituyen runtimes operativos alternativos.
- **SCC-CAYU Cockpit** es la interfaz unificada; no reemplaza ni fusiona la autoridad SCC con la ejecución CAYU.

## 2. Capacidades transversales y ciclo de vida

Se consideran integradas, conforme a la matriz consolidada del propietario: Memory Manager, Copilot, Project Director, Agent Selector, Prompt Director y QCID. Atraviesan las nueve etapas: recepción y continuidad; investigación y clasificación; definición; planificación; preparación del encargo; ejecución; supervisión y verificación; aceptación y entrega; replanificación y continuidad.

No se deben reconstruir como plataformas o motores independientes. La verificación futura se limita a interfaces y recorridos concretos que requieran evidencia adicional.

## 3. Flujo de ejecución gobernada

1. SCC establece proyecto, alcance, política y decisión.
2. El Snapshot aprobado y su digest delimitan la operación.
3. La autorización exacta se consume una sola vez en el despacho gobernado.
4. La identidad de workload se autentica y aplica privilegios mínimos.
5. CAYU recibe y ejecuta el trabajo mediante su ciclo nativo.
6. El worker nativo registra resultado y recibo durable.
7. SCC correlaciona Snapshot, digest, autorización, intent, tarea, recibo y ejecutor.
8. SCC verifica y decide aceptación; la respuesta del agente no equivale a aceptación empresarial.

La recuperación reconcilia la operación existente. No debe emitir una segunda autorización ni crear un despacho duplicado ante un resultado incierto.

## 4. Selección de capacidades y proveedores

El catálogo/selector de capacidades de CAYU es una primitiva determinista de planificación. Filtra por operación, disponibilidad, estado habilitado y alcance de autorización proyectado. No autentica por sí mismo la autorización SCC, no concede permisos y no ejecuta ni despacha capacidades.

IK_llama.cpp se integra como proveedor OpenAI-compatible configurado explícitamente. La prueba HTTP contra servidor simulado valida el contrato de transporte y la respuesta del proveedor; no demuestra inferencia real sobre GPU, pesos locales o servicio llama.cpp.

No crear otro model router, capability registry, scheduler, task engine, worker pool, memory store ni dispatch service.

## 5. Evidencia y límites

La evidencia se clasifica sin extrapolación:
- Prueba unitaria: valida el componente y los casos cubiertos.
- HTTP en proceso/proceso separado: valida la frontera y los casos efectivamente ejercitados.
- E2E: requiere demostrar la cadena completa y correlacionada, no solo endpoints aislados.
- Producción: requiere configuración, identidad, seguridad, operación, recuperación y aceptación en el entorno real.

Las pruebas de aislamiento Human Review y workload identity conservan sus límites documentados. No implican automáticamente aislamiento multiusuario productivo ni E2E completo de despacho y worker.

## 6. Repositorios y fuentes de verdad

- Repositorio SCC-CAYU: integración, CAYU 0.28.0, contratos, despliegue y documentación de esta línea.
- Repositorio SCC: autoridad y componentes de gobierno.
- Repositorio/ubicación SCC-CAYU Cockpit: interfaz unificada.
- CAYU upstream: fuente de verdad del framework y sus interfaces nativas.

La ausencia de un componente en el árbol de SCC-CAYU no prueba que no exista en SCC o en el Cockpit. Toda afirmación de integración debe identificar repositorio, ruta, commit y evidencia.

## 7. Política de consolidación

1. Una única implementación canónica por responsabilidad.
2. Absorber cambios únicos; no copiar componentes equivalentes.
3. Antes de retirar duplicados, verificar imports, referencias, pruebas, configuración y consumidores.
4. Conservar temporalmente ramas históricas como evidencia; no confundir ramas abiertas con implementaciones activas.
5. No fusionar PRs por lote ni cerrar PRs históricos sin reconciliar contenido y dependencias.
6. No activar producción ni ejecutar efectos externos por una consolidación documental.
7. Preservar CAYU 0.27.0 en cuarentena; no reintroducirlo en la línea activa.

## 8. Referencias

- Documento rector: [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md).
- Principios de gobierno: [GOVERNANCE.md](GOVERNANCE.md).
- Plan de evolución y calificación: [ROADMAP.md](ROADMAP.md).
- Contratos y pruebas especializadas: consultar el índice del documento rector y los expedientes técnicos correspondientes.
