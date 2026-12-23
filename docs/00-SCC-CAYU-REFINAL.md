# 00 — SCC-CAYU REFINAL
## Documento rector vivo: empresa, arquitectura, estado y plan integral de evolución

**Identificador:** SCC-CAYU-00  
**Versión:** 1.0.0  
**Fecha de corte inicial:** 2026-12-23  
**Estado:** baseline rectora inicial; actualización continua  
**Repositorio:** `YvanCastilloQuezada/SCC-CAYU`  
**Rama de esta versión:** `docs/00-scc-cayu-refinal-20261223`  
**Propietario de las decisiones:** titular del proyecto SCC-CAYU  
**Autoridad de gobierno:** SCC  
**Motor operativo:** CAYU 0.28.0

> **Regla de lectura:** este documento se lee primero al retomar el trabajo estratégico u operativo de SCC-CAYU. Es el índice rector y el registro de dirección. No reemplaza los contratos técnicos, pruebas, ADR, runbooks ni estándares especializados; los enlaza y declara cuál es su función.

---

# 1. Propósito y mandato

Este documento consolida la visión aceptada para que SCC-CAYU funcione como una organización profesional de desarrollo de software de calidad mundial, capaz de transformar necesidades de negocio en productos seguros, mantenibles, verificables, operables y comercialmente sostenibles.

No se plantea construir la empresa desde cero. La plataforma, sus capacidades, las rutas de trabajo, los contratos y buena parte de la organización ya existen en diferentes grados de implementación e integración. El trabajo que sigue consiste en **reconciliar, conectar, verificar, completar y endurecer lo que ya existe**, cerrando únicamente las brechas reales que se demuestren.

El documento debe evitar dos errores:
- **Rehacer lo existente:** crear otra versión de un componente, flujo, registro, motor, autorización, memoria o ciclo que ya tenga una implementación canónica.
- **Declarar éxito sin evidencia:** convertir una descripción, documento, código presente o prueba unitaria en una afirmación de integración completa, E2E o preparación productiva.

La meta no es acumular módulos ni agentes. La meta es lograr una organización que entregue productos de forma repetible, con gobierno, calidad independiente, trazabilidad, recuperación y mejora continua.

## 1.1 Estimación de avance

El propietario estima que el avance global se encuentra aproximadamente entre 90 % y 95 %. Esta cifra se conserva como **estimación directiva del propietario**, no como métrica técnica auditada.

No se usará el porcentaje para declarar que el sistema está listo. La evaluación objetiva se construirá por capacidades, contratos, rutas, pruebas y criterios de aceptación. El porcentaje podrá revisarse cuando exista una matriz consolidada de cobertura y evidencia, sin convertir esa medición en una auditoría repetitiva de elementos ya confirmados.

# 2. Decisiones arquitectónicas no negociables

| Elemento | Responsabilidad canónica | Límite |
|---|---|---|
| **SCC** | Gobierno, dirección, identidad, políticas, autorizaciones, alcance, presupuesto, decisiones, aceptación, memoria institucional y auditoría | No es un segundo motor de tareas, workers, sesiones, colas, runtime ni ejecución de agentes |
| **CAYU 0.28.0** | Motor operativo único: tareas, sesiones, workers, workflows, coordinación, ejecución, herramientas, asignación operativa, recuperación, artefactos y telemetría | No adquiere autoridad corporativa ni puede ampliar por sí mismo el alcance autorizado |
| **OpenCode** | Entorno técnico de ejecución de trabajo de ingeniería delimitado | No autoriza, aprueba, cambia políticas ni acepta su propio trabajo |
| **SCC-CAYU Cockpit** | Interfaz unificada de supervisión y operación | Unifica la experiencia de usuario, no la autoridad ni la propiedad de datos |
| **Capacidades y runtimes especializados** | Aportan funciones específicas mediante contratos y adaptadores aprobados | No crean autoridad, estado canónico ni motores paralelos |

### 2.1 Reglas de integridad

1. Una sola autoridad de gobierno: SCC.
2. Un solo motor operativo: CAYU 0.28.0.
3. Una sola autorización por operación; el despacho consume la autorización aprobada para el Snapshot exacto.
4. La identidad autenticada del ejecutor, la autorización, el intent, la tarea, el recibo y los artefactos deben quedar correlacionados.
5. El estado operativo reside en CAYU según sus mecanismos nativos; la verdad de gobierno y aceptación reside en SCC.
6. Preferir las capacidades nativas de CAYU y los mecanismos existentes de OpenCode. Crear adaptadores solo ante una brecha demostrada.
7. No crear otro task engine, scheduler, worker pool, model router, memory store, registry, dispatch service ni ciclo de vida paralelo.
8. CAYU 0.27.0 permanece en cuarentena. No reintroducir su código, runtime, dependencias ni entrypoints antiguos en la línea activa.
9. No fusionar PRs, habilitar producción ni ejecutar efectos externos sin la autorización correspondiente.
10. No borrar ramas, worktrees, respaldos o archivos locales sin identificar primero su contenido, dependencias y unicidad. Una vez confirmada la integración y ausencia de valor único, sí se eliminan duplicados y artefactos obsoletos para mantener una única implementación canónica.

# 3. La empresa SCC-CAYU: modelo de negocio y niveles estratégicos

La empresa se desarrolla en tres niveles estratégicos. Estos niveles **no son etapas del ciclo de vida de un proyecto**.

## Nivel estratégico 1 — Infraestructura común gobernada

SCC-CAYU constituye la plataforma organizativa y operativa compartida: gobierno SCC, motor CAYU, ejecución OpenCode, capacidades especializadas, memoria, evidencias, seguridad, calidad, observabilidad y Cockpit.

Resultado esperado: una base reutilizable y gobernada para producir y operar soluciones.

## Nivel estratégico 2 — AI Software Factory

Primer producto/uso principal para validar la plataforma. La fábrica debe recibir un encargo, investigar, definir, planificar, seleccionar especialistas, preparar instrucciones, ejecutar, integrar, verificar, entregar, operar y mejorar software.

Resultado esperado: capacidad repetible de desarrollo profesional, no una demostración de generación de código.

## Nivel estratégico 3 — Productos verticales y comercialización

Una vez demostrada la plataforma y la fábrica con usos internos reales, se extiende a productos y dominios verticales.

Portafolio estratégico documentado:
- **OPC AI Operating System:** operaciones de una empresa unipersonal, con controles humanos para compromisos, pagos y decisiones sensibles.
- **AI Software Factory:** producción gobernada de software.
- **ARE Project Intelligence:** inteligencia para arquitectura, ingeniería y construcción.
- **Urban Intelligence:** diagnóstico, análisis y planificación urbana basada en datos geoespaciales.
- **WebAR Station Management:** operación de red de contenidos, experiencias y publicidad WebAR georreferenciada.
- **AI Research Operations:** gestión de experimentos, modelos, evaluaciones, recursos y evidencia.

IA-LAB se mantiene como software independiente. Cualquier conexión con SCC-CAYU debe ser explícita y responder a una necesidad concreta; no se presume dependencia ni se fusionan sus responsabilidades.

**Secuencia empresarial:** consolidar la infraestructura común; validar internamente OPC y AI Software Factory; pilotear productos verticales; endurecer y productizar para terceros cuando exista evidencia de valor, demanda, soporte y operación.

La prioridad comercial de los productos verticales no se considera validada por el mero hecho de estar documentada.

# 4. Organización de la fábrica de software

El estándar operativo define áreas funcionales permanentes. No significa crear un microservicio o agente permanente por cada cargo. Los equipos de proyecto son temporales y se conforman según el trabajo real.

Áreas funcionales:
1. Dirección General y Dirección de Producto.
2. Gestión de Producto y Análisis de Negocio.
3. Dirección y Gestión de Proyectos/Programas.
4. Ingeniería de Requisitos.
5. Arquitectura y Diseño de Software.
6. Ingeniería y Desarrollo.
7. Ingeniería de Integración.
8. Ingeniería de Calidad y Pruebas.
9. Seguridad, Privacidad y Cumplimiento.
10. DevOps, Plataforma y SRE.
11. Documentación y Experiencia de Desarrollo.
12. Operaciones y Soporte.
13. Calidad y Mejora Continua.

Cada paquete de trabajo debe tener responsable accountable, colaboradores, revisor independiente cuando corresponda, dependencias, alcance, evidencia y criterio de aceptación. Los roles se asignan por competencia demostrada; no se sobredimensiona el equipo ni se convoca un roster fijo para todas las tareas.

# 5. Seis capacidades transversales

Las siguientes capacidades se consideran **existentes e integradas en el ciclo de vida**, conforme a la confirmación del propietario. No se vuelven a registrar como trabajo pendiente de diseño o implementación.

| Capacidad | Función transversal |
|---|---|
| **Memory Manager / memorias** | Recupera y administra contexto relevante, procedencia, alcance, vigencia y continuidad del conocimiento |
| **Copilot** | Interfaz conversacional con el propietario/cliente; comprende necesidades, informa, orienta y coordina por los canales permitidos |
| **Project Director** | Mantiene dirección, objetivos, alcance, plan, dependencias, riesgos, decisiones y estado verificable |
| **Agent Selector** | Selecciona perfiles y capacidades adecuados al paquete de trabajo, justificando la selección |
| **Prompt Director** | Prepara instrucciones versionadas, acotadas, verificables y vinculadas al encargo autorizado |
| **QCID — Quality & Continuous Improvement Director** | Supervisa calidad y mejora continua en todo el recorrido, con independencia de verificación |

### 5.1 Reglas de operación transversal

- Son responsabilidades lógicas transversales; no implican seis motores ni seis llamadas permanentes a modelos.
- Copilot no sustituye a SCC ni aprueba operaciones.
- Project Director dirige el proyecto mediante gobierno SCC y operaciones CAYU; no controla workers directamente.
- Agent Selector propone la composición adecuada; la asignación de ejecución ocurre dentro del ámbito autorizado.
- Prompt Director no concede permisos ni modifica políticas.
- QCID no certifica su propia implementación. El ejecutor de una mejora debe ser distinto del verificador que la acepta; cuando no sea posible, se registra la limitación y se exige revisión independiente reforzada.
- QCID puede recomendar, solicitar corrección y aplicar bloqueos de calidad previstos en política; no cambia políticas, presupuesto ni producción.

El seguimiento futuro verificará funcionamiento, interfaces, trazabilidad y evidencia concreta de estas capacidades. No reabrirá su existencia como si no estuvieran integradas.

# 6. Tres marcos de trabajo que deben convivir sin confundirse

SCC-CAYU usa tres marcos complementarios:

1. **Ciclo general de nueve etapas:** organiza la continuidad de cualquier encargo.
2. **Rutas A y B:** definen el procedimiento según se cree un producto nuevo o se intervenga uno existente.
3. **Estándar de producción de software de 14 etapas y 12 gates:** establece el procedimiento especializado y los controles de calidad de la fábrica.

No son tres ciclos competidores. Se relacionan por trazabilidad y mapeo; no se implementan como tres motores independientes.

## 6.1 Ciclo general de nueve etapas

1. Recepción y continuidad.
2. Investigación y clasificación.
3. Definición.
4. Planificación.
5. Preparación del encargo.
6. Ejecución.
7. Supervisión y verificación.
8. Aceptación y entrega.
9. Replanificación y continuidad.

Memory Manager, Copilot, Project Director, Agent Selector, Prompt Director y QCID atraviesan este ciclo. La clasificación decide qué ruta corresponde. Las etapas se activan según el encargo y no como una secuencia ciega de llamadas a agentes.

## 6.2 Ruta A — Producto o software nuevo (10 etapas)

| Código | Etapa | Propósito |
|---|---|---|
| A1 | Estudios preliminares | Investigar problema, usuarios, contexto, alternativas, mercado e hipótesis |
| A2 | Preinversión | Evaluar oportunidad comercial, técnica, legal y financiera; justificar inversión |
| A3 | Anteproyecto de producto | Definir concepto, propuesta de valor, alcance inicial, usuarios y blueprint |
| A4 | Factibilidad | Comprobar viabilidad comercial, técnica, legal, financiera y operativa |
| A5 | Plan de negocio | Establecer modelo de negocio, estrategia, recursos, economía y comercialización |
| A6 | Desarrollo | Construir el producto con requisitos, arquitectura, ingeniería y pruebas |
| A7 | Ejecución e implementación | Preparar y realizar implantación controlada y transferencia |
| A8 | Lanzamiento y comercialización | Preparar oferta, canales, marketing, ventas e incorporación |
| A9 | Operación y mantenimiento | Prestar el servicio, monitorear, soportar, mantener y asegurar continuidad |
| A10 | Optimización y evolución | Medir resultados, priorizar mejoras, gestionar deuda e innovación |

A1–A4 y A5–A10 tienen documentos de definición en la rama de catálogo OPC. La presencia de estos contratos y documentos no demuestra por sí sola que todas las actividades de investigación, evaluación, producción y aceptación se ejecuten automáticamente de extremo a extremo.

**Regla crítica:** la calculadora científica piloto no debe saltarse los estudios previos que correspondan. Primero se define la necesidad y se evalúa el producto mediante Ruta A; luego se desarrolla y acepta.

## 6.3 Ruta B — Producto o software existente (7 etapas)

| Código | Etapa | Propósito |
|---|---|---|
| B1 | Diagnóstico y descubrimiento | Inventariar y levantar línea base verificable; solo lectura |
| B2 | Evaluación de estado y viabilidad | Evaluar arquitectura, calidad, seguridad, operación, economía y riesgos |
| B3 | Estrategia de intervención | Decidir continuar, recuperar, modernizar, mejorar, transformar, reemplazar o cerrar |
| B4 | Arquitectura y plan objetivo | Definir destino, brechas, migración, recursos, riesgos y criterios de aceptación |
| B5 | Ejecución controlada | Ejecutar cambios trazables, reversibles y autorizados |
| B6 | Validación y aceptación | Verificar los cambios de B5, regresiones, seguridad, datos y aceptación |
| B7 | Operación y evolución | Transferir a operación, medir, mantener y evolucionar |

B1 es de solo lectura salvo autorización separada para acciones con efectos. B6 debe validar el conjunto completo de cambios de B5; no puede omitir cambios ni introducir cambios nuevos durante la validación.

Ruta A crea un producto nuevo. Ruta B transforma un activo existente preservando su historia, datos, dependencias y continuidad. Comparten SCC, CAYU, capacidades, políticas y contratos comunes, pero conservan expedientes, estados, decisiones y criterios propios.

## 6.4 Estándar de producción: 14 etapas y 12 gates

El documento normativo **AI Software Factory Operating Standard** define las 14 etapas especializadas:

1. Intake.
2. Discovery.
3. Requirements.
4. Planning.
5. Architecture & Design.
6. Team & Prompt Design.
7. Governance & Authorization.
8. Development.
9. Integration.
10. Verification.
11. Release Readiness.
12. Deployment & Operations.
13. Maintenance & Evolution.
14. Learning & Optimization.

Sus gates G0–G11 controlan claridad y autoridad del encargo, comprensión del problema, alcance, plan, diseño, preparación del equipo, autorización exacta, integración, verificación, preparación de release, estabilidad operativa y mejora verificada.

Estos 14 pasos describen la disciplina de producción de software. Se mapean sobre el ciclo general de nueve etapas y la ruta A o B correspondiente. No deben convertirse en una segunda implementación del ciclo general ni en un sustituto de las rutas.

# 7. Flujo operativo integrado

El flujo de referencia es:

1. Propietario/cliente presenta necesidad.
2. Copilot y Memory Manager recuperan contexto y aclaran la solicitud.
3. SCC registra dirección, autoridad, proyecto, límites y decisiones.
4. Investigación y clasificación determinan Ruta A o Ruta B.
5. Project Director organiza objetivos, requisitos, alcance, riesgos y plan.
6. Agent Selector propone el equipo mínimo competente y revisores independientes.
7. Prompt Director prepara paquetes de trabajo versionados, trazables y acotados.
8. SCC valida el Snapshot exacto y emite la autorización aplicable.
9. CAYU 0.28.0 coordina tareas y workers dentro del ámbito autorizado.
10. OpenCode y capacidades aprobadas realizan el trabajo técnico.
11. QCID y los verificadores independientes evalúan calidad y evidencia durante el ciclo.
12. CAYU conserva resultados operativos, tareas, eventos, artefactos y recibos.
13. SCC verifica cumplimiento, toma decisiones de gobierno y registra aceptación/rechazo.
14. El producto pasa a operación y mantenimiento; QCID mide resultados y alimenta mejora continua.

Los pasos se adaptan al tipo de trabajo. La secuencia no autoriza efectos externos automáticamente. Toda transición debe respetar la autoridad SCC y los mecanismos nativos de CAYU.

# 8. Estado consolidado: qué existe y cómo debe interpretarse

Esta sección registra el punto de partida conocido al 2026-12-23. Es un baseline que se actualiza con evidencia nueva. No es una declaración general de producción.

## 8.1 Capacidades que el propietario confirma como desarrolladas e integradas

Se consideran desarrolladas e integradas, y no se volverán a listar como pendientes de implementación:
- SCC/CAYU como separación de gobierno y operación.
- CAYU 0.28.0 como motor operativo; CAYU 0.27.0 en cuarentena.
- Matriz consolidada de identidad de workload, despacho gobernado, worker nativo, correlación de recibos y autoridad única.
- Memory Manager/memorias, Copilot, Project Director, Agent Selector y Prompt Director.
- QCID.
- Ciclo general de nueve etapas.
- UCE.
- Prueba de calculadora científica como capacidad ya desarrollada/implementada según la matriz consolidada del propietario.

La condición de “implementado” se conserva como estado declarado por el propietario. Cuando una integración concreta sea relevante para una prueba, se verifica su funcionamiento sin reabrir su diseño ni reconstruir el componente.

## 8.2 Evidencia técnica/documental localizada

| Área | Evidencia localizada | Lectura correcta |
|---|---|---|
| Estrategia empresarial | PR #17, documentos de estrategia, arquitectura, portafolio, madurez y roadmap | Baseline estratégica; no equivale a producción |
| Estándar de fábrica | PR #18, AI Software Factory Operating Standard | Define organización, seis capacidades, 14 etapas, 12 gates, métricas, calculadora y secuencia D0–D7 |
| Rutas A/B | PR #1, contratos/documentos A1–A10 y B1–B7 | Existe definición documental y contratos/código asociado; verificar cobertura y ejecución por contrato |
| Preparación de encargo | PR #23 y trabajo de contexto SCC/OPC | Preparación vinculada a contexto, proyecto, objetivo, plan y tarea; conservar aprobación SCC posterior |
| Identidad y despacho | PR #29 y PR #32 | Trabajo de workload identity, intent, dispatch y worker |
| Persistencia de gobierno | PR #25–#27 | Fundamentos de decisiones, servicio de gobierno y revisiones de recursos |
| Servicio de gobierno | PR #30 | Servicio SCC aislado; no equivale a autorización productiva de ejecución |
| Evidencia E2E | PR #32 y documento 00-RUTA-COMPLETA-E2E-SCC-CAYU.md | Contiene código y pruebas de integración; la prueba cross-process conocida no demuestra por sí sola la E2E completa de worker/recibo/recovery |
| Cockpit | PRs #10/#11 y estructura del Cockpit | Interfaz de operación; no altera separación de autoridad |

## 8.3 Precisión sobre la cadena de despacho

La inspección del expediente técnico del PR #32 localizó:
- Ruta HTTP activa en `cayu-app/integrations/http/__init__.py`.
- Dispatcher en `cayu-app/operations/opportunity_dispatch.py`.
- Worker nativo en `cayu-app/operations/opportunity_worker.py`.
- Adaptador de autorización SCC en `packages/opc_agents/src/opc_agents/scc_authorization.py`.
- Lectura posterior de tarea y artefactos con validación de correlación y hashes.

El dispatcher usa un identificador determinista, verifica digest e intent, reclama o recupera el envío y registra la identidad de ejecución CAYU antes de hacer visible la tarea al worker. Las pruebas unitarias conocidas cubren idempotencia y recuperación con dobles/fakes.

La evidencia E2E conocida del PR #32 demuestra autenticación HTTP de workload entre procesos, rechazo de token inválido y rechazo de replay. No demuestra todavía por sí sola el recorrido completo con SCC real + CAYU HTTP real + task store real + worker nativo en proceso separado + recibo durable + readback + recovery.

Por tanto:
- No rediseñar ni duplicar el dispatcher.
- No reintroducir el servidor HTTP histórico excluido.
- El siguiente control técnico, si continúa siendo necesario, es una prueba E2E integral sobre los entrypoints existentes, con stores reales de prueba y fallos inyectados.
- No activar producción ni declarar la cadena productiva hasta disponer de esa evidencia y de las aprobaciones correspondientes.

## 8.4 Estados de madurez y evidencia

Todo componente o flujo se clasifica usando estados separados:

- **Documentado:** propósito, límites y comportamiento descritos.
- **Implementado:** código o configuración presentes.
- **Integrado:** comunicación mediante interfaces explícitas.
- **Probado:** prueba ejecutada y resultado conservado; indicar si es unit, contract, integration o E2E.
- **E2E demostrado:** recorrido real de componentes y procesos relevantes, con evidencia y recuperación cuando corresponda.
- **Operacional:** operación, observabilidad, runbooks, respaldo, recuperación y manejo de incidentes demostrados.
- **Productizado:** usuarios, valor, despliegue, soporte, actualizaciones, licencias y operación comercial establecidos.
- **Aprobado para producción:** decisión SCC explícita para el alcance, entorno y versión exactos.

La escala de madurez L0–L5 documentada (Documented, Basic, Integrated, Governed, Operational, Productized) se conserva como clasificación complementaria. No se eleva un componente de nivel por inferencia.

# 9. Repositorios, PRs y documentos de referencia

Los PRs son referencias de trabajo, no prueba de que sus cambios estén fusionados. El estado se refresca al actualizar este documento.

| Referencia | Contenido | Estado conocido al corte |
|---|---|---|
| PR #1 | Catálogo OPC, definición de Ruta A y Ruta B, etapas y contratos | Abierto; rama `feature/opc-agent-catalog-v1` |
| PR #17 | Fundamento estratégico y portafolio | Abierto/draft |
| PR #18 | AI Software Factory Operating Standard y dirección/memoria | Abierto/draft |
| PR #23 | Preparación D3 vinculada a contexto SCC | Abierto/draft |
| PR #24 | Proveedor de identidad de desarrollo | Abierto/draft |
| PR #25 | Persistencia de decisiones de gobierno | Abierto/draft |
| PR #26 | GovernanceDecisionService y resolutores | Abierto/draft |
| PR #27 | Revisiones inmutables de recursos | Abierto/draft |
| PR #28 | Documentación y evidencia E2E | Abierto/draft |
| PR #29 | Workload identity y autenticación de lifecycle | Abierto/draft |
| PR #30 | Servicio de despliegue SCC aislado | Abierto/draft |
| PR #31 | Bootstrap de motor de una sola vez | Abierto/draft; evitar duplicar registro ya trasladado |
| PR #32 | Integración y evidencia E2E SCC-CAYU | Abierto/draft |

PR #7 y PR #13 se cerraron sin fusionar; sus piezas relevantes se absorbieron en la línea activa según el registro de integración. No se reabren como líneas paralelas. CAYU 0.27.0 y el servidor HTTP antiguo permanecen excluidos.

### Documentos canónicos de referencia

- `docs/strategy/README.md` — mapa estratégico.
- `docs/strategy/OPERATING_ARCHITECTURE.md` — límites SCC/CAYU/OpenCode y ownership de estado.
- `docs/strategy/PRODUCT_PORTFOLIO.md` — productos y secuencia.
- `docs/strategy/MATURITY_LEVELS.md` — niveles de madurez.
- `docs/strategy/ROADMAP.md` — roadmap estratégico.
- `docs/AI-SOFTWARE-FACTORY-OPERATING-STANDARD.md` — estándar normativo de producción de software.
- `docs/00-RUTA-COMPLETA-E2E-SCC-CAYU.md` — mapa técnico de integración y aceptación E2E.
- Documentos Ruta A: `STAGE_01_PRELIMINARY_STUDY.md`, `STAGE_02_PREINVESTMENT.md`, `STAGE_03_PRODUCT_BLUEPRINT.md`, `STAGE_04_FEASIBILITY.md`, `ROUTE_A_STAGES_05_10.md`.
- Documento Ruta B: `ROUTE_B_EXISTING_PRODUCT.md`.
- `MASTER-PROJECT-HANDOFF.md` — continuidad y decisiones del proyecto.
- `DOCUMENTATION-AND-EVIDENCE-INDEX.md` — navegación documental/evidencias, cuando esté disponible en la línea consolidada.

Este documento 00 gobierna la lectura y la continuidad. Los estándares especializados conservan su autoridad técnica en su dominio. Si dos documentos discrepan, se registra la discrepancia, se identifica el dueño del contrato y se resuelve mediante una decisión versionada; no se corrige silenciosamente uno copiando al otro.

# 10. Plan maestro de trabajo y evolución

El trabajo se organiza en paquetes de cierre y calificación. No implica que todo esté pendiente: cada paquete empieza por mapear la capacidad existente y solo interviene donde haya una brecha demostrada.

## P0 — Consolidación de la verdad del sistema

Objetivo: mantener una línea única y una descripción coherente del estado real.

- Vincular este documento desde README y el índice de documentación cuando se consolide la rama.
- Reconciliar PRs y ramas sin duplicar implementaciones ni sobrescribir trabajo único.
- Mantener el inventario canónico de capacidades, rutas, contratos, artefactos y pruebas.
- Registrar qué documentos son normativos, cuáles son históricos y cuáles han sido supersedidos.
- Asegurar que CAYU 0.27.0 y entrypoints antiguos no regresen a la línea activa.

**Salida:** mapa único y actualizado de arquitectura, fuentes de verdad, PRs, documentos y responsables.

## P1 — Verificación de funcionamiento de capacidades integradas

Objetivo: confirmar los puntos de conexión de lo ya implementado sin reconstruirlo.

- Verificar, con pruebas concretas, el recorrido de Memory Manager, Copilot, Project Director, Agent Selector, Prompt Director y QCID.
- Verificar el uso de contexto, Snapshot y digest en la preparación del encargo.
- Verificar que la clasificación seleccione Ruta A o B y conserve expedientes y decisiones separados.
- Verificar que las nueve etapas se conecten con la ruta aplicable y el estándar de 14 etapas.
- Verificar que UCE y la calculadora científica mantengan sus contratos y evidencias existentes.

**Salida:** matriz de conexión y pruebas por capacidad, con incidencias concretas; no nuevos módulos equivalentes.

## P2 — Cierre de la evidencia E2E SCC-CAYU

Objetivo: demostrar de extremo a extremo la cadena de autorización, despacho, ejecución y recibo mediante componentes canónicos.

- Reutilizar endpoint HTTP, dispatcher, task store, worker y adaptadores existentes.
- Ejecutar SCC y CAYU en procesos separados con bases temporales persistentes y secretos de prueba efímeros.
- Crear una autorización única ligada al Snapshot/digest exacto.
- Ejecutar el despacho gobernado, worker nativo y workflow de prueba.
- Verificar recibo durable, artefactos, hashes, identidad del ejecutor y readback.
- Inyectar fallos en fronteras de persistencia y demostrar recuperación sin duplicar autorización ni tarea.
- Ejecutar CI sobre el commit exacto y guardar logs, comandos, exit codes y resultados.

**Salida:** expediente E2E reproducible y reconciliado. Esta evidencia no autoriza por sí misma producción.

## P3 — Calificación integral de Ruta A y Ruta B

Objetivo: comprobar que las dos rutas funcionan como procesos de negocio y software, no solo como documentos.

- Para Ruta A: comprobar que estudios preliminares, mercado, preinversión, anteproyecto, factibilidad y plan de negocio producen expedientes con fuentes, supuestos, análisis y decisiones trazables antes del desarrollo.
- Para Ruta B: comprobar que diagnóstico inicial es de solo lectura, que las decisiones de intervención se justifican y que los cambios B5 se vinculan y verifican en B6.
- Comprobar que ambas rutas utilizan el mismo SCC y CAYU, con expedientes y criterios propios.
- Comprobar selección de especialistas según etapa, riesgos y competencias; no un equipo fijo.
- Comprobar que QCID participa y que la aceptación es independiente.

**Salida:** pruebas de ruta completa con entregables reales y criterios de aceptación. No equiparar un contrato de evaluación estratégica con un estudio de mercado ejecutado.

## P4 — Aceptación integral de la AI Software Factory

Objetivo: demostrar que la fábrica produce un producto útil, seguro y mantenible.

- Ejecutar la calculadora científica por la ruta completa que corresponda, incluidos estudios previos y aprobación.
- Mantener requisitos, arquitectura, código, pruebas, revisión independiente, artefactos y decisiones correlacionados.
- Registrar métricas reales de tiempo, coste, consumo, calidad, rework y reproducibilidad.
- Aceptar el producto mediante SCC, no por declaración del agente o estado COMPLETED de CAYU.
- Repetir el proceso con un producto o cambio de naturaleza materialmente distinta para demostrar reutilización de la fábrica.

**Salida:** dos expedientes de aceptación que acrediten que el proceso es repetible y no específico de la calculadora.

## P5 — Operación, fiabilidad y endurecimiento

Objetivo: demostrar que la empresa puede operar de forma sostenida.

- Seguridad, identidad, mínimo privilegio, secretos y aislamiento.
- Observabilidad, métricas, logs, trazas y retención.
- Backup, restore, recuperación, idempotencia, rollback y continuidad.
- Pruebas de concurrencia, carga, fallos y regresión.
- Gestión de incidentes, runbooks, soporte y mantenimiento.
- Control de versiones, dependencias, actualizaciones y compatibilidad.
- Coste por resultado aceptado y utilización de recursos.
- Validación independiente de mejoras y optimizaciones.

**Salida:** evidencia de operación y recuperación, no solo configuración o documentación.

## P6 — Pilotos verticales y productización

Objetivo: llevar la plataforma a soluciones con usuarios y valor medible.

Orden de evaluación:
1. OPC AI Operating System.
2. ARE Project Intelligence.
3. Urban Intelligence.
4. WebAR Station Management.
5. AI Research Operations.

La secuencia se podrá ajustar por demanda y valor comprobados. Cada piloto requiere usuarios, problema, alcance, economía, riesgos, soporte y criterios de aceptación. No se declara oportunidad comercial validada sin evidencia de mercado.

**Salida:** pilotos aceptados y decisión fundada de productizar, iterar o descartar.

# 11. Criterios de aceptación de empresa de calidad mundial

La meta se considerará alcanzada progresivamente cuando exista evidencia repetible de que SCC-CAYU:

- comprende y clasifica correctamente solicitudes nuevas y sistemas existentes;
- realiza investigación, mercado y factibilidad con fuentes y supuestos trazables;
- produce requisitos, arquitectura y planes aprobados;
- selecciona especialistas competentes sin duplicación innecesaria;
- ejecuta por CAYU 0.28.0 con OpenCode y capacidades autorizadas;
- mantiene una sola autoridad de gobierno y una sola cadena de autorización;
- verifica código, integración, seguridad, datos, rendimiento y experiencia según el riesgo;
- separa ejecución de revisión y aceptación;
- entrega artefactos reproducibles y documentación útil;
- recupera operaciones interrumpidas sin duplicar efectos;
- mantiene memoria institucional y continuidad de proyectos;
- mide calidad, tiempos, costes, defectos, rework y fiabilidad;
- aprende y mejora sin alterar políticas ni producción fuera del gobierno SCC;
- opera y soporta productos con responsabilidades, runbooks y controles;
- demuestra valor a usuarios y viabilidad económica antes de comercializar.

No se define un umbral universal de calidad o rendimiento sin una línea base y un perfil de producto. Cada producto establece sus propios objetivos medibles.

# 12. Protocolo de actualización de este documento

Este documento es vivo. Se actualiza cada vez que se produce un cambio material en arquitectura, capacidad, ruta, contrato, PR, prueba, decisión o estado de madurez.

## 12.1 Cuándo actualizar

Actualizar cuando:
- se integra o modifica una capacidad;
- se ejecuta una prueba relevante o CI;
- se demuestra una integración o E2E;
- se corrige una incidencia con causa confirmada;
- cambia el estado de un PR o rama;
- se aprueba una decisión de arquitectura, alcance o producto;
- se acepta o rechaza un entregable;
- se identifica una brecha, riesgo o duplicado;
- se completa una fase o se modifica su criterio de salida.

## 12.2 Campos mínimos de cada actualización

Toda afirmación técnica nueva debe registrar:
- fecha y zona horaria;
- área, ruta, etapa o capacidad afectada;
- estado anterior y estado nuevo;
- motivo del cambio;
- repositorio, rama, PR y commit/SHA;
- archivos/contratos afectados;
- pruebas ejecutadas, comando y entorno;
- resultado exacto y evidencia enlazada;
- límites conocidos y lo que la prueba no demuestra;
- decisión SCC o autorización requerida;
- siguiente acción concreta, solo si existe una brecha real.

## 12.3 Registro de cambios

| Versión | Fecha | Cambio | Evidencia/Referencia |
|---|---|---|---|
| 1.0.0 | 2026-12-23 | Creación de la línea rectora: visión empresarial, arquitectura, rutas, ciclo, capacidades, estado y plan de evolución | PR #1, #17, #18, #23–#32 y documentos enlazados |

Las actualizaciones se agregan como nuevas entradas. No se borran resultados históricos ni se sustituyen pruebas fallidas por resultados nuevos; se registra la corrección y la nueva ejecución.

## 12.4 Regla de no regresión documental

- No volver a presentar capacidades confirmadas como implementadas por el propietario como pendientes de construcción.
- No afirmar integración, E2E, operación o producción sin evidencia correspondiente.
- No reabrir decisiones ya resueltas sin un hecho nuevo que justifique revisarlas.
- No crear planes alternativos que dupliquen los contratos canónicos.
- No actualizar porcentajes globales por intuición.
- No convertir una hipótesis en causa raíz.
- No borrar evidencias fallidas: forman parte de la trazabilidad.
- Al retomar trabajo, leer primero este documento y después únicamente los documentos técnicos de la fase que se vaya a tratar.

# 13. Orden de trabajo para cada nueva sesión

1. Leer este documento completo.
2. Actualizar el estado de ramas, PRs y commits que afecten al objetivo activo.
3. Identificar la fase y el criterio de salida vigente.
4. Recuperar el expediente técnico específico sin repetir auditorías ya concluidas.
5. Separar hechos, declaraciones del propietario, inferencias e hipótesis.
6. Ejecutar únicamente verificaciones necesarias para la siguiente decisión.
7. Reutilizar los componentes canónicos; no crear equivalentes.
8. Registrar resultados y actualizar este documento.
9. Detenerse ante una decisión que requiera autorización humana o SCC.
10. Mantener PRs sin merge y ejecución no productiva hasta recibir autorización explícita.

---

# 14. Declaración final de dirección

SCC-CAYU no debe seguir creciendo como una colección de proyectos, agentes, frameworks y módulos desconectados. Debe funcionar como una sola organización con responsabilidades claras, gobierno único, motor operativo único, rutas de producción definidas, calidad independiente y evidencia persistente.

La estrategia aceptada es **consolidar y hacer funcionar lo que ya existe**. El trabajo futuro no se medirá por la cantidad de código nuevo, sino por la cantidad de brechas reales cerradas, integraciones demostradas, productos aceptados y resultados operativos verificables.

Este documento es la referencia inicial para continuar hasta lograr una empresa de software de calidad mundial.
