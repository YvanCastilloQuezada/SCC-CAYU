# SCC-CAYU — contrato de seis agentes transversales

Contract ID: scc.cayu.transversal_agents  
Version: 1.0.0  
Estado: primera implementación de evento durable y fan-out concurrente.

## Propósito

Los seis agentes acompañan las fases aplicables de las rutas A, B y C. No son etapas adicionales ni gates secuenciales. SCC publica un evento de ciclo de vida y cada agente lo recibe como suscriptor independiente.

## Responsabilidades y límites

| Agente | Función transversal | Límite |
|---|---|---|
| Copilot | Interacción, continuidad, síntesis y coordinación | No autoriza ni despacha por sí mismo |
| Project Director | Objetivos, alcance, plan, dependencias y continuidad | No sustituye decisiones SCC ni altera planes publicados |
| Memory Manager | Recuperación, procedencia, relaciones y propuestas de memoria | No convierte texto no verificado en hecho ni reemplaza ProjectMemoryStore |
| Agent Selector | Recomienda especialistas por fase, capacidades, política y contexto | No crea asignaciones ejecutables ni elude autorización |
| Prompt Director | Resuelve manifiestos/versiones de prompt, herramientas y política | No ejecuta especialistas ni cambia manifiestos aprobados silenciosamente |
| QCID | Inspección independiente, hallazgos, mitigación y mejora | No ejecuta el trabajo inspeccionado ni autoriza o acepta entregables |

## Sobre del evento

Incluye event_id, project_id, request_id, ruta A/B/C, fase propia de la ruta, etapa empresarial 1–12, lifecycle_stage_id de nueve valores, event_type, correlation_id, idempotency_key, actor autenticado, digest del contexto, referencias opcionales de Snapshot/autorización, referencias de artefactos/evidencias, payload JSON y timestamp.

La fase de ruta, etapa empresarial e identificador general son dimensiones diferentes. Se preserva la distinción del contrato SCC-12-STAGE-LIFECYCLE-MAPPING.

## Persistencia y concurrencia

SCC registra un sobre inmutable y seis entregas independientes en SQLite. Los handlers se ejecutan concurrentemente. Cada entrega registra intento, estado, salida o error. La clave de idempotencia queda ligada al digest semántico del evento (excluye únicamente created_at); reutilizarla con contenido distinto se rechaza. La ausencia de handler se registra como FAILED, nunca como éxito. Las entregas RUNNING abandonadas pueden recuperarse explícitamente con un cutoff ISO-8601 con zona horaria; el operador debe fijar un umbral superior al tiempo máximo de ejecución para no duplicar trabajo aún activo.

## Primeros adaptadores conectados a stores propietarios

Se añade `scc_core/transversal_agent_handlers.py` con adaptadores de solo lectura para tres roles:

- **PROJECT_DIRECTOR** consulta objetivos persistidos en `ProjectDirectorStore`, limitados al `project_id` del evento.
- **MEMORY_MANAGER** consulta memoria vigente mediante `ProjectMemoryStore.search_memory`; acepta una consulta textual opcional en `payload.memory_query`.
- **QCID** consulta `QualityDirectorStore.assess_gate` usando el `lifecycle_stage_id` del evento. Devuelve una recomendación de calidad; SCC conserva la aceptación.

`build_transversal_coordinator(database)` compone estos tres stores y el event store sobre la misma base SQLite. Los roles COPILOT, AGENT_SELECTOR y PROMPT_DIRECTOR permanecen sin handler: el coordinador los deja en FAILED, no simula éxito.

Estos adaptadores son la primera conexión funcional de lectura, no agentes autónomos completos. No crean objetivos, memorias, evaluaciones QCID, asignaciones ni prompts; tampoco ejecutan CAYU. El worker debe invocar `dispatch_pending` fuera de la petición HTTP.

## Autoridad

Este contrato no crea Snapshot, autorización, tarea CAYU, asignación ejecutable, decisión SCC ni aceptación. Las referencias de autorización/Snapshot no son credenciales. Toda ejecución sigue los contratos existentes de identidad, autorización y dispatch. QCID produce evidencia independiente; SCC conserva la decisión de aceptación.

## Encolado y despacho fuera de la petición HTTP

La integración separa dos operaciones:

1. `TransversalAgentCoordinator.enqueue(event)` persiste el evento y sus seis entregas PENDING. No invoca handlers ni espera su ejecución. Es la operación permitida en el límite del ciclo de vida.
2. `TransversalAgentCoordinator.dispatch_pending(event_id)` recupera el sobre persistido y procesa entregas desde un worker o contexto de fondo. No debe ejecutarse en el mismo hilo HTTP que espera callbacks SCC↔CAYU.

Se conserva `publish_and_dispatch` para compatibilidad y pruebas aisladas; no es el camino de producción. La separación evita reproducir el bloqueo mutuo del servidor WSGI monohilo. La cola es durable, pero este cambio no instala ni arranca por sí mismo un worker residente, scheduler o servicio de reintentos; esa composición de despliegue sigue pendiente.

El evento se recupera con `get_event(event_id)`. El claim es atómico: solo transiciona una entrega PENDING/FAILED a RUNNING cuando la actualización afecta exactamente una fila. Esto evita que dos workers reclamen simultáneamente la misma entrega.

## Integración pendiente y criterio de cierre

La implementación inicial aporta evento tipado, persistencia, encolado no bloqueante, despacho diferido desde worker, fan-out concurrente, idempotencia, recuperación explícita y fallos visibles. La conexión de escritura controlada, los adaptadores de los otros tres roles, el worker residente y la observabilidad de estado real en el Cockpit aún deben integrarse. El Cockpit ya muestra el catálogo transversal y las tres rutas canónicas como vista de diseño; no consume todavía el estado persistido del coordinador. No se declarará completa hasta demostrar A1–A12, B1–B7 y C1–C12, reinicio/recuperación y correlación con Snapshot, autorización, receipts CAYU, QCID y aceptación SCC.

## Fuentes de verdad que deben reutilizarse

- Copilot: scc_core/copilot.py y copilot_memory.py.
- Project Director: project_director.py, contratos, engines, managers y records.
- Memory Manager: project_memory.py y módulos de procedencia, contradicción y revisión.
- Agent Selector: catálogo OPC y specialist_assignments.py; este último solo registra asignaciones autorizadas.
- Prompt Director: manifiestos versionados y specification_prompt_plan.py.
- QCID: quality_director.py y su evidencia append-only.
