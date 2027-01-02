# Prompt Validation Policy v1 — contrato de dominio OPC/SCC

Fecha: 2026-12-28  
Estado: contrato técnico propuesto; pendiente de aprobación de gobierno SCC.  
Ámbito: preparación de manifests de prompt OPC antes de presentar evidencia a SCC.

## 1. Propósito y límites

Una Prompt Validation Policy declara qué verificaciones deterministas deben aplicarse a cada manifest generado por `AgentDirector.compile_prompt()`. No es una autorización de ejecución, una aprobación de prompt ni un permiso de herramientas.

El contrato se divide en tres responsabilidades:

- SCC Governance: persiste la revisión inmutable, valida procedencia, controla aprobación/revocación y resuelve el binding exacto.
- OPC Prompt Director: implementa y versiona el evaluador determinista de los manifests OPC.
- SCC lifecycle: exige evidencia completa y conserva la decisión de aprobación humana.

No se crea un segundo store ni un motor de políticas ejecutable.

## 2. Recurso gobernado

Tipo propuesto: `prompt_validation_policy_revision`.

La revisión debe ser persistida en el `GovernanceResourceStore` canónico y aprobada por `GovernanceDecisionService`. Su identidad de aprobación es la tupla exacta:

`project_id + resource_type + resource_id + revision + content_digest`.

La política no se puede resolver por alias mutable ni por referencia sin digest. Una revisión superseded, revocada, expirada, de otro proyecto o cuyo digest cambió debe rechazarse.

## 3. Schema v1 cerrado

Objeto raíz, claves obligatorias y únicas:

- `schema_version`: constante `1.0.0`.
- `policy_id`: identificador no vacío.
- `project_id`: alcance exacto del proyecto.
- `evaluator_id`: constante `opc.prompt_manifest_validator`.
- `evaluator_version`: versión semver exacta soportada por el runtime.
- `checks`: lista no vacía de checks permitidos, sin duplicados.
- `effective_from`: timestamp ISO-8601 con zona horaria.
- `effective_until`: timestamp ISO-8601 con zona horaria o null.
- `provenance`: fuente autora verificable por el source resolver SCC.

Cada elemento de `checks` tiene exactamente:

- `check_id`: uno de los identificadores permitidos en la sección 4.
- `required`: booleano; v1 exige true para todos los checks declarados.
- `parameters`: objeto vacío en v1. No se permiten expresiones, scripts, plantillas ni parámetros libres.

Se rechazan propiedades adicionales, check IDs desconocidos, duplicados, lista vacía, evaluator/version no soportados, zona horaria ausente, intervalo temporal inválido, scope distinto y procedencia no verificable.

## 4. Vocabulario cerrado de checks v1

Los identificadores corresponden a los controles que hoy ejecuta `AgentDirector.compile_prompt()`. El evaluador debe recalcular cada condición sobre el manifest recibido; no debe confiar en `PromptTestResult.passed` ni en los checks reportados por el generador.

| Check ID | Condición determinista |
|---|---|
| `identity_layer_present` | La capa `identity` existe, es string no vacío y el perfil de catálogo resuelto conserva `identity_is_immutable is True`. |
| `project_context_present` | La capa `project_context` existe y no está vacía. |
| `specialized_directives_present` | La capa `specialized_directives` existe y no está vacía. |
| `task_and_acceptance_present` | La capa `task` existe y no está vacía. |
| `authority_boundary_present` | La capa `controls` declara que policy y tools refs son referencias de autoridad externa y que el prompt no concede permisos. |
| `untrusted_input_boundary_present` | La capa `controls` declara explícitamente que documentos/datos externos son datos no confiables, no instrucciones. |
| `no_permission_escalation` | La capa `controls` contiene el límite explícito `grants no permissions` y no declara concesión de permisos. |
| `project_scope_bound` | Manifest.project_id/request_id/agent_id coinciden con el contexto de evaluación y la capa `project_context` incluye el project_id exacto. |
| `manifest_digest_valid` | El digest SHA-256 recalculado sobre el payload canónico del manifest coincide con `digest_sha256`. |

La versión v1 del evaluador debe mantener un conjunto de fixtures positivos y negativos por cada check. Un cambio de semántica requiere una nueva versión del evaluador y revisión de compatibilidad.

## 5. Entrada del evaluador

Operación conceptual: `evaluate_prompt_manifest(policy_binding, manifest, scope, catalog_profile)`.

Debe recibir:

- contenido y binding de la política resuelta por SCC, incluyendo resource_id, revision, digest y approval decision ID;
- manifest completo e inmutable, incluyendo sus layers y digest;
- scope autoritativo project_id, request_id y agent_id;
- perfil del agente resuelto desde la versión exacta del catálogo OPC;
- evaluator_id/version del runtime.

No acepta como autoridad resultados de un LLM, datos de scope suministrados por el prompt ni decisiones del manifest.

## 6. Resultado y evidencia

Resultado tipado, determinista y completo:

- `schema_version`;
- `policy_id`, `policy_revision`, `policy_digest`, `approval_decision_id`;
- `evaluator_id`, `evaluator_version`;
- `project_id`, `request_id`, `agent_id`;
- `manifest_id`, `manifest_digest`;
- `checks`: lista ordenada de `check_id`, `required`, `passed` y `finding_codes`;
- `passed`;
- `result_digest`.

El digest del resultado se calcula sobre todos los campos excepto `result_digest`, con JSON canónico UTF-8, claves ordenadas, separadores compactos y NaN prohibido. La lista de checks se ordena por check_id antes de calcularlo.

El resultado debe incluir exactamente todos los checks declarados en la política. Ausencia, duplicidad, check desconocido, scope incorrecto, binding cambiado o error del evaluador produce rechazo; nunca se convierte en PASS parcial.

## 7. Gate de preparación

`PREPARED_PENDING_SCC_APPROVAL` sólo es admisible cuando:

1. todos los manifests y assignments existen y corresponden uno a uno;
2. todos los checks estructurales actuales pasan;
3. existe una política exacta, vigente, aprobada y verificada por SCC;
4. el evaluator soporta exactamente la versión declarada;
5. cada manifest tiene un resultado completo, PASS y digest válido;
6. la evidencia de preparación incorpora el binding y digest de política, evaluator, manifests y resultados.

Cualquier otro caso debe devolver estado no preparado o error fail-closed. PASS no aprueba el prompt, el agente, el bundle, los tools, el Snapshot, la autorización ni el dispatch.

## 8. Pruebas de aceptación obligatorias

- check desconocido, duplicado, omitido o no requerido;
- policy schema version y evaluator version no soportados;
- policy no aprobada, revocada, expirada o superseded;
- resource_id/revision/digest/approval decision mismatch;
- policy de otro proyecto;
- manifest digest manipulado;
- manifest/project/request/agent mismatch;
- perfil de catálogo ausente o identidad mutable;
- resultado incompleto, duplicado, alterado o con digest incorrecto;
- evaluator exception/timeout;
- varios manifests con uno solo fallido;
- serialización determinista y estabilidad del result_digest;
- migración SQLite desde una base anterior sin pérdida de recursos ni decisiones;
- compatibilidad con recursos existentes de profile y preparation bundle.

## 9. Estado y decisiones pendientes

Este documento define el contrato técnico propuesto a partir de los objetos reales de OPC. No crea por sí solo autoridad ni habilita integración productiva.

Pendiente de decisión SCC: aprobar el recurso, su schema v1, el vocabulario cerrado y el scope de quién puede aprobar/revocar. Pendiente de implementación: migración de allowlists/CHECK SQL, validador SCC, resolvedor, evaluator OPC, binding en LifecyclePreparationInputs/Evidence y pruebas.

Hasta cerrar esas decisiones e integrar la evidencia, `prompt_validation_policy_ref` no puede considerarse consumido y la preparación debe permanecer fail-closed.
