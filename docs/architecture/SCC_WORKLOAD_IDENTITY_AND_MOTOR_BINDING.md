# SCC workload identity and motor binding contract

**Review date:** 2026-12-27  
**Status:** Implementation-aligned normative architecture contract; production qualification and full cross-process E2E acceptance remain open.  
**Scope:** SCC API PRs #12 and #13, PR #14 for comparison, and the SCC-CAYU PR #7 client boundary.

## 1. Decision

SCC must authenticate each runtime as a distinct workload and derive its principal from a trusted verifier. The principal must be injected into SCC's WSGI environment by trusted middleware before `create_app` handles the request.

The existing `AuthenticatedPrincipal` and `principal_resolver` are the intended extension points. Do not add a second identity database or authorization service to SCC-CAYU. SCC owns workload registration, principal-to-motor binding, permission grants, revocation and audit. A deployment identity provider or trusted reverse-proxy/middleware may perform credential verification, but SCC must control the mapping from verified workload identity to SCC principal and permissions.

The service bearer token remains a coarse service-entry gate where configured. It is not, by itself, proof of a particular motor identity and must not be used as a substitute for the trusted principal.

## 2. Source review and branch comparison

| Source | Verified revision | Finding |
|---|---|---|
| SCC PR #12 `src/scc_core/api.py` | `2bed8246b5a5572e7b7d825df681cbb90ab7416a` | Exposes the authorization/intent API, but its app routes requests through `_route` without the PR #13 execution-principal gate. Not sufficient as the target security baseline. |
| SCC PR #13 `src/scc_core/api.py` | `228a9d3155cb0841551dd15b3494f295f4934890` | Requires a trusted `principal_resolver` and `execution:dispatch` for dispatch routes; requires `execution:reconcile` for reconciliation. This is the stronger API baseline among #12/#13. |
| SCC PR #13 `src/scc_core/identity.py` | blob `26f38cc57c60325f562abd365c6e5bca06f63dcc` | Defines immutable `AuthenticatedPrincipal(principal_id, permissions, issuer)`; explicitly states it does not authenticate credentials. |
| SCC PR #13 `tests/test_scc_api.py` | blob `830bf8b29d7ed8da2cd8a61f0b5d759d16cc679a` | Uses injected test resolvers and checks missing/wrong dispatch permissions. These are API boundary tests, not proof of a production credential verifier. |
| SCC PR #13 `docs/SCC_HTTP_API.md` | blob `fb720703422e18abe779c63c52a5c770ce3e31f2` | Documents that the resolver must be trusted middleware and must not trust a raw request header. |
| SCC PR #14 | head `77a222bcd01214ed6ae7c3b579755cf0fd5ae9de` | Expanded implementation, but branch was reported not mergeable at the preceding review. Must not be treated as the deployable base without reconciliation. |
| SCC-CAYU PR #7 `scc_authorization.py` | blob `2a6dba7a2d072eb0125156a928c76556bd704239` | Read-only adapter uses the shared SCC bearer token; it does not establish a motor principal for SCC mutation routes. |

### Important PR #13 boundary detail

The PR #13 WSGI dispatch gate covers:
- `POST /v1/operations/dispatch`;
- `POST /v1/execution-dispatch-intents/{intent_id}/dispatch`;
- `POST /v1/execution-dispatch-intents/{intent_id}/reconcile`.

It requires a trusted `AuthenticatedPrincipal` and the relevant permission. However, the route gate does not include the dispatch-intent lifecycle mutations:
- `POST .../claim`;
- `POST .../claim-submission-recovery`;
- `POST .../submission-started`;
- `POST .../runtime-submission`.

Those lifecycle operations are currently reachable through the shared bearer boundary. Their `worker_id` and lease/fencing fields are not a substitute for an authenticated workload identity. Before production, either bind these operations to the same verified CAYU workload principal (with a narrowly defined permission such as `execution:dispatch` or a more granular lifecycle permission), or expose them only through an SCC-owned internal coordinator that authenticates the caller and enforces the binding. Do not accept a worker ID as proof of identity.

PR #13 is therefore a better starting point than PR #12 for protected dispatch, but neither PR nor its test doubles demonstrate a production workload verifier, and PR #13's lifecycle endpoints still need identity binding.

## 3. Canonical workload identities

SCC should assign stable, non-user principals to each motor. The following are proposed identifiers, not records currently provisioned in SCC:

| Workload | Proposed principal ID | Motor binding | Minimum operational permission |
|---|---|---|---|
| Motor 1: CAYU + OpenCode + ECC | `workload.motor1.cayu-opencode-ecc` | `motor1` | `execution:dispatch` only where this workload is the approved dispatcher |
| Motor 2: OpenCode + ECC | `workload.motor2.opencode-ecc` | `motor2` | No CAYU task-creation permission by default; grant only explicitly required operations |
| ECC sandbox runner | `workload.ecc.sandbox-runner` | `ecc-test-domain` | Separate ECC test-run permissions only, after SCC authorization |

The principal must include a stable issuer and immutable permissions. The motor binding should be part of SCC's trusted server-side identity mapping, not a client-supplied JSON field.

Motor 1 and Motor 2 must have separate credentials, separate revocation, separate audit subjects and no credential interchange. A credential for one motor must never resolve to the other motor's principal.

## 4. Separate authorization domains

Do not collapse the following permissions into one generic agent permission:

1. **Operational dispatch:** authorizes a motor to submit an already-approved operational task through SCC's execution-intent protocol.
2. **Operational reconciliation:** authorizes the dedicated reconciliation operation; it is separate from dispatch.
3. **ECC test proposal:** allows a model/evaluator to submit an untrusted test proposal to SCC.
4. **ECC sandbox execution:** allows a specifically identified runner to retrieve and consume one exact SCC authorization for one sandboxed test execution.
5. **ECC evidence submission:** allows the runner to submit evidence for the bound run; evidence submission does not accept the result or authorize further execution.

An operational CAYU authorization must not authorize an ECC sandbox test. An ECC evaluator's ability to inspect files or propose tests must not confer execution authority. SCC remains the only decision authority for both domains, with separate resource types, policies, approvals, limits, revocation and evidence lifecycles.

## 5. Trusted authentication flow

The production flow must be:

1. The process supervisor or secret provider injects a workload credential into the intended motor process. The model, task payload, ECC workspace and user-controlled files must not receive it.
2. The motor authenticates to a trusted ingress using a workload credential. Acceptable mechanisms may include mTLS client identity or a short-lived signed workload token with issuer/audience/subject/expiry validation. Selection depends on deployment capability; this document does not claim either mechanism is implemented.
3. The trusted verifier validates the credential, including issuer, subject, audience, expiry, revocation/key status and intended SCC API audience.
4. Trusted middleware maps the verified subject to a registered SCC workload principal and injects an `AuthenticatedPrincipal` into the WSGI environment. Raw caller headers such as `X-Principal-ID`, JSON fields, query parameters and task metadata must never be used as identity.
5. SCC checks the route-specific permission and motor binding against the requested operation, project, plan, task and intent.
6. SCC records the authenticated principal/issuer, operation, resource scope, decision, credential/key identifier where safe, and correlation/intent IDs in its audit trail. Never log bearer secrets or private key material.

If middleware cannot produce a verified principal, SCC must reject the mutation. If the verifier or identity mapping is unavailable, fail closed.

## 6. API changes required before production

### 6.1 Keep the existing abstraction

Retain `AuthenticatedPrincipal` and the injected `principal_resolver`. The resolver must be supplied by the trusted deployment composition; it must not be a default resolver that trusts headers or request bodies.

The principal type may need a typed workload attribute or a server-side lookup keyed by `issuer + principal_id` to bind the motor. Do not add a caller-controlled `motor_id` claim unless the verifier validates it against an issuer-controlled workload registration.

### 6.2 Protect lifecycle mutation routes

The following routes must require an authenticated workload principal and route-specific authorization:
- `claim`;
- `claim-submission-recovery`;
- `submission-started`;
- `runtime-submission`.

SCC must derive the worker identity from the verified principal or validate an explicit worker identifier against that principal's registered workload identity. It must not trust arbitrary `worker_id` supplied in the JSON body.

Fencing tokens continue to protect ordering and stale claims. They do not authenticate the caller and must not be treated as a replacement for workload identity.

### 6.3 Bind authorization to motor and resource

At dispatch time, SCC must verify that:
- the principal is active and belongs to the intended motor;
- the principal has the required permission for this route;
- the authorization and intent are active and match project, plan, task and request digest;
- the requested operation is within the principal's allowed motor scope;
- the dispatch intent's runtime target is the expected runtime for that motor.

A valid identity does not override the underlying human/SCC approval, resource limits, expiry, revocation or digest checks.

### 6.4 Credential lifecycle

The production identity provider/middleware must support:
- issuance and rotation without exposing credentials to models or workspaces;
- revocation and short expiry;
- issuer/audience validation;
- key rollover with bounded overlap;
- audit correlation without secret disclosure;
- denial of replayed/expired credentials;
- independent revocation of Motor 1, Motor 2 and the ECC runner.

A static shared bearer token may remain as an outer service gate during a controlled internal phase, but it is not the final motor identity design.

## 7. Required acceptance tests

### Identity and spoofing
- No principal, invalid principal type, unknown issuer, expired credential and revoked credential are rejected.
- Raw identity headers, query parameters, JSON principal IDs and task-supplied worker IDs cannot impersonate a workload.
- Motor 1 credential resolves only to Motor 1; Motor 2 credential resolves only to Motor 2.
- A Motor 2 credential cannot claim or submit a CAYU task unless SCC has explicitly granted that exact permission.
- An ECC sandbox runner cannot dispatch operational tasks.

### Route coverage
- Every dispatch-intent mutation route rejects bearer-only access without a verified principal.
- Dispatch requires `execution:dispatch`; reconciliation requires `execution:reconcile`.
- Lifecycle transitions bind the verified workload principal to the claim owner and reject a mismatched worker ID.
- Read-only authorization/intent projections remain least-privilege and disclose no secret material.

### Authorization and lifecycle
- Wrong motor, project, plan, task, authorization, intent, digest, runtime name or runtime execution ID is rejected.
- Expired/revoked/non-ALLOW authorization is rejected.
- Stale fencing token, expired lease, replayed transition and wrong principal are rejected.
- Lost responses and ambiguous task creation recover the same deterministic CAYU task ID and immutable input.
- Missing SCC identity service or unavailable SCC fails closed before model inference.

### ECC domain separation
- An operational dispatch authorization cannot be used to consume an ECC sandbox authorization.
- An ECC proposal cannot execute without a separate SCC-issued, exact-run authorization.
- Runner identity, sandbox image digest, source hash, exact command, mounts, limits and expiry are bound to the authorized test run.
- Evidence submission cannot change the authorization or accept the test result.

## 8. Integration decision and sequence

1. Use SCC PR #13 as the stronger reference for principal-gated dispatch/reconciliation, subject to full PR reconciliation and tests. Do not assume PR #13 is production-ready.
2. Extend principal enforcement to all mutating dispatch-intent lifecycle routes and bind the claim owner to the verified workload.
3. Implement the trusted verifier/middleware in SCC's deployment composition, reusing the existing identity abstraction. Do not create a second identity platform in SCC-CAYU.
4. Register separate Motor 1, Motor 2 and ECC runner workload identities in SCC's authoritative configuration/store.
5. Update the SCC-CAYU client to authenticate as Motor 1 only; keep the Motor 2 client separate and without implicit CAYU dispatch permission.
6. Implement ECC test proposal/authorization/runner APIs as a separate authorization domain.
7. Run local unit, API integration, negative spoofing, revocation, replay, recovery and end-to-end tests before enabling dispatch or ECC sandbox execution.

## 9. Evidence boundary

This document is a source-grounded architecture contract based on the GitHub revisions listed above. It is not evidence that a production identity provider, verifier, middleware, workload registry, credential rotation, or route-level lifecycle protection exists. No tests, live API calls, deployments or host changes were performed for this review.

## 10. Confirmed implementation defect in SCC PR #13: lifecycle routes are bearer-only

A line-level review of SCC PR #13 head `228a9d3155cb0841551dd15b3494f295f4934890` confirms this is not merely missing deployment wiring.

### 10.1 API control flow

In `src/scc_core/api.py`:
- the top-level `create_app` gate checks the shared `Authorization: Bearer ...` token;
- the `principal_resolver` branch is selected for `POST /v1/operations/dispatch`, intent `/dispatch`, and intent `/reconcile`;
- the intent lifecycle routes are handled by a later `_route` branch, which does not require or receive a principal;
- `claim` and `claim-submission-recovery` accept `worker_id` and `lease_seconds` from the JSON body;
- `submission-started` accepts `worker_id` and `fencing_token` from the JSON body;
- `runtime-submission` accepts `worker_id`, `fencing_token`, runtime identity and status from the JSON body.

The governance store verifies that the supplied worker ID matches the stored claim owner and that the fencing token/lease/state are current. This is useful concurrency protection, but the API has not authenticated that the caller is entitled to assert that worker ID.

### 10.2 Existing tests demonstrate the gap

In `tests/test_scc_api.py` test `test_dispatch_intent_read_and_fenced_submission_lifecycle`, the test helper's default app has no `principal_resolver`. The test successfully:
1. claims an intent using bearer token plus `worker_id="cayu-bridge-1"`;
2. marks submission started using the same caller-supplied worker ID and fencing token;
3. records runtime submission using that same caller-supplied worker ID.

The test rejects a different worker ID, but it does not test an authenticated caller attempting to impersonate the expected worker. `test_execution_dispatch_intent_machine_api_requires_bearer_token` proves only that a wrong bearer token is rejected. Therefore the existing suite proves token possession and fencing behavior, not workload identity for these mutations.

### 10.3 Required correction

The API must require a trusted principal for every mutating intent lifecycle route. At minimum:
- `claim` and `claim-submission-recovery` require an authorized workload principal;
- `submission-started` and `runtime-submission` require the same verified principal bound to the current claim;
- the effective worker identity must be derived from the verified principal or resolved by SCC from a server-side principal-to-worker mapping;
- a body-supplied `worker_id` must either be removed from the public contract or treated only as a correlation value that must exactly match the server-derived worker identity;
- principal permission and motor binding must be checked before any governance-store mutation.

The simplest safe mapping is a server-side mapping from verified principal (issuer + principal ID) to a registered execution worker ID and motor ID. SCC must not trust a client-selected worker ID to establish that mapping. A principal for Motor 2 must not be able to claim Motor 1's CAYU intent.

Do not merely wrap the existing bearer token in a header named `X-Principal-ID`. Do not infer identity from the token string unless SCC verifies that token through a dedicated credential verifier and maps its authenticated subject server-side. Keep the bearer as an outer service gate if required, but it does not replace the principal.

### 10.4 Acceptance tests that must be added to SCC

The following are implementation tests for the SCC repository, not tests already present in SCC-CAYU:

1. A bearer-authenticated request with no trusted principal is rejected for each of the four lifecycle mutation routes.
2. A plain string or malformed resolver result is rejected for each route.
3. A principal without the lifecycle permission is rejected before the governance store is called.
4. A valid Motor 1 principal can claim only intents assigned to Motor 1 and is bound to the SCC-resolved worker ID.
5. A valid Motor 2 principal cannot claim or advance a Motor 1 CAYU intent, even if it supplies Motor 1's worker ID.
6. A caller cannot replace its verified worker identity by changing `worker_id` in the request body.
7. A different authenticated principal cannot advance another principal's claim even when it knows the correct fencing token.
8. Existing stale-fencing, expired-lease, duplicate-transition and recovery tests continue to pass.
9. Read-only projections retain their intended service-level authentication and do not accidentally gain mutation permissions.

These tests should use a fake trusted resolver at the WSGI boundary and assert both HTTP response and that the governance mutation method was not invoked on denial.

### 10.5 Deployment composition is also absent in the reviewed contract

SCC PR #13 changes `api.py`, runtime/governance modules, tests and API documentation; it does not add a production server entrypoint or identity middleware. Its own API documentation says a deployment entrypoint/server supervisor is not included and shows a resolver as an integration example. Consequently, even after route-level enforcement is corrected, production remains blocked until a trusted process composition injects the verifier-backed resolver and the service is deployed behind TLS/network controls with secrets supplied out-of-band.

**Conclusion:** this is a concrete API authorization defect plus a separate deployment-composition gap. Fencing is not authentication. A valid bearer token plus a forged `worker_id` must never be enough to mutate an SCC dispatch intent.


## 10. Estado reconciliado con la implementación de la rama — 2026-12-27

Esta sección prevalece sobre las afirmaciones de estado de las secciones 2, 5,
6 y 7 cuando describen el estado histórico de PR #13. Las tablas y análisis de
PR #12/#13 anteriores se conservan como registro histórico; no describen por
sí solos el código vigente de `feature/opc-agent-catalog-v1`.

### 10.1 Implementación vigente verificada

En el código de la rama:

- `scc_core.api.create_app()` acepta un `workload_principal_resolver`
  separado del `principal_resolver` general.
- Si `SCC_WORKLOAD_TOKEN_KEYS` está configurado y no se inyectó un resolver
  explícito de pruebas, la composición construye
  `WorkloadTokenVerifier.from_environment(service.store.database).resolve`.
- Las rutas `claim`, `claim-submission-recovery`, `submission-started` y
  `runtime-submission` seleccionan el resolver de workload, exigen un
  `AuthenticatedPrincipal` y el permiso `execution:worker`.
- SCC deriva el propietario de fencing como
  `workload:` + SHA-256(issuer + NUL + principal_id). El cuerpo no puede
  suministrar `worker_id`.
- `WorkloadTokenVerifier` verifica firma HMAC-SHA256, key id, issuer,
  subject, motor, audience, vigencia y JTI de un solo uso persistido en SQLite.
- `MotorRegistry` mantiene los motores y bindings issuer/principal en la
  base SQLite canónica; la identidad autenticada debe resolver a un binding
  activo para el motor.

Fuentes de implementación:
- `packages/scc_governance/src/scc_core/api.py`
- `packages/scc_governance/src/scc_core/workload_auth.py`
- `packages/scc_governance/src/scc_core/motor_registry.py`
- `docs/SCC-WORKLOAD-IDENTITY.md`

### 10.2 Corrección de las afirmaciones históricas

Las afirmaciones anteriores que dicen que las cuatro mutaciones de ciclo de
vida están accesibles únicamente mediante bearer compartido, o que carecen de
un resolver de workload, corresponden al análisis histórico de PR #13 y no al
código actual de esta rama. No deben usarse para describir el estado presente.

La separación de identidad continúa siendo obligatoria: el bearer de servicio
no reemplaza la identidad de workload; el resolver humano/general y el resolver
de workload tienen responsabilidades distintas; y las pruebas con resolvers
inyectados no equivalen a credenciales reales entre procesos.

### 10.3 Estado de validación y límites

La inspección estática confirma que el código de las rutas y del verificador
está conectado en la composición de la API. La documentación vigente registra
que los tests de CI del adaptador y de SCC pasan. Sin embargo, no se ha
demostrado todavía en esta rama una corrida de negocio completa entre procesos
independientes que incluya provisioning del Motor Registry, emisión y consumo
de workload tokens, dispatch de la autorización original, ejecución worker,
receipt, readback autenticado y reconciliación SCC.

El harness `cayu-app/e2e_support` inicia SCC HTTP, CAYU HTTP y el worker en
procesos OS separados y comparte almacenes SQLite/artefactos mediante rutas de
datos. Sus pruebas existentes verifican composición/arranque, helpers de
dispatch/replay/readback y validaciones aisladas; no deben presentarse como
aceptación E2E empresarial hasta que una prueba integrada ejecute y compruebe
la secuencia completa con los stores sembrados por las APIs gobernadas.

No se afirma que la fábrica SCC de deployment, por sí sola, realice el
provisioning administrativo de motores o identidades. El test debe configurar
una identidad de desarrollo explícita y aislada, nunca alterar el comportamiento
fail-closed de producción ni inventar una autorización.

### 10.4 Próxima prueba de aceptación

La siguiente prueba integrada debe usar una base SQLite SCC persistente y
separada de la base SQLite CAYU, con tres procesos independientes:

1. Preparar en SCC el motor y el binding issuer/principal de test mediante las
   operaciones administrativas reales del registro.
2. Persistir Snapshot, digest, autorización e intent una sola vez en SCC.
3. Iniciar el worker CAYU y el servidor CAYU HTTP con la misma configuración
   de workload de prueba y almacenes CAYU file-backed.
4. Enviar el payload ya autorizado a CAYU; repetir exactamente el request y
   exigir el mismo task id.
5. Esperar el estado terminal y leer bytes del artefacto por HTTP.
6. Reconciliar desde SCC con identidad humana de desarrollo separada del
   workload worker.
7. Verificar la correlación entre intent, autorización, Snapshot/digest,
   task, claim generation, submission identity, receipt, artifact y usage.
8. Reiniciar procesos contra los mismos SQLite y comprobar recuperación sin
   nueva autorización ni tarea duplicada.

Hasta que esta prueba se ejecute y deje evidencia reproducible, el gate de
E2E empresarial permanece abierto.


## 11. Contratos normativos desglosados — 2026-12-27

La revisión detectó que el documento mezclaba análisis histórico de PR #13,
arquitectura deseada, contrato de credenciales y ciclo operativo. Para evitar
interpretaciones incompatibles, se separan ahora los contratos de interfaz
necesarios sin crear otro sistema de identidad ni otro dispatcher:

1. **Identidad y binding:** [SCC-WORKLOAD-IDENTITY-CONTRACT.md](../contracts/SCC-WORKLOAD-IDENTITY-CONTRACT.md)
   define identidad canónica, token HMAC, configuración de ambos lados,
   rutas protegidas, Motor Registry, fallos y pruebas de conformidad.
2. **Ciclo dispatch–receipt–reconciliation:**
   [SCC-CAYU-DISPATCH-LIFECYCLE-CONTRACT.md](../contracts/SCC-CAYU-DISPATCH-LIFECYCLE-CONTRACT.md)
   define autoridad, secuencia, correlación, replay, worker, receipt v2,
   readback, reconciliación, persistencia y recuperación.
3. **Registro maestro C01–C15:**
   [SCC-CAYU-15-CAPABILITY-CONTRACT-REGISTRY.md](../SCC-CAYU-15-CAPABILITY-CONTRACT-REGISTRY.md)
   mantiene la vista consolidada de capacidades y sus owners.

### 11.1 Decisión de precedencia

- Las secciones de PR #12/#13 y la sección histórica titulada “Confirm(ed)
  implementation defect in SCC PR #13” conservan valor como auditoría de
  aquellas revisiones. No describen el estado actual del branch.
- Las secciones 10.1–10.4 y los dos contratos normativos nuevos describen la
  interfaz vigente que debe implementarse y probarse.
- Ante contradicción, el código de la rama y los contratos normativos vigentes
  prevalecen sobre las recomendaciones históricas; una divergencia del código
  frente al contrato se registra como defecto, no se resuelve mediante
  documentación solamente.

### 11.2 Contratos necesarios y alcance

C13 ya contiene Snapshot, autorización, HMAC y workload identity. El nuevo
contrato de identidad desglosa los detalles de interoperabilidad necesarios:
token wire format, variables de entorno, permisos, Motor Registry, ownership
derivado y pruebas negativas. No crea un C16 ni un segundo registro de
capacidad.

C14 ya contiene native dispatch, receipt v2 y reconciliación. El nuevo contrato
de ciclo de vida precisa el orden, las claves de correlación, replay, readback,
reconciliación y crash recovery. Tampoco crea un segundo dispatcher.

C15 conserva el criterio de aceptación E2E: una corrida automatizada real que
cruce los tres procesos y cierre reconciliación SCC. Los helpers con mocks y el
test que solo arranca los tres procesos no satisfacen C15.

### 11.3 Estado comprobado y límites

La inspección del branch confirma código para:
- resolver HMAC configurado por SCC_WORKLOAD_TOKEN_KEYS;
- verificar firma, issuer, subject, motor, audience, TTL y JTI anti-replay;
- resolver workload principal para las cuatro mutaciones de lifecycle;
- exigir execution:worker y derivar worker ownership desde issuer/principal;
- persistir motor/binding en Motor Registry SQLite;
- emitir tokens desde SCCDispatchClient para cada lifecycle request.

No se declara por ello que la identidad esté cualificada para producción.
Provisioning administrativo real, rotación/revocación operativa de secretos,
despliegue seguro y prueba integrada cross-process siguen necesitando evidencia.

### 11.4 Secuencia obligatoria de cierre

1. Mantener el resolver humano separado del resolver de workload.
2. Sembrar motor y binding en SCC por una ruta administrativa de test explícita.
3. Crear Snapshot, autorización e intent originales en SCC, una sola vez.
4. Ejecutar dispatch/replay, worker, receipt y artifact mediante procesos HTTP/worker reales.
5. Reconciliar desde SCC con principal humano de desarrollo separado.
6. Reiniciar procesos y comprobar recuperación SQLite sin nueva autorización
   ni tarea duplicada.
7. Registrar comandos, resultados, IDs, digests y readback en documentación
   canónica después de ejecutar la prueba.

No se debe cambiar el runtime fail-closed ni fabricar decisiones para cerrar
el gate. El contrato define la aceptación; no sustituye la evidencia de
ejecución.
