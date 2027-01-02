# Adaptadores transversales SCC hacia OPC

## Propósito

Conectar los roles transversales Agent Selector y Prompt Director con las capacidades OPC existentes, sin duplicar el catálogo de especialistas, el Agent Director ni el compilador de planes de prompts.

Este incremento es de integración y preparación. No habilita ejecución productiva, autorizaciones ni dispatch.

## Contratos implementados

### Agent Selector

- Entrada: evento transversal con `project_context`, `task_description` y, opcionalmente, `requested_agents`.
- Alcance: `project_context.project_id` y `request_id` deben coincidir exactamente con el sobre del evento.
- Implementación: llama al `AgentDirector.recommend_agents()` de OPC.
- Salida: recomendación con contrato `scc.transversal.agent_selector.opc_recommendation.v1`.
- Autoridad: `RECOMMENDATION_ONLY`; no crea asignaciones, no concede permisos y no inicia agentes.

### Prompt Director

- Entrada: `project_context`, `sections`, `model_profile_ref`, `policy_ref` y `tools_ref`.
- Alcance: mismo control estricto de proyecto y solicitud.
- Implementación: transforma las secciones al tipo OPC y llama a `compile_specification_prompt_plan()`.
- Salida: plan OPC `scc.specification.prompt_plan.v1`, con manifiestos, asignaciones descriptivas, pruebas de prompt y digest.
- Autoridad: `PROMPT_PLAN_ONLY`; no persiste asignaciones ejecutables, no autoriza y no despacha tareas.

Las tres referencias obligatorias deben ser proporcionadas por el origen gobernado. El adaptador no inventa perfiles de modelo, políticas ni herramientas.

### Copilot

- Entrada: `copilot_message` y, opcionalmente, un historial acotado a 20 mensajes `user/assistant`.
- Implementación: llama al `SCCCopilot.respond()` existente con el `project_id` del evento fijado por SCC.
- Salida: respuesta y resultados de herramientas de lectura, persistidos por la entrega transversal.
- No crea ni modifica sesiones persistentes de Copilot; el historial se transporta en el evento.
- Rechaza roles `system`, `tool` y campos de historial no permitidos.
- Autoridad: `READ_ONLY_NO_SESSION_MUTATION`; SCC Copilot conserva sus límites de herramientas y no llama a CAYU.

El composition root puede inyectar el handler como `copilot_handler` al construir el coordinador. No se crea un modelo: debe inyectarse una instancia de SCCCopilot configurada con el proveedor aprobado.

## Límite de dependencias

`scc-governance` mantiene `dependencies = []`. Por eso `build_opc_transversal_handlers()` recibe por inyección el Agent Director, las fábricas de tipos OPC y el compilador OPC. No importa OPC al cargar el paquete SCC ni implementa un segundo catálogo o compilador.

El composition root que dispone de ambos paquetes debe inyectar las implementaciones canónicas:

- `opc_agents.agent_director.AgentDirector`
- `opc_agents.agent_director.ProjectContext`
- `opc_agents.specification_prompt_plan.SpecificationSectionRequest`
- `opc_agents.specification_prompt_plan.compile_specification_prompt_plan`

Después puede pasar el resultado de `build_opc_transversal_handlers()` como `opc_handlers` a `build_transversal_coordinator()`. El argumento debe contener exactamente `AGENT_SELECTOR` y `PROMPT_DIRECTOR`.

## Estados y límites

- Los seis roles transversales conservan entregas durables separadas.
- Project Director, Memory Manager y QCID siguen usando sus stores propietarios SCC en modo de solo lectura.
- Agent Selector y Prompt Director solo se registran cuando el composition root inyecta explícitamente las APIs OPC.
- COPILOT se registra únicamente cuando se inyecta una instancia SCCCopilot válida; si no se inyecta, permanece sin handler y no se simula éxito.
- QCID recomienda; SCC conserva la aceptación.
- Ningún handler realiza llamadas HTTP a CAYU ni ejecuta trabajo dentro del request HTTP de lifecycle.

## Pendientes

1. Integrar esta inyección en el composition root real que inicializa SCC y OPC en el runtime CAYU.
2. Publicar los eventos en puntos reales del lifecycle y consumirlos desde un worker residente, fuera del request HTTP.
3. Persistir y exponer los resultados del coordinador al Cockpit mediante una API respaldada por estado real.
4. Implementar el adaptador Copilot solo después de verificar los contratos propietarios existentes.
5. Ejecutar pruebas de integración con base SCC inicializada y comprobar recuperación tras reinicio.
6. Mantener el PR en Draft hasta completar las validaciones de extremo a extremo.

## Verificación

Las pruebas de unidad cubren el uso de APIs inyectadas, la coincidencia de alcance del proyecto y la obligatoriedad de las referencias autoritativas. No prueban todavía el composition root ni el ciclo de vida de un worker residente.


## Worker transversal

TransversalAgentWorker consume el event store SQLite ya existente desde un proceso supervisado independiente del servidor HTTP SCC.

- run_once() procesa un lote acotado de eventos con entregas PENDING.
- run_forever() implementa polling supervisable y parada cooperativa.
- Las entregas FAILED no se reintentan en cada poll; requieren dispatch_pending(..., retry_failed=True) después de corregir la causa.
- recover_interrupted(older_than=...) es explícito: el operador elige un cutoff ISO-8601 con zona horaria para no reclamar trabajo que pueda seguir activo.
- El worker no atiende solicitudes HTTP, no llama a CAYU, no autoriza y no crea otra cola.

El worker queda como primitiva ejecutable por un supervisor externo. No se instala un daemon ni se conecta todavía al composition root productivo.

### Pendientes

1. Inyección de handlers en el composition root real y apertura del mismo SQLite canónico SCC.
2. Productor lifecycle después de persistencia/read-back, con mapping ruta/fase/etapa respaldado por contrato.
3. Política operativa de recuperación y supervisión.
4. API del Cockpit respaldada por estado real.
5. Pruebas multiproceso de claim, reinicio y separación HTTP/worker.


## Productor de preparación lifecycle — outbox durable

La API de preparación puede recibir un `TransversalAgentCoordinator` únicamente junto con un resolver autoritativo de ruta. La composición de despliegue crea el event store transversal sobre el mismo archivo SQLite canónico SCC y lo inyecta en la API; no crea una segunda base de datos.

Después de `record_lifecycle_preparation()` y del read-back exacto mediante `get_lifecycle_preparation()`, la API encola `LIFECYCLE_PREPARATION_READY` con:

- ruta A/B/C y fase route-specific resuelta desde el intake persistido y digest-verificado;
- enterprise stage 8 y lifecycle ID `PREPARACION_ENCARGO` como dimensiones separadas;
- identidad del principal autenticado, request/correlation ID y digest del contexto;
- referencia de evidencia a `preparation_id` y digest de evidencia;
- sin Snapshot digest ni authorization ID: esta entrega no autoriza ni despacha.

La clave de idempotencia es `lifecycle-preparation:{preparation_id}`; el event ID es determinista. El camino de replay verifica que el contexto y la evidencia coincidan y vuelve a solicitar el enqueue con la misma identidad. Esto cubre la ventana de fallo entre el read-back de preparación y el enqueue: el retry puede completar el enqueue sin volver a ejecutar OPC ni duplicar el evento.

El enqueue solo persiste el evento y las entregas PENDING seleccionadas por el contrato del tipo de evento. Para `LIFECYCLE_PREPARATION_READY` se crean únicamente tres entregas: `PROJECT_DIRECTOR`, `MEMORY_MANAGER` y `QCID`. No se invocan `AGENT_SELECTOR` ni `PROMPT_DIRECTOR` porque la selección y compilación ya están representadas en la evidencia OPC de preparación; tampoco se invoca `COPILOT`, que requiere una consulta conversacional explícita. No ejecuta handlers en HTTP. El event store es compartido con el SCC SQLite canónico. Los handlers no se consideran configurados por el mero hecho de existir el evento; el worker no debe ejecutarlos hasta que el composition root independiente registre sus adaptadores propietarios.

### Estado y límites de aceptación

- Implementado: productor idempotente después del read-back, replay que repara enqueue pendiente, event store en la base canónica y prueba API de las tres entregas PENDING correspondientes al evento de preparación.
- Implementado: el test de worker consulta el campo de contrato `agent_role` (no un atributo inexistente `role`).
- Pendiente: composición de handlers reales en el proceso worker independiente, CLI/supervisión y prueba de recuperación multiproceso en host controlado.
- No se ha habilitado dispatch de handlers, autorización, CAYU ni ejecución productiva.


### Enrutamiento de destinatarios por tipo de evento

El sobre transversal persiste `recipient_roles`, y ese campo participa en el digest semántico de idempotencia. El event store crea filas de entrega solo para esos roles. La lista se valida contra `AGENT_ROLES` y se conserva al reconstruir el evento desde SQLite.

- `LIFECYCLE_PREPARATION_READY` → `PROJECT_DIRECTOR`, `MEMORY_MANAGER`, `QCID`.
- Los eventos sin una regla registrada conservan temporalmente el fan-out legado de seis roles, para no cambiar silenciosamente los contratos históricos.
- Los eventos OPC de selección/compilación y las consultas Copilot no se generan automáticamente por la preparación; requieren productores explícitos y sus propios payloads contractuales.

La selección de destinatarios no equivale a composición de handlers: las tres entregas siguen PENDING hasta que un worker independiente tenga adaptadores propietarios registrados. No se ha activado ejecución automática.


## Contrato normativo consolidado

La matriz completa de los seis roles, entradas, salidas versionadas, event types, destinatarios, autoridad, idempotencia y pruebas está centralizada en [`docs/contracts/SCC-TRANSVERSAL-AGENT-EVENT-CONTRACTS.md`](../../../docs/contracts/SCC-TRANSVERSAL-AGENT-EVENT-CONTRACTS.md). No mantener contratos paralelos ni cambiar payloads sin actualizar ese documento y sus pruebas.
