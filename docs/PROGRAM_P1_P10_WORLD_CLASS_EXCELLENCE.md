# SCC-CAYU — Programa P1–P10 de excelencia de ingeniería

**Estado:** propuesta de evolución en PR Draft. Esta entrega establece el programa y una base contractual inicial; no declara completadas las diez capacidades.
**Autoridad:** SCC. **Motor operativo único:** CAYU 0.37.0 (versión objetivo de esta rama; no confundir con el registro histórico de CAYU 0.28.0).
**Principio:** ampliar los componentes canónicos existentes; no crear motores, stores, registries, workers ni autoridades paralelas.

## Objetivo

Elevar SCC-CAYU hacia una plataforma empresarial de ingeniería de software gobernada por IA, con especificaciones verificables, ejecución multiagente, control humano, seguridad, resiliencia, observabilidad y evaluación independiente.

## Reglas de ejecución

1. Antes de implementar cada incremento, localizar y reutilizar el contrato, store, servicio, worker, API y pruebas existentes.
2. Toda nueva capacidad debe declarar propietario, contrato, entradas, salidas, estados, errores, persistencia, seguridad, telemetría y criterios de aceptación.
3. No introducir una segunda base de gobierno. Mantener SQLite y los stores canónicos existentes.
4. No convertir un mock, test unitario, documentación o CI de otro SHA en evidencia E2E.
5. No habilitar producción, efectos externos ni autorizaciones productivas por este programa.
6. Cada subincremento se entrega con pruebas focalizadas, regresión afectada, documentación y evidencia del mismo commit.
7. P1–P10 son líneas de trabajo, no diez sistemas independientes. Las dependencias se resuelven por etapas.

## Estado inicial conocido

- La línea de integración es `feature/opc-agent-catalog-v1`; PR #1 sigue siendo la consolidación canónica abierta y Draft.
- Existen contratos y capacidades de rutas A/B/C; no se reconstruyen. Se endurecen y se verifican los límites que falten.
- Existen stores y contratos de gobierno, Project Director, QCID, dispatch, identidad, receipts y observabilidad parcial. Cada P debe ampliar esos elementos.
- El CI histórico y los resultados locales pertenecen a SHA concretos. Se validará el nuevo HEAD sin heredar resultados de otros commits.
- La ejecución integral SCC → CAYU → SCC, la recuperación durante ejecución activa y otras gates descritas en el handoff conservan su estado explícito hasta evidencia nueva.

---

## P1 — Registro de solicitudes y expediente de entrada

**Objetivo:** registrar cada solicitud como expediente identificable, versionado y trazable, sin confundir recepción con aprobación, decisión de inversión o autorización de ejecución.

**Base inicial:** contrato de solicitud/intake y vínculo con el contexto de proyecto existente. Reutilizar intake, Project Director, Memory Manager y stores SCC.

**Incremento básico:**
- Identificador estable de solicitud y proyecto.
- Canal/origen, actor de recepción, fecha, descripción, objetivo, restricciones y referencias de evidencia.
- Estado inicial `RECEIVED`; transiciones explícitas y auditables.
- Idempotencia mediante clave de recepción y digest canónico.
- Readback del registro persistido.

**Endurecimiento:** identidad del remitente, clasificación, validación de adjuntos, retención, privacidad, deduplicación semántica asistida y control de acceso.

**Aceptación:** crear, recuperar y reintentar la misma solicitud sin duplicarla; conservar origen, digest, historial y correlación con proyecto; demostrar que el registro no autoriza trabajo.

## P2 — Contratos reales para rutas A, B y C

**Objetivo:** hacer exigibles los contratos existentes de las tres rutas, no crear rutas alternativas.

**Incremento básico:**
- Inventario de contrato, fases, precondiciones, entregables, evidencias, decisiones y salidas.
- Resolver ruta según tipo de encargo y activos existentes.
- Validar transiciones y precedencias.
- Adaptadores finos hacia los contratos A/B/C ya existentes.
- Matriz de trazabilidad de fase a contrato y prueba.

**Endurecimiento:** invariantes cruzadas, migración/versionado, validación de compatibilidad y pruebas de conformidad por ruta.

**Aceptación:** A, B y C rechazan transiciones inválidas, preservan su semántica y completan sus gates sin compartir indebidamente estados o autorizaciones.

## P3 — Análisis de impacto nativo

**Objetivo:** evaluar el impacto antes de modificar un producto existente o híbrido.

**Incremento básico:**
- Baseline de componentes, interfaces, dependencias y versiones.
- Registro de cambio propuesto y activos afectados.
- Matriz impacto–riesgo–compatibilidad.
- Recomendación de pruebas de regresión.
- Resultado versionado, con fuentes y digest.

**Endurecimiento:** grafo de dependencias, análisis estático, SBOM, migraciones, impacto de datos, API, seguridad y costo operacional.

**Aceptación:** para un cambio dado, producir una lista reproducible de activos afectados y verificaciones requeridas; bloquear ejecución si faltan baseline, evidencias o revisión requerida.

## P4 — Recuperación durante ejecución activa

**Objetivo:** recuperar tareas interrumpidas sin duplicar efectos ni perder autoridad.

**Incremento básico:**
- Estados de ejecución y puntos de recuperación explícitos.
- Correlación entre task, claim generation, worker, intent, autorización y receipt.
- Política de lease, heartbeat y detección de worker perdido.
- Clasificación de operaciones reanudables/no reanudables.
- Reconciliación antes de reintentar.

**Endurecimiento:** fault injection, caída abrupta, partición de red, expiración de lease, crash entre persistencia y ACK, replay y compensación.

**Aceptación:** escenarios críticos reproducibles con exactamente un efecto lógico, evidencia durable y ninguna ampliación de alcance autorizado. Respetar las capacidades reales de CAYU 0.28.0; no eludir restricciones del runtime ni crear un worker engine paralelo.

## P5 — Seguridad Zero Trust

**Objetivo:** verificar identidad, autorización, contexto y alcance en cada frontera sensible.

**Incremento básico:**
- Identidad diferenciada para usuario, servicio, agente y worker.
- Verificación de issuer, subject, audience, permisos, expiración y JTI.
- Autorización ligada a Snapshot/digest, intent y operación exactos.
- Denegación por defecto y separación de funciones.
- Secretos fuera del repositorio y logs saneados.

**Endurecimiento:** rotación/revocación, threat modeling, aislamiento, supply-chain security, SBOM, firma/atestación y pruebas adversariales.

**Aceptación:** pruebas negativas demuestran rechazo de identidad ausente o incorrecta, token expirado/reutilizado, digest manipulado, scope excesivo y credenciales cruzadas. Ninguna identidad de desarrollo se acepta como identidad productiva.

## P6 — Integración de cinco capacidades de repositorios GitHub

**Objetivo:** absorber métodos y contratos, no instalar cinco plataformas o runtimes.

| Referencia | Capacidad a integrar |
|---|---|
| GitHub Spec Kit | SDD, plantillas, presets y análisis de consistencia |
| Spec Kitty | Work packages, trazabilidad, aislamiento y revisiones |
| Docker Sandbox Kit Spec | Contratos de sandbox, seguridad y conformidad |
| Spec Kit Agent Skills | specify, baseline, clarify, analyze, checklist, converge |
| Spec Kit Extensions | impact analysis, bugfix, modification, refactor, hotfix, deprecation |

**Incremento básico:** catálogo de capacidades, mapeo a contratos SCC/CAYU existentes, entradas/salidas y pruebas de conformidad.

**Endurecimiento:** versionado, compatibilidad, provenance, política de selección y pruebas por capability.

**Aceptación:** un flujo de proyecto consume las cinco capacidades mediante interfaces existentes, sin introducir un segundo orquestador, store o motor.

## P7 — Observabilidad integral

**Objetivo:** reconstruir una operación desde solicitud hasta aceptación.

**Incremento básico:** correlation ID, project/request/snapshot/task/worker/agent IDs, claim generation, digest, eventos, duración, estado, resultado y evidencia.

**Endurecimiento:** OpenTelemetry, métricas RED/USE, trazas distribuidas, logs estructurados, dashboards, alertas, SLO y retención.

**Aceptación:** reconstruir una ejecución E2E y explicar fallos, latencia y recuperación sin inferir datos ausentes ni registrar secretos.

## P8 — Ingeniería de calidad continua

**Objetivo:** hacer que cada cambio ejecute la validación proporcional al riesgo.

**Incremento básico:**
- Niveles unitario, contractual, integración, E2E, seguridad/resiliencia.
- Mapeo de cambio a suites afectadas.
- Registro de resultados vinculado al SHA.
- Umbrales para fallos críticos y regresiones.

**Endurecimiento:** mutation testing en autorización/idempotencia, análisis estático, dependencias, cobertura de ramas críticas, SBOM, reproducibilidad y pruebas de conformidad.

**Aceptación:** el CI informa resultados inequívocos del mismo SHA; no permite convertir skips, xfails o pruebas no ejecutadas en PASS.

## P9 — Experiencia de operación profesional

**Objetivo:** evolucionar SCC-CAYU Cockpit como centro operativo real, no una maqueta desconectada.

**Incremento básico:** vistas de solicitudes, proyectos, rutas, decisiones SCC, operaciones CAYU, especialistas, evidencias, auditoría, seguridad y recuperación.

**Endurecimiento:** RBAC/ABAC, accesibilidad, estados en tiempo real, filtros, búsqueda, acciones con confirmación, explicación de bloqueos y auditoría de cada acción.

**Aceptación:** cada estado se alimenta de fuentes canónicas; las acciones respetan autorización; no se simulan estados ni se exponen secretos.

## P10 — Evaluación independiente de madurez

**Objetivo:** evaluar calidad, seguridad y operación con criterios externos reconocibles.

**Marco de referencia:** ISO/IEC 25010 (calidad de producto), ISO/IEC 27001 (SGSI), ISO/IEC 42001 (gestión de IA), NIST SSDF (desarrollo seguro) y OpenTelemetry (observabilidad). La referencia no implica certificación.

**Incremento básico:** matriz de controles, evidencias, responsable, brecha, riesgo, plan y estado.

**Endurecimiento:** evaluación por tercero independiente, muestreo de evidencias, threat assessment, pruebas de recuperación y revisión de arquitectura.

**Aceptación:** informe reproducible que distinga conformidad demostrada, parcial, no demostrada y no aplicable; ninguna autocertificación ni declaración de cumplimiento sin evidencia.

---

## Plan de ejecución y dependencias

| Orden | Incrementos | Dependencia / resultado |
|---|---|---|
| 0 | Baseline y reconciliación | Inventario de contratos y código existente; evitar duplicaciones |
| 1 | P1 + P2 | Solicitud identificable y selección/transiciones A/B/C |
| 2 | P3 + P6 | Baseline, impacto y capacidades SDD/work packages/skills/extensions/sandbox |
| 3 | P4 + P5 | Recuperación activa protegida por identidad y autorización |
| 4 | P7 + P8 | Telemetría y gates de calidad integrados al ciclo |
| 5 | P9 | Cockpit conectado a fuentes canónicas |
| 6 | P10 | Evaluación independiente y dossier de madurez |

P5 debe establecer invariantes de seguridad desde el inicio, aunque su endurecimiento formal se ejecute junto con P4. P7/P8 deben instrumentarse desde P1 y no posponerse totalmente al final.

## Definition of Done común

Un P se considera terminado únicamente cuando:
1. Se ha demostrado que no duplica una capacidad canónica.
2. El contrato y sus versiones están documentados.
3. La implementación está conectada a su propietario arquitectónico.
4. Existen pruebas positivas, negativas, de regresión y de integración aplicables.
5. La evidencia corresponde al mismo SHA evaluado.
6. Persistencia/readback, identidad, autorización y auditoría se verifican cuando aplican.
7. Se documentan limitaciones, riesgos y rollback.
8. CI requerido está verde y no hay xfail/skip críticos ocultando el comportamiento.
9. La aceptación humana correspondiente está registrada.
10. Producción continúa bloqueada hasta superar sus gates independientes.

## Registro de progreso

Los estados iniciales son `PLANNED`. No marcar ningún P como `IMPLEMENTED` por la mera existencia de este documento o de contratos iniciales.

| P | Estado inicial | Próximo resultado |
|---|---|---|
| P1 | PLANNED | Contrato de intake + registro/readback idempotente |
| P2 | IMPLEMENTATION_INCREMENT_ADDED — CI PENDING | Catálogo A/B/C, gates A8–A12, adaptador semántico A1–A7 y continuidad SHA-256 de predecesores en el sobre canónico; aceptación sujeta a CI del HEAD exacto |
| P3 | IMPLEMENTATION_INCREMENT_ADDED — CI PENDING | Inventario explícito en baseline SCC aprobado, adaptadores B/C, análisis determinista, publicación/readback CAYU, registro QCID y guard de aceptación por verificación independiente exacta |
| P4 | PLANNED | Recuperación activa con fault injection |
| P5 | PLANNED | Matriz Zero Trust y pruebas negativas |
| P6 | PLANNED | Catálogo de cinco capacidades y conformidad |
| P7 | PLANNED | Correlación y telemetría E2E |
| P8 | PLANNED | Gates de CI proporcionales al riesgo |
| P9 | PLANNED | Cockpit conectado a datos canónicos |
| P10 | PLANNED | Matriz y evaluación independiente |

## Fuera de alcance de esta primera entrega

- No se habilita ejecución productiva.
- No se fusiona PR #1 ni se altera su estado.
- No se crean motores, bases de datos, registries ni workers paralelos.
- No se declaran certificaciones, E2E completas ni capacidades terminadas.
- No se cambia la arquitectura SCC → CAYU → SCC.


### P2/P3 consolidation checkpoint — 2027-01-01

P2 adds predecessor-digest continuity to the canonical Route A A1–A7 evidence
envelope without modifying historical dossier contracts or introducing a
parallel store. P3 adds independent QCID verification and an exact PASS
acceptance guard on top of the existing approved-baseline, Route B/C adapter,
ArtifactStore publication/readback and QCID assessment path.

These are implementation increments, not accepted status claims. Both remain
CI PENDING until the complete required workflows pass on the exact current
branch HEAD. P3's independent QCID PASS verifies the published report digest;
it does not promote referenced source evidence from
`REFERENCED_NOT_VERIFIED` to verified.
