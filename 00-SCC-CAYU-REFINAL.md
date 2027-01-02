# Reconciliación de vigencia — 2027-01-01

> Este bloque prevalece sobre las cabeceras y declaraciones de vigencia fechadas anteriormente en el cuerpo histórico. No reescribe ni elimina el registro histórico.

- **Repositorio:** `YvanCastilloQuezada/SCC-CAYU`
- **PR de integración vigente:** [#82](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/82), abierto y Draft; no fusionado.
- **Rama vigente:** `feat/p1-p10-world-class-foundation`.
- **HEAD verificado antes de esta actualización documental:** `1cc403217a0cd275d6b601e55b4bef31149a1ea7`.
- **Autoridad de gobierno:** SCC.
- **Motor operativo y dependencia efectiva:** CAYU **0.37.0**, confirmado en `cayu-app/pyproject.toml` y `cayu-app/uv.lock`. La versión `0.1.0` de `cayu-app` es la versión del proyecto integrador, no la del motor.
- **E2E empresarial:** NO ACEPTADA. La integración de capacidades y los gates CI no sustituyen la corrida completa con evidencia en el mismo SHA.
- **Producción:** NO HABILITADA. PR Draft; no hay autorización de merge ni de despliegue productivo.

**Tratamiento de referencias antiguas:** las menciones a CAYU 0.28.0, PR #1/#63, `feature/opc-agent-catalog-v1` y SHAs anteriores que aparecen en el cuerpo se conservan como historial de decisiones y ejecuciones. No describen la línea vigente ni deben usarse para comandos, pins o decisiones actuales. El pin actual 0.37.0 no implica que la recuperación activa con `TaskCreationOperation` esté automáticamente aceptada; se debe demostrar con pruebas contractuales y E2E.

---

## Estado consolidado de capacidades — 2026-12-27

> **Declaración vigente de implementación e integración.** Esta sección es la referencia de estado para la raíz del repositorio y prevalece sobre fotografías históricas que sigan describiendo componentes ya integrados como si fueran módulos aislados. “Implementado e integrado” describe la presencia de código y su conexión arquitectónica/funcional; no equivale automáticamente a aceptación E2E ni a habilitación productiva.

| Capacidad | Estado de implementación | Límite de aceptación que se mantiene |
|---|---|---|
| Memory Manager y memoria de proyectos | **Implementado e integrado** | Validar recuperación/persistencia en el recorrido E2E y tras reinicio. |
| Copilot | **Implementado e integrado** | Verificar composición de deployment y sesión conversacional en el despliegue objetivo. |
| Project Director | **Implementado e integrado** | La dirección no sustituye las decisiones ni autorizaciones SCC. |
| Agent Selector / Agent Director | **Implementado e integrado** | La selección debe quedar ligada a catálogo, encargo, manifiesto y asignación autorizada. |
| Prompt Director | **Implementado e integrado** | Verificar digest, versión y consumo del manifiesto en el dispatch real. |
| QCID | **Implementado e integrado** | La evaluación/aceptación debe consumir evidencia real y mantener revisión independiente. |
| Project Director — optimización de nueve pasos | **Implementado e integrado** | El expediente debe conservar los nueve pasos, supuestos, autorización requerida y resultado posterior. |
| Rutas A/B/C | **Implementado e integrado, con propósitos distintos** | A, B y C no son variantes intercambiables: cada ruta se selecciona según el tipo de encargo y conserva su contrato, secuencia y gates propios. La aceptación E2E común sigue pendiente. |
| Discovery y evaluación de inversión | **Implementado e integrado** | La decisión de inversión sigue siendo distinta de la autorización de ejecución. |
| SCC Governance | **Implementado e integrado** | Identidad humana productiva y políticas contextuales siguen sujetas a aceptación de deployment. |
| CAYU 0.28.0 | **Implementado e integrado** | Único motor operativo; verificar runtime y worker en procesos independientes. |
| Model Registry V3–V6 | **Implementado e integrado** | Verificar selección efectiva y consumo por Agent Selector/Prompt Director/CAYU; no crear otro registry. |
| Snapshot, autorización e identidad HMAC | **Implementado e integrado** | Una autorización original ligada al Snapshot/digest exactos; identidad verificada por SCC. |
| Despacho nativo y recibo v2 | **Implementado e integrado** | TaskCreationOperation está conectado al despacho de oportunidad; falta acreditar la cadena completa y su readback E2E. |
| Ejecución empresarial SCC → CAYU → SCC | **Implementada e integrada como flujo de sistema** | **E2E integral todavía no aceptada:** falta una corrida reproducible con SCC HTTP, CAYU HTTP, worker nativo, ArtifactStore, recibo/readback, reconciliación y recovery sin duplicados. |

### Regla de lectura del estado

- No volver a tratar las quince capacidades como quince diseños pendientes ni crear implementaciones paralelas.
- El trabajo restante es cerrar wiring específico, pruebas de integración y aceptación E2E; corregir código solo donde una prueba o inspección actual demuestre una brecha.
- Los tests escritos, CI de otro SHA, mocks y pruebas unitarias no se presentan como E2E real.
- Producción continúa separada de la aceptación de integración; no habilitarla por cambiar esta documentación.
- SQLite es la persistencia prevista; no introducir PostgreSQL ni una segunda base de gobierno.
- SCC conserva autoridad de gobierno y CAYU 0.28.0 es el único motor operativo.

---

# 00 — SCC-CAYU REFINAL
## Documento rector vivo: empresa, arquitectura, estado y plan integral de evolución

**Identificador:** SCC-CAYU-00  
**Versión:** 1.6.0  
**Fecha de actualización:** 2026-12-27  
**Estado:** documento rector vivo; edición 1.6.0 — secuencia normativa de ingreso, estudios previos, decisión y ejecución  
**Repositorio:** `YvanCastilloQuezada/SCC-CAYU`  
**Rama de integración:** `feature/opc-agent-catalog-v1`  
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

# 4. Organización empresarial y fábrica de software

SCC representa una organización empresarial permanente y, dentro de ella, las capacidades de producción de software. No es solo un servicio técnico de autorizaciones. Las áreas se modelan como mandatos, responsabilidades, autoridad, procesos, indicadores, recursos y rutas de escalamiento; no se crea un microservicio ni un agente permanente por cada cargo.

## 4.1 Áreas empresariales permanentes

1. **Dirección General:** estrategia, objetivos, portafolio, prioridades, decisiones ejecutivas y rendición de cuentas.
2. **Chief of Staff / Coordinación Ejecutiva:** seguimiento de prioridades y acciones inter-área; no sustituye al Project Director.
3. **Operaciones / COO:** procesos administrativos y operativos, capacidad, productividad, niveles de servicio y coordinación de recursos.
4. **Finanzas / CFO:** presupuestos de negocio y proyecto, flujo de caja, previsiones, rentabilidad, riesgo financiero y reportes.
5. **Contabilidad / Controller:** registros, conciliaciones, cuentas por pagar/cobrar, controles y evidencia tributaria/financiera, conforme a requisitos profesionales y legales locales.
6. **Administración:** gestión documental, contratos, registros de proveedores y soporte organizacional.
7. **Logística y Compras:** requerimientos, cotizaciones, proveedores, solicitudes y autorizaciones de compra, activos e inventario.
8. **Recursos Humanos y Talento:** perfiles de competencia, capacidad, asignación, incorporación y desempeño de recursos humanos y de IA.
9. **Legal y Cumplimiento:** obligaciones, revisión contractual/regulatoria y escalamiento a asesoría humana calificada.
10. **Tecnología y Sistemas de Información:** infraestructura, ciberseguridad, catálogo de modelos/runtime, administración de accesos y operaciones técnicas.
11. **Gestión de Proyectos y Operaciones de Entrega:** cartera, planificación, dependencias, calendario, costes, entregables, riesgos y aceptación.
12. **Divisiones técnicas:** arquitectura, ingeniería, software, urbanismo, paisajismo, investigación, diseño, construcción u otras especialidades requeridas por el portafolio.
13. **Calidad, Riesgo y Auditoría:** verificación independiente, evidencia, cumplimiento, incidentes y trazabilidad.

Los cargos de Finanzas, Contabilidad, Compras, Legal y otros roles no otorgan autoridad legal ni profesional por existir como perfiles de IA. Las decisiones reservadas a personas o profesionales habilitados siguen requiriendo la autoridad correspondiente.

## 4.2 Especialidades de la fábrica de software

Dentro de las áreas anteriores, la fábrica de software organiza responsabilidades especializadas:
- Gestión de Producto y Análisis de Negocio.
- Ingeniería de Requisitos.
- Arquitectura y Diseño de Software.
- Ingeniería y Desarrollo.
- Ingeniería de Integración.
- Ingeniería de Calidad y Pruebas.
- Seguridad, Privacidad y Cumplimiento.
- DevOps, Plataforma y SRE.
- Documentación y Experiencia de Desarrollo.
- Operaciones y Soporte.
- Calidad y Mejora Continua.

Las áreas permanentes no se confunden con los equipos de proyecto. Cada encargo forma un equipo multidisciplinario temporal según sus competencias, riesgo y alcance. Cada paquete de trabajo tiene un único responsable accountable, colaboradores, revisor independiente cuando corresponda, dependencias, alcance, evidencia y criterio de aceptación. No se convoca un roster fijo para todas las tareas.

## 4.3 Separación de autoridad y ejecución

- SCC mantiene estructura, políticas, delegaciones, autoridad empresarial, presupuesto, decisiones, memoria institucional, auditoría y aceptación.
- CAYU 0.28.0 coordina la ejecución operativa y administra tareas, workers, leases, workflows, recuperación y evidencia.
- OpenCode + ECC proveen capacidades especializadas de ingeniería dentro de permisos acotados.
- Finanzas de negocio/proyecto y límites de cómputo/runtime son dominios distintos; se relacionan para reportes, pero no se confunden.
- Ningún resultado exitoso de un agente constituye por sí solo aprobación financiera, contractual, legal o aceptación del proyecto.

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

## 6.2 Ruta A — Producto o software nuevo (12 fases)

| Código | Fase | Resultado obligatorio |
|---|---|---|
| A1 | Recepción y registro de necesidad | Encargo, patrocinador, problema inicial y contexto |
| A2 | Discovery de producto | Usuarios, problema, mercado, alternativas y evidencia |
| A3 | Prefactibilidad | Filtro comercial, técnico, legal, financiero y operativo |
| A4 | Factibilidad | Costos, beneficios, riesgos, recursos, arquitectura viable y escenarios |
| A5 | Decisión de inversión SCC | Decisión explícita: aprobar, rechazar, aplazar o piloto limitado |
| A6 | Definición de producto y requisitos | Alcance, reglas, requisitos funcionales/no funcionales y aceptación |
| A7 | Diseño UX/UI y arquitectura | Experiencia, datos, componentes, arquitectura y ADR |
| A8 | Seguridad, integración y estrategia de pruebas | Threat model, contratos, pruebas y diseño operativo |
| A9 | Revisión formal de diseño | Revisión especializada, hallazgos y resolución de bloqueantes |
| A10 | Especificación técnica y línea base | Design Package de 11 artefactos versionado y Snapshot/digest |
| A11 | Autorización SCC y ejecución CAYU | Autorización para el Snapshot exacto y ejecución controlada |
| A12 | Verificación, aceptación y operación | QCID, aceptación SCC, lanzamiento autorizado y operación |

La fase A5 no se sustituye por una recomendación de agentes. A11 no puede despachar un Snapshot distinto del autorizado. La calculadora científica piloto debe recorrer las fases aplicables; el piloto no exime de los controles de inversión, diseño, seguridad ni aceptación.

## 6.3 Ruta B — Producto o software existente (12 fases)

| Código | Fase | Resultado obligatorio |
|---|---|---|
| B1 | Recepción e identificación del activo | Mandato, propietario, límites y criticidad |
| B2 | Discovery e inventario de solo lectura | Repositorios, versiones, usuarios, datos, servicios y dependencias |
| B3 | Línea base as-is y evidencia | Arquitectura, comportamiento, pruebas, operación e incidentes |
| B4 | Diagnóstico de salud y deuda | Calidad, seguridad, mantenibilidad, deuda y riesgos priorizados |
| B5 | Prefactibilidad de intervención | Opciones iniciales, restricciones y viabilidad preliminar |
| B6 | Factibilidad y escenarios | Costos, beneficios, recursos, riesgos, migración y reversibilidad |
| B7 | Decisión SCC de intervención | Continuar, recuperar, mejorar, modernizar, transformar, reemplazar o cerrar |
| B8 | Requisitos y arquitectura to-be | Brechas, requisitos, ADR, compatibilidad y contratos |
| B9 | Diseño de migración, seguridad y pruebas | Datos, coexistencia, rollback, threat model y estrategia de pruebas |
| B10 | Revisión formal y línea base | Design Package, cambios autorizables y Snapshot/digest |
| B11 | Autorización SCC y ejecución CAYU | Cambios exactos autorizados, trazables y reversibles |
| B12 | Verificación, aceptación y operación | Regresión, integridad, QCID, aceptación y evolución |

B1–B3 son de solo lectura salvo autorización separada para acciones con efectos. Las siete etapas del documento especializado `docs/ROUTE_B_EXISTING_PRODUCT.md` se conservan como agrupaciones funcionales: B1–B3 cubren diagnóstico/descubrimiento; B4–B6 evaluación/viabilidad; B7 estrategia; B8–B10 arquitectura, diseño y línea base; B11 ejecución; B12 validación, aceptación y transferencia a operación. Esta correspondencia no crea una segunda ruta ni invalida los controles específicos del documento especializado.

## 6.4 Ruta C — Iniciativa híbrida (12 fases)

| Código | Fase | Resultado obligatorio |
|---|---|---|
| C1 | Recepción del encargo híbrido | Necesidad, activos existentes y capacidad nueva solicitada |
| C2 | Clasificación y partición de alcance | Workstreams nuevo, existente y compartido/interfaz |
| C3 | Discovery de la capacidad nueva | Usuarios, problema, mercado, alternativas y oportunidad |
| C4 | Diagnóstico as-is de activos existentes | Línea base, dependencias, datos, interfaces y riesgos |
| C5 | Prefactibilidad y factibilidad integradas | Viabilidad por workstream y viabilidad de integración |
| C6 | Decisión SCC de inversión/intervención | Decisión y condiciones diferenciadas por workstream |
| C7 | Requisitos y arquitectura integrada | To-be, límites, interfaces, datos, ADR y compatibilidad |
| C8 | Seguridad, migración, integración y pruebas | Threat model, contratos, coexistencia, rollback y pruebas |
| C9 | Revisión formal multidisciplinaria | Revisión cruzada de workstreams y resolución de bloqueantes |
| C10 | Design Package y línea base integrada | Artefactos, responsables, criterios y Snapshot/digest |
| C11 | Autorización SCC y ejecución CAYU | Ejecución gobernada por workstream y dependencias |
| C12 | Verificación, aceptación y operación | Aceptación diferenciada y del conjunto, transición y evolución |

Ruta C no es un tercer motor. Aplica discovery y factibilidad de Ruta A a la capacidad nueva, y diagnóstico/intervención de Ruta B a cada activo existente. Mantiene expedientes y criterios diferenciados por workstream, con un único paquete integrado y trazabilidad de interfaces.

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

# 7. Flujo operativo integrado — secuencia de ingreso, evaluación y ejecución

## 7.1 Principio de entrada

El usuario nuevo presenta su pedido al **Copiloto** desde el SCC-CAYU Cockpit o el canal conversacional habilitado. El usuario no tiene que conocer los componentes internos ni elegir agentes. Copilot es la puerta de entrada y coordinador conversacional; no es autoridad de gobierno, no aprueba inversión y no despacha ejecución por sí mismo.

Copilot entrega el pedido a SCC para su **registro administrativo**. El registro crea trazabilidad del encargo, pero no significa que la necesidad esté validada, que el proyecto haya sido aprobado, que exista una línea base de objetivos ni que se autorice trabajo productivo.

## 7.2 Secuencia normativa

1. **Recepción conversacional — Copilot.** Recibe la necesidad, problema, oportunidad o solicitud en los términos del usuario. Distingue hechos, hipótesis, preferencias, restricciones conocidas y datos faltantes. No fuerza al usuario a presentar requisitos o una solución cerrada.
2. **Registro administrativo — SCC.** Registra el encargo y su procedencia: solicitante/patrocinador declarado, fecha, canal, descripción original, responsable de seguimiento, estado y referencias iniciales. Conserva la solicitud original y su trazabilidad. Estado inicial: recibido/pendiente de evaluación; nunca aprobado por defecto.
3. **Recuperación de contexto — Memory Manager.** Recupera antecedentes pertinentes, decisiones, documentos, activos, restricciones y lecciones con procedencia y vigencia. Copilot presenta preguntas para resolver contradicciones o vacíos. No se inventan antecedentes.
4. **Dirección y clasificación preliminar — Project Director + SCC.** Project Director organiza el expediente inicial, identifica la clase de necesidad y propone ruta preliminar A, B o C. SCC conserva la autoridad sobre titularidad, mandato, límites y decisiones. La clasificación es provisional y puede cambiar con evidencia; Q es trabajo transversal de calidad/remediación, no una cuarta ruta equivalente.
5. **Discovery / estudios previos — Project Director y especialistas.** Investiga el problema y la necesidad real: usuarios, contexto, evidencia, causas, alternativas, situación actual, mercado cuando corresponda, restricciones, riesgos y valor potencial. No convierte la solución sugerida por el solicitante en requisito obligatorio sin contrastarla. Ruta B comienza con inventario y diagnóstico de solo lectura; Ruta C separa capacidad nueva y activos existentes.
6. **Prefactibilidad — equipo de evaluación.** Aplica filtros preliminares comercial, técnico, económico-financiero, legal/regulatorio, organizacional, operativo, seguridad y datos, según pertinencia. Compara alternativas y descarta temprano opciones inviables. Recomienda continuar, reformular, pilotear, aplazar o detener; no autoriza ejecución.
7. **Factibilidad — equipo de evaluación + Project Director.** Para las alternativas que superan prefactibilidad, desarrolla escenarios, costos, beneficios, recursos, dependencias, arquitectura viable, riesgos, cronograma de alto nivel, sostenibilidad y condiciones de éxito. Declara supuestos, incertidumbre, fuentes y confianza. No se confunde con diseño detallado.
8. **Decisión de inversión/intervención — SCC.** Con el expediente y la recomendación, SCC decide explícitamente: aprobar para definición, aprobar piloto limitado, devolver para completar, aplazar o rechazar. Registra decisión, autoridad, condiciones, presupuesto y alcance. Sin decisión favorable no se inicia la definición completa ni la ejecución productiva.
9. **Definición del encargo — Project Director.** Solo después de la decisión favorable se establecen objetivos verificables, resultados, alcance dentro/fuera, requisitos, indicadores, restricciones, criterios de aceptación, responsables e hitos. Los objetivos iniciales del usuario se conservan como intención/hipótesis y se refinan con evidencia; no se tratan como objetivos aprobados.
10. **Diseño y selección de solución — especialistas + Project Director.** Se desarrollan y comparan alternativas de producto/solución, requisitos, UX/UI, arquitectura, datos, integraciones, seguridad y pruebas. Se justifica la alternativa seleccionada con criterios explícitos y ADR cuando corresponda. Agent Selector propone perfiles y revisores independientes; Prompt Director prepara encargos versionados y acotados.
11. **Revisión formal, paquete de diseño y línea base.** Se revisan calidad, seguridad, factibilidad actualizada, costos, dependencias, operación, riesgos y criterios de aceptación. Se completa el Design Package aplicable y se fija Snapshot inmutable con digest. Hallazgos bloqueantes deben resolverse o recibir disposición SCC explícita.
12. **Autorización y despacho gobernado — SCC.** SCC autoriza el Snapshot y digest exactos, con identidad, alcance, motor y límites definidos. Agent Selector y Prompt Director preparan asignación y paquete de trabajo dentro de esa autorización. El despacho consume esa autorización; no crea otra ni amplía el alcance.
13. **Ejecución — CAYU 0.28.0.** CAYU reclama y ejecuta tareas mediante mecanismos nativos, workers y workflows, respetando autorización, identidad, fencing y límites. OpenCode y capacidades aprobadas realizan el trabajo técnico. No se habilitan efectos externos por la mera existencia de una tarea.
14. **Supervisión, verificación y aceptación — QCID + SCC.** Se contrastan entregables con criterios, Snapshot, autorización, intent, ejecutor, tarea, recibos y artefactos. QCID supervisa calidad; verificadores independientes evalúan evidencia. SCC acepta, rechaza o solicita corrección. La terminación de una tarea no equivale a aceptación.
15. **Operación, aprendizaje y continuidad — SCC + Project Director + Copilot + QCID.** Tras aceptación y autorización de release aplicable, el producto pasa a operación. Se miden resultados, incidencias, costos y valor; QCID alimenta lecciones y mejora. La replanificación crea revisiones versionadas.

## 7.3 Separación obligatoria de decisiones

| Concepto | Significa | No significa |
|---|---|---|
| Recepción | El usuario comunicó una necesidad | Problema validado |
| Registro SCC | Existe expediente trazable | Aprobación, inversión ni autorización |
| Clasificación preliminar | Ruta inicial de evaluación | Decisión definitiva |
| Discovery | Investigación y contraste de la necesidad | Aceptar la solución sugerida |
| Prefactibilidad | Filtro temprano de alternativas | Diseño detallado ni autorización |
| Factibilidad | Evaluación profunda de escenarios viables | Aprobación automática |
| Decisión SCC | Mandato explícito para avanzar o detenerse | Autorización de ejecución de cualquier versión |
| Definición | Objetivos, alcance y aceptación formalizados | Repetir sin contraste la solicitud inicial |
| Diseño | Solución seleccionada y especificada | Permiso para desplegar |
| Snapshot + autorización | Línea base exacta aprobada | Permiso para modificarla después |
| Ejecución CAYU | Trabajo dentro del alcance autorizado | Aceptación automática |

## 7.4 Reglas de transición y endurecimiento

- Cada transición declara entrada, responsable, evidencia mínima, salida, criterio de paso, motivos de devolución y autoridad de excepción.
- El expediente conserva solicitud original, revisiones, fuentes, supuestos, decisiones y responsables.
- La ruta puede revisarse si Discovery demuestra que la clasificación inicial era incorrecta; el cambio queda motivado y trazado.
- Los estudios previos son proporcionales al riesgo, costo, incertidumbre y reversibilidad. Ligereza no significa omitir controles críticos.
- No exigir objetivos de producto completamente definidos antes de Discovery. Sí se registra una intención inicial, que puede ser incompleta.
- La decisión de inversión SCC es distinta de la autorización de ejecución del Snapshot.
- La autorización se vincula a Snapshot/digest exactos. Cambios materiales requieren revisión y decisión según política.
- A/B/C conservan sus doce fases canónicas de las secciones 6.2–6.4. Este flujo las articula, no las sustituye.
- Las 14 etapas de AI Software Factory y gates G0–G11 se mapean sobre el flujo. No se describe enforcement runtime sin código y prueba que lo demuestren.
- Copilot, Memory Manager, Project Director, Agent Selector, Prompt Director y QCID atraviesan el ciclo según su responsabilidad; no son una cadena mecánica de llamadas.

## 7.5 Mapeo con el ciclo general y las rutas

| Flujo operativo | Ciclo general | Ruta A | Ruta B | Ruta C |
|---|---|---|---|---|
| Recepción y registro | 1. Recepción y continuidad | A1 | B1 | C1 |
| Contexto, clasificación y Discovery | 2. Investigación y clasificación | A2 | B2–B4 | C2–C4 |
| Prefactibilidad, factibilidad y decisión SCC | 2–3. Investigación / Definición | A3–A5 | B5–B7 | C5–C6 |
| Definición y diseño | 3–5. Definición / Planificación / Preparación | A6–A10 | B8–B10 | C7–C10 |
| Autorización y ejecución | 5–6. Preparación / Ejecución | A11 | B11 | C11 |
| Verificación, aceptación y operación | 7–9. Supervisión / Aceptación / Continuidad | A12 | B12 | C12 |

Este mapeo no afirma que todos los pasos estén automatizados. La madurez real se registra en la sección 8 y en evidencia de pruebas.

# 8. Estado consolidado: qué existe y cómo debe interpretarse

Esta sección registra el punto de partida conocido al 2026-12-23. Es un baseline que se actualiza con evidencia nueva. No es una declaración general de producción.

## 8.1 Capacidades que el propietario confirma como desarrolladas e integradas

Se consideran desarrolladas e integradas, y no se volverán a listar como pendientes de implementación:
- SCC/CAYU como separación de gobierno y operación.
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


### 9.1 Registro consolidado de integración SCC-CAYU — 2026-12-25

Este registro absorbe la continuidad de la revisión de rutas A/B y dependencias de integración. El documento rector es la única fuente de estado; los PR y sus CI conservan la evidencia primaria.

**Dependencia de ramas identificada en SCC-CAYU:** PR #1 (catálogo OPC y rutas) → PR #5 (worker gobernado) → PR #6 (consolidación SCC/CAYU) → PR #22 (contexto de ciclo de vida) → PR #23 (preparación de agentes). Son ramas apiladas, no PR independientes que puedan fusionarse directamente a `main`.

- PR #1: 358 commits, 90 archivos, draft/no mergeable al corte. Contiene catálogo OPC, contratos de Ruta A/B y worker de oportunidad. Su contenido no se integra como bloque.
- PR #5: depende de PR #1; CI SUCCESS run 50536148167 para el HEAD revisado.
- PR #6: depende de PR #5; CI SUCCESS run 51262851185 para el HEAD revisado.
- PR #22: depende de PR #6; CI SUCCESS run 51265006749 para el HEAD revisado.
- PR #23: depende de PR #22; CI SUCCESS run 51269505278 para el HEAD revisado.
- Los resultados CI acreditan exclusivamente los SHA ejecutados; no acreditan por sí mismos la integración de la cadena en `main` ni un E2E productivo.

La comparación revisada de la rama PR #6 con `main` mostró 213 rutas diferentes: 198 añadidas y 15 modificadas. Las 15 modificaciones afectan, entre otros, composition root, registro de agentes, almacenamiento, entorno local, HTTP, workers, políticas, tests y lockfile de CAYU. Por ello, la absorción debe hacerse por grupos coherentes, reconciliando cada modificación con la línea actual de CAYU 0.28.0 y el proveedor IK_llama; no se permite sobrescritura masiva.

**Reglas de integración:**
1. Mantener SCC como autoridad de gobierno y CAYU 0.28.0 como único motor operativo.
2. Reutilizar Project Director, Memory Manager, Copilot, Agent Selector, Prompt Director y QCID existentes; no crear equivalentes.
4. Conservar la distinción entre preparación, aprobación SCC, despacho CAYU, ejecución, artefacto/recibo y aceptación.
5. No llamar E2E al recorrido hasta acreditar worker real, persistencia, recibo, readback y recuperación correlacionados.
6. No fusionar automáticamente PR apilados ni ramas divergentes. Integrar selectivamente en una rama basada en `main`, con CI sobre cada commit propuesto.

**Estado de la revisión:** análisis estático de GitHub y CI publicada; no se ejecutaron pruebas nuevas ni se accedió a servidores locales. No se habilitó producción. Esta entrada reemplaza el documento de auditoría separado como registro de continuidad; la evidencia primaria permanece en los PR, commits y workflows enlazados.

### Documentos canónicos de referencia

- `docs/strategy/README.md` — mapa estratégico.
- `docs/strategy/OPERATING_ARCHITECTURE.md` — límites SCC/CAYU/OpenCode y ownership de estado.
- `docs/strategy/PRODUCT_PORTFOLIO.md` — productos y secuencia.
- `docs/strategy/MATURITY_LEVELS.md` — niveles de madurez.
- `docs/strategy/ROADMAP.md` — roadmap estratégico.
- `docs/AI-SOFTWARE-FACTORY-OPERATING-STANDARD.md` — estándar normativo de producción de software.
- `00-RUTA-COMPLETA-E2E-SCC-CAYU.md` — mapa técnico de integración y aceptación E2E.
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


---

# 15. Cómo preparar, iniciar y ejecutar SCC-CAYU

Esta sección describe los requisitos reales y los modos de ejecución. **No se debe confundir el arranque de CAYU con el arranque de toda la plataforma integrada.**

## 15.1 Componentes necesarios

| Componente | Necesidad | Función en ejecución |
|---|---|---|
| Ubuntu/Linux | Entorno de referencia | Sistema operativo de desarrollo y servidor |
| Python 3.14 | Recomendado y fijado como runtime de trabajo | Runtime Python del proyecto |
| uv | Obligatorio | Entornos, dependencias, lockfile y ejecución |
| Git | Obligatorio | Repositorio, ramas, commits y recuperación |
| CAYU 0.28.0 | Obligatorio | Motor operativo |
| SCC Governance | Obligatorio para trabajo gobernado | API, decisiones, identidad, autorización y auditoría |
| Proveedor/modelo de IA | Obligatorio para inferencia real; no para checks sin credenciales | Generación, análisis y tareas con modelos |
| Secretos de servicio | Obligatorios para servicios autenticados | Autenticación de operador y comunicación SCC↔CAYU |
| Almacenamiento persistente | Obligatorio para operación durable | Tareas, sesiones, estado SCC, artefactos y evidencias |
| Docker Engine + Compose | Opcional para ejecución contenerizada | Empaquetado, aislamiento y despliegue local |
| Node.js/npm | Solo para desarrollar o compilar la interfaz web | Build del frontend; no necesario para servir el frontend ya compilado |
| Playwright/Chromium | Solo para pruebas E2E de navegador | Smoke tests de la interfaz |

### 15.1.1 Requisitos de infraestructura

- CPU y RAM: dimensionar mediante mediciones de carga y concurrencia; no fijar un mínimo arbitrario.
- GPU: no es requisito para el core si se utiliza un proveedor remoto. Sí se necesita una GPU compatible si el modelo se ejecuta localmente; el modelo, runtime, VRAM y concurrencia deben validarse por separado.
- Red: acceso al proveedor de modelos y a servicios autorizados. En desarrollo, los servicios se mantienen en loopback. La exposición remota requiere TLS, autenticación, firewall y política de red.
- Disco: espacio para bases de datos, artefactos, logs, modelos locales y respaldos. No compartir ni borrar stores para resolver errores.
- Tiempo y sincronización: los servicios deben tener reloj sincronizado para expiración de credenciales, tokens, leases y auditoría.

## 15.2 Requisitos de configuración

### CAYU

La aplicación generada está en `cayu-app/` y fija la dependencia `cayu==0.28.0`. El scaffold inicial declara proveedor `neutral` y ejecución `none`: permite inspección, checks y evaluaciones sin credenciales, pero **no realiza inferencia real ni habilita ejecución de código**.

Antes de inferencia:
1. Inspeccionar `cayu-app/configuration/settings.py`, `cayu-app/configuration/providers.py` y `cayu-app/pyproject.toml`.
2. Elegir explícitamente un proveedor compatible.
3. Seguir la guía del proveedor generada por CAYU 0.28.0.
4. Configurar únicamente las variables que el código generado realmente lee.
5. Guardar credenciales en `.env` ignorado por Git o en un gestor de secretos.
6. Ejecutar una inferencia smoke real y guardar su evidencia.

No se debe inventar un nombre de variable, modelo o endpoint de proveedor.

### CAYU operador

Para `cayu serve` autenticado, el preset usa:
- `CAYU_OPERATOR_USERNAME`
- `CAYU_OPERATOR_PASSWORD`

El servidor sin `--dev` debe usar credenciales fuertes. `cayu serve --dev` es exclusivamente para desarrollo local confiable y loopback; nunca se expone a una red.

### SCC y comunicación entre servicios

La configuración del cliente de despacho SCC usa estos nombres de entorno en el código inspeccionado:
- `SCC_API_BASE_URL`
- `SCC_API_BEARER_TOKEN`
- `SCC_API_TIMEOUT_SECONDS`
- `SCC_API_ALLOW_INTERNAL_HTTP`
- `SCC_WORKLOAD_KEY_ID`
- `SCC_WORKLOAD_HMAC_SECRET`
- `SCC_WORKLOAD_ISSUER`
- `SCC_WORKLOAD_PRINCIPAL_ID`
- `SCC_WORKLOAD_MOTOR_ID`
- `SCC_WORKLOAD_TOKEN_AUDIENCE`

El endpoint de entrada de CAYU requiere `CAYU_SCC_DISPATCH_TOKEN`. El secreto HMAC de workload debe tener al menos 32 bytes y los cinco campos de identidad de workload deben configurarse juntos. HTTP remoto sin TLS está rechazado salvo opt-in interno explícito; no habilitar esa excepción en despliegues públicos.

El servicio SCC de despliegue localizado requiere:
- `SCC_DATABASE_PATH`: ruta absoluta a una base de datos persistente, no `:memory:`.
- `SCC_API_BEARER_TOKEN`: secreto de al menos 32 bytes.
- `SCC_WORKLOAD_TOKEN_KEYS`: objeto JSON no vacío con claves de workload.

**Límite importante:** el factory de despliegue SCC inspeccionado instancia `_UnavailableRuntime`. Por tanto, ese proceso puede exponer la superficie SCC configurada y fallar de forma cerrada, pero no constituye por sí mismo un adaptador de runtime productivo hacia CAYU. No se debe declarar el servicio integrado productivamente solo porque `/healthz` responda.

## 15.3 Preparación del repositorio local

Usar la copia canónica del repositorio dentro de `~/AGENT-COMPONENTS-LAB`; no clonar una segunda copia si ya existe. Antes de trabajar, comprobar rama, cambios locales, worktrees, respaldos y estado de los PRs.

Desde la raíz del repositorio:

```bash
git status --short --branch
git rev-parse HEAD
python3.14 --version
uv --version
git --version
```

La versión Python preferida es 3.14; el entorno del propietario utiliza Python 3.14.4. No actualizar el runtime, lockfile ni CAYU sin revisar compatibilidad y ejecutar las pruebas.

## 15.4 Modo 1 — Validar CAYU 0.28.0 sin arrancar servicios

Este es el primer modo recomendado después de preparar el entorno. No requiere proveedor real ni credenciales de modelo.

```bash
cd cayu-app
uv sync --locked
uv run --no-sync cayu version
uv run --no-sync cayu inspect --json
uv run --no-sync cayu check --fail-on warning --json
uv run --no-sync pytest -q
uv run --no-sync cayu eval run
```

Criterio de salida:
- versión exacta 0.28.0;
- lockfile consistente;
- inspección válida;
- cero warnings/errores en el check exigido;
- pruebas y evaluaciones terminadas con resultado conservado.

Una ejecución exitosa de estos comandos no prueba inferencia en vivo, integración SCC, persistencia tras reinicio ni aceptación productiva.

## 15.5 Modo 2 — Arrancar CAYU para desarrollo local

Después de validar y configurar el proveedor si se necesita inferencia:

```bash
cd cayu-app
uv run --no-sync cayu serve --dev
```

Abrir:
- Aplicación del agente: `http://127.0.0.1:8000/`
- Consola de desarrollo CAYU: `http://127.0.0.1:8000/cayu/`

Mantener el servicio ligado a loopback. No usar `--dev` en una máquina expuesta ni en un servidor público.

Para un servicio autenticado, configurar las credenciales de operador y ejecutar `uv run --no-sync cayu serve` sin `--dev`. Antes de exponerlo, verificar explícitamente bind, autenticación, TLS/proxy y firewall.

## 15.6 Modo 3 — Ejecutar CAYU mediante Docker Compose

Requisitos adicionales: Docker Engine y plugin Docker Compose.

Desde la raíz del repositorio:

```bash
cp .env.example .env
```

Editar `.env`, establecer contraseña fuerte y configurar el proveedor con las variables realmente utilizadas por la aplicación. No subir `.env` al repositorio.

Luego:

```bash
docker compose build
docker compose run --rm cayu app-check
docker compose up -d
docker compose ps
docker compose logs -f cayu
```

La publicación predeterminada es `127.0.0.1:8000`, no una interfaz pública. El volumen `cayu_data` se monta en `/opt/cayu/data`, donde el preset configura `data/cayu.db`. Antes de cualquier despliegue real se debe ejecutar y probar backup/restore de la base y de los artefactos; no basta con que el volumen exista.

Para detener el servicio:

```bash
docker compose down
```

No usar `docker compose down -v` como limpieza rutinaria: elimina volúmenes persistentes. Solo borrar datos tras identificar su contenido, verificar respaldo y obtener autorización.

## 15.7 Modo 4 — Integración SCC ↔ CAYU

La integración gobernada no se inicia arrancando solo CAYU. Requiere ambos servicios, sus bases de datos y credenciales separadas.

Orden lógico:
1. Preparar y arrancar SCC Governance con base persistente, bearer de API y claves de workload.
2. Verificar su health y sus endpoints autenticados; no exponer credenciales ni bases de datos.
3. Preparar CAYU 0.28.0 con proveedor y almacenamiento persistente.
4. Configurar en CAYU la URL SCC, bearer de servicio, credenciales HMAC de workload y token de entrada CAYU.
5. Arrancar CAYU con su servidor autenticado; la ruta integrada vive bajo el router de la aplicación, no en el servidor HTTP histórico excluido.
6. Crear o recuperar en SCC el Snapshot, digest, autorización e intent exactos.
7. Enviar la solicitud por el endpoint CAYU gobernado existente.
8. Ejecutar el worker nativo de CAYU y verificar readback, recibo, artefactos y correlación en SCC.
9. Ante estado incierto, reconciliar; no volver a autorizar ni reenviar a ciegas.

**No hay que arrancar un segundo worker HTTP, segundo dispatcher o servidor histórico.** El código inspeccionado conecta el endpoint `/app/internal/scc/opportunity-evaluations` con `submit_opportunity_evaluation()`, el task store nativo y el worker de CAYU. El estado exacto de despliegue de esa ruta debe confirmarse en el commit/PR que se ejecute.

### Estado real del arranque integrado al corte

- El README de `main` contiene el quick start de CAYU y todavía califica el contrato SCC–CAYU como propuesto/no implementado.
- La rama de integración del PR #32 contiene el servicio SCC, identidad de workload, cliente de despacho y ruta de CAYU.
- La prueba cross-process conocida valida transporte/autenticación de workload, token inválido y replay. No equivale a E2E completa con worker nativo, recibo durable y recuperación.
- El servicio SCC de despliegue inspeccionado usa `_UnavailableRuntime`; no es el runtime integrado productivo.
- No se ha verificado un único comando/launcher supervisor que levante, ordene, supervise y recupere SCC + CAYU + workers. No inventar uno ni lanzar servicios en un orden arbitrario.

Por eso, a la fecha de esta versión, los modos 1–3 tienen instrucciones de ejecución en el repositorio. El modo 4 tiene contratos, código y un orden de arranque definido, pero su procedimiento reproducible completo debe quedar validado con la E2E integral antes de llamarse arranque productivo.

## 15.8 Comprobaciones de salud y aceptación

| Capa | Comprobación | Qué demuestra | Qué no demuestra |
|---|---|---|---|
| Instalación | `uv run --no-sync cayu version` | Versión instalada | Integración o inferencia |
| Scaffold | `cayu inspect --json` | Manifiesto y estructura | Comportamiento correcto |
| Configuración | `cayu check --fail-on warning --json` | Consistencia del proyecto | Proveedor en vivo |
| Calidad | `pytest` y `cayu eval run` | Pruebas/evaluaciones ejecutadas | E2E de servicios |
| Modelo | Inferencia smoke real | Conectividad y respuesta del proveedor | Calidad general del producto |
| Persistencia | Reinicio y readback | Conservación de estado | Recuperación ante todos los fallos |
| Gobierno | Prueba de autorización y side-effect gate | Efecto bloqueado sin aprobación | Aceptación productiva global |
| Integración | SCC HTTP + CAYU HTTP + worker real | Flujo entre servicios | Operación sostenida |
| Recuperación | Fallos inyectados y reconciliation | Idempotencia y continuidad probadas | Resiliencia ante cualquier desastre |
| Producción | Seguridad, backup/restore, monitoreo y aprobación SCC | Alcance productivo específico | Calidad universal de todos los productos |

Guardar por ejecución: commit SHA, versiones, entorno, comando, código de salida, logs, IDs de operación/tarea, resultado y limitaciones.

# 16. Absorber, integrar y retirar rezagos

La instrucción de evolución es **absorber e integrar primero; retirar después lo que ya no aporta**. No se deben conservar implementaciones paralelas solo por precaución, ni borrar antes de asegurar la transferencia.

## 16.1 Procedimiento obligatorio

1. **Inventariar:** identificar el componente, sus rutas, imports, entrypoints, procesos, configuración, datos, tests, dependencias, ramas y consumidores.
2. **Determinar propiedad:** decidir si la función pertenece a SCC, CAYU, OpenCode o a un adaptador especializado. Aplicar el límite de autoridad.
3. **Elegir destino canónico:** localizar la implementación nativa o integrada que debe conservarse.
4. **Comparar cobertura:** identificar comportamiento único, contratos, datos, compatibilidad y pruebas que deban migrarse.
5. **Absorber:** mover únicamente la lógica o datos necesarios al dueño canónico; conservar procedencia y trazabilidad.
6. **Integrar:** conectar mediante interfaces públicas y contratos versionados; no copiar internals ni crear una capa paralela.
7. **Probar:** unit, contract, integration, E2E y regresión según el impacto.
8. **Migrar consumidores:** actualizar imports, configuración, documentación, scripts, CI, servicios y referencias.
9. **Observar:** confirmar que la ruta canónica recibe el tráfico/trabajo esperado y que no hay consumidores del rezago.
10. **Retirar:** eliminar el duplicado, entrypoint, dependencia o configuración obsoleta cuando la evidencia demuestre que ya no tiene consumidores ni datos únicos.
11. **Registrar:** dejar constancia de qué se absorbió, destino, prueba, SHA y elementos retirados.

## 16.2 Qué se retira y qué no

Retirar:
- CAYU 0.27.0 y sus entrypoints, dependencias y artefactos operativos asociados de la línea activa; la cuarentena es una restricción de exclusión, no una versión alternativa. La evidencia histórica de Git puede conservarse, pero no se copia ni ejecuta en la línea activa;
- duplicados de motores, dispatchers, workers, stores, registries, routers o ciclos;
- entrypoints históricos sustituidos por rutas activas;
- dependencias que ya no se importan ni son requeridas;
- scripts y configuraciones que invocan rutas obsoletas;
- documentos contradictorios que hayan sido reemplazados, conservando un enlace o nota de supersedencia cuando aporte contexto;
- copias redundantes una vez confirmada la implementación canónica.

No retirar sin una revisión explícita:
- datos de negocio o ejecución;
- bases SQLite/PostgreSQL, artefactos y recibos;
- credenciales, claves y material de recuperación;
- cambios locales no comprometidos;
- trabajo único en ramas/worktrees;
- backups y evidencia histórica;
- componentes externos que todavía tengan consumidores activos.


## 16.3 Criterio para eliminar un rezago

Un rezago se puede eliminar solo si se demuestra:
- función absorbida por un destino canónico;
- cobertura de comportamiento preservada;
- consumidores migrados o inexistentes;
- datos únicos migrados o respaldados;
- pruebas de regresión aprobadas;
- rollback o recuperación razonable;
- ausencia de referencias activas;
- decisión registrada.

La meta es **una implementación canónica por responsabilidad**, no un museo de versiones antiguas.

# 17. Registro de cambios actualizado

| Versión | Fecha | Cambio | Evidencia/Referencia |
|---|---|---|---|
| 1.0.0 | 2026-12-23 | Visión empresarial, arquitectura, rutas, ciclo, capacidades, estado y plan de evolución | PR #1, #17, #18, #23–#32 |
| 1.1.0 | 2026-12-23 | Requisitos, configuración, modos de arranque, comandos de validación, ejecución local/Docker, límites del arranque SCC↔CAYU y política de absorción/eliminación de rezagos | README, OPERATIONS, ACCEPTANCE, SECURITY, compose.yaml, CAYU 0.28.0 pyproject, PR #32 y código SCCDispatchClient |
| 1.2.0 | 2026-12-23 | Integración normativa de estudios previos, Ruta A/B, 14 etapas/12 gates y precedencia documental | Rama docs/00-scc-cayu-refinal-20261223 |
| 1.3.0 | 2026-12-23 | Sincronización de ADR-0001/0002, registro de componentes, contrato lógico y mapeo upstream; auditoría de precedencia | PR #33, commits de fase 1 |


# 18. Integración normativa de rutas, estudios y ciclo de producción

Esta sección resuelve la precedencia entre los marcos de trabajo. No crea un flujo nuevo.

## 18.1 Precedencia

1. Este documento 00 es la fuente rectora para visión, arquitectura, responsabilidades, ciclo de nueve etapas, rutas A/B, organización de la fábrica, estado y dirección.
2. El estándar AI Software Factory (14 etapas / 12 gates) es el procedimiento especializado de producción de software. Se aplica dentro de Ruta A o Ruta B y del ciclo general; no los reemplaza.
3. Los contratos técnicos, ADR, pruebas y runbooks concretan interfaces y evidencia. No pueden redefinir por sí solos la autoridad SCC, el motor CAYU ni las rutas aprobadas.
4. Un documento antiguo que contradiga este documento queda subordinado y debe actualizarse o marcarse expresamente como histórico/supersedido. No se puede usar como descripción del estado vigente.

## 18.2 Rutas A, B y C: secuencias de doce fases

Las secuencias canónicas son las tablas A1–A12, B1–B12 y C1–C12 de la sección 6.2–6.4. Esta sección establece su correspondencia funcional con los expedientes especializados, no una secuencia alternativa.

- **Ruta A:** los estudios preliminares, preinversión, anteproyecto, factibilidad y plan de negocio previos quedan distribuidos en A1–A5. La definición, diseño, seguridad, revisión y baseline se realizan en A6–A10. La autorización/ejecución y aceptación/operación se realizan en A11–A12.
- **Ruta B:** el documento especializado de siete etapas se conserva como especificación de detalle. B1–B3 establecen recepción, discovery y línea base as-is; B4–B6 evalúan salud, viabilidad y escenarios; B7 registra la decisión SCC; B8–B10 establecen requisitos, arquitectura, seguridad, pruebas, revisión y baseline; B11 ejecuta cambios autorizados; B12 verifica, acepta y transfiere a operación.
- **Ruta C:** C1–C4 identifican el encargo, workstreams y evidencia nueva/existente; C5–C6 evalúan y deciden; C7–C10 definen arquitectura integrada, contratos, seguridad, pruebas, revisión y baseline; C11 ejecuta el alcance autorizado; C12 verifica y acepta tanto cada workstream como el resultado integrado.

Las fases de estudio, diagnóstico y definición no se omiten por disponer de prototipos o componentes existentes. La intensidad de evidencia y revisión se ajusta al riesgo, pero no se omite la autoridad SCC.

## 18.3 Design Package común y evidencias diferenciadas

Las tres rutas utilizan el Design Package común de once artefactos definido en 22.3 y los nueve controles críticos de 22.4. La diferencia no está en inventar paquetes o motores por ruta, sino en la evidencia:

- Ruta A: evidencia de problema, usuarios, mercado, oportunidad, factibilidad y arquitectura objetivo.
- Ruta B: evidencia as-is, deuda, incidentes, integridad de datos, dependencias, compatibilidad, migración y rollback.
- Ruta C: evidencia separada para la capacidad nueva, activos existentes y contratos compartidos/interfaz, más evidencia de integración del conjunto.

Cada artefacto debe tener owner, versión, estado, evidencia, revisiones y trazabilidad. La baseline y el Snapshot deben representar el paquete exacto que SCC autoriza.

## 18.4 Mapeo del estándar de fábrica y ciclo general

El estándar de AI Software Factory conserva sus 14 etapas especializadas y 12 gates G0–G11. Se mapea sobre las rutas A/B/C y el ciclo general de nueve etapas. El mapeo se realiza por propósito y evidencia, no por equivalencia numérica ni por creación de estados adicionales.

| Disciplina de fábrica | Ruta A | Ruta B | Ruta C | Ciclo general |
|---|---|---|---|---|
| Intake y discovery | A1–A2 | B1–B3 | C1–C4 | Recepción; investigación |
| Prefactibilidad/factibilidad | A3–A5 | B4–B7 | C5–C6 | Investigación; definición |
| Requisitos y planificación | A6 | B8 | C7 | Definición; planificación |
| Arquitectura y diseño | A7–A9 | B8–B10 | C7–C10 | Definición; preparación |
| Equipo y prompt design | A9–A10 | B9–B10 | C9–C10 | Preparación del encargo |
| Gobierno y autorización | A5/A11 | B7/B11 | C6/C11 | Preparación; autorización |
| Desarrollo e integración | A11 | B11 | C11 | Ejecución |
| Verificación | A12 | B12 | C12 | Supervisión y verificación |
| Release y operación | A12 | B12 | C12 | Aceptación y entrega |
| Evolución y aprendizaje | ciclo posterior A | ciclo posterior B | ciclo posterior C | Replanificación y continuidad |

Los gates son controles de decisión, no fases de ruta ni una máquina de estados adicional. El despacho consume la autorización SCC ya emitida para el Snapshot exacto; no crea una segunda autorización.

## 18.5 Capacidades transversales en todas las rutas

Memory Manager, Copilot, Project Director, Agent Selector, Prompt Director y QCID participan a lo largo del ciclo, con responsabilidades diferenciadas. No se crean instancias paralelas por ruta ni se implementan de nuevo. Cada expediente de Ruta A/B debe conservar la trazabilidad de su participación cuando afecte una decisión, selección, instrucción, revisión o aceptación.

# 19. Precedencia documental y canonización en la raíz

La raíz del repositorio contiene los documentos de primera lectura y gobierno. La documentación especializada puede permanecer agrupada por tema mientras se completa su migración, pero no puede competir con el documento rector ni presentarse como una autoridad alternativa.

**Documentos canónicos de raíz:**
- `00-SCC-CAYU-REFINAL.md` — documento rector único.
- `README.md` — puerta de entrada; resume el propósito y remite al documento 00.
- `ARCHITECTURE.md` — arquitectura y límites de responsabilidad, subordinado al 00.
- `GOVERNANCE.md` — autoridad, decisiones, autorizaciones y aceptación, subordinado al 00.
- `ROADMAP.md` — secuencia de evolución, subordinado al 00.
- `CHANGELOG.md` — historial de cambios.

Los documentos técnicos especializados se mantienen como especificaciones de apoyo, no como documentos rectores. Cuando un documento especializado contenga una afirmación histórica (“no implementado”, “no inspeccionado”, “pendiente”) que haya quedado superada por código o evidencia posterior, debe indicarlo en la cabecera, enlazar el expediente vigente y separar claramente la historia del estado actual. No se borra evidencia de cómo se llegó a la decisión.

## 19.1 Regla de actualización

Toda modificación de arquitectura, ciclo, rutas, responsabilidades, contratos o estado consolidado obliga a:
1. actualizar primero el documento 00;
2. actualizar los documentos raíz afectados en el mismo cambio lógico;
3. actualizar el documento técnico especializado afectado;
4. revisar README, enlaces y referencias cruzadas;
5. registrar versión, fecha, evidencia y cambio;
6. evitar crear documentos alternativos con el mismo propósito.

# 20. Changelog

### 1.2.0 — 2026-12-23
- Integración explícita y normativa de estudios preliminares y etapas A1–A10 de Ruta A.
- Desarrollo de los resultados y límites de B1–B7 de Ruta B.
- Mapeo de las 14 etapas y 12 gates del estándar de fábrica sobre Ruta A/B y el ciclo de nueve etapas.
- Precedencia documental y definición de los documentos canónicos de raíz.
- Política para corregir documentos históricos desactualizados sin perder evidencia ni conservar instrucciones contradictorias.


# 21. Auditoría de coherencia documental — 2026-12-23

## 21.1 Resultado de la sincronización

La edición 1.2.0 fue la base sometida a revisión; el resultado de esta fase queda incorporado en la edición 1.3.0 mediante una revisión de referencias y precedencia en la rama de documentación. Se mantiene un único documento rector en la raíz. Los documentos técnicos de `docs/` son especificaciones, ADR, benchmarks o registros especializados subordinados; no son documentos rectores alternativos.

Se reconciliaron las referencias de vigencia en:
- `docs/adr/ADR-0001-cayu-motor-scc-gobierno.md`: la decisión SCC gobierna/CAYU ejecuta permanece vigente; el aplazamiento inicial de Docker/integración completa queda identificado como histórico.
- `docs/adr/ADR-0002-e2e-acceptance.md`: el criterio mínimo del scaffold queda separado del criterio E2E actual SCC–CAYU.
- `docs/INSTALLATION-REGISTER-24-PRODUCTS.md`: el inventario del 21-12-2026 queda identificado como fotografía histórica, no como estado vivo ni prueba de integración.

ADR-0003 conserva el estado **Propuesto para adopción**; no se cambia a Aceptado sin decisión expresa del propietario. Los benchmarks conservan su función de evidencia experimental y no se convierten en especificaciones normativas.

## 21.2 Precedencia y regla para documentos auxiliares

1. Este documento 00 es la autoridad rectora de arquitectura, rutas, ciclo, responsabilidades y dirección.
2. Los documentos raíz de arquitectura, gobierno, roadmap, operaciones, seguridad, aceptación y selección de proveedores concretan materias específicas y deben enlazar esta edición.
3. Los ADR registran decisiones y su evolución; si una consecuencia histórica queda superada, se añade una nota de vigencia sin borrar el contexto original.
4. El expediente E2E define la evidencia técnica de aceptación y no puede declarar PASS sin ejecución reproducible.
5. Los registros de instalación y benchmarks son evidencia fechada. No deben describirse como estados actuales sin refrescar la fuente.

## 21.3 Resultado y límite

La sincronización documental de esta fase corrige los conflictos concretos detectados en ADR-0001, ADR-0002 y el registro de 24 productos. No equivale a certificar que cada archivo histórico de todo el repositorio está libre de contradicciones: la revisión debe continuar sobre los documentos auxiliares restantes y sus referencias cruzadas, sin reabrir capacidades ya integradas.

## 21.4 Changelog 1.3.0

- Alineación de ADR-0001 con la arquitectura y el despliegue SCC-CAYU actuales.
- Separación del criterio E2E histórico del criterio de aceptación cross-process vigente.
- Clasificación del registro de componentes como evidencia fechada, no estado en vivo.
- Registro explícito de precedencia y límites documentales.


## 12.1 Actualización de consolidación GitHub — 2026-12-25

La rama `consolidation/scc-cayu-canonical-20261225` parte de `main` y consolida la documentación rectora sin fusionar PRs históricos ni borrar ramas de evidencia.

- Se ratifica SCC como autoridad de gobierno y CAYU 0.28.0 como único motor operativo.
- Se ratifican las seis capacidades transversales y las nueve etapas como integradas según la matriz consolidada del propietario; no se reabren como tareas de implementación.
- La ausencia de SCC o Cockpit en el árbol de este repositorio no demuestra ausencia en el sistema distribuido: la arquitectura se verifica sobre los repositorios y contratos correspondientes.
- El selector de capacidades de CAYU es una primitiva de planificación; no equivale a autenticación SCC, dispatcher ni worker.
- La prueba HTTP de IK_llama valida el contrato de transporte con servidor simulado; no prueba inferencia local con GPU/modelo.
- Las pruebas de Human Review tenant isolation y workload identity conservan sus límites de alcance declarados; no se extrapolan a garantías productivas no demostradas.
- No se fusionan PRs, no se elimina código ni se declara CI aprobada por esta consolidación documental.

**Regla de absorción:** un cambio se integra una sola vez en la rama canónica; sus ramas de origen se conservan hasta comprobar que no contienen cambios únicos, dependencias activas ni evidencia que deba archivarse. La retirada de duplicados se registra en este documento con ruta, motivo y verificación de referencias.


## 21.5 Auditoría funcional de Ruta A, Ruta B y gobierno operativo — 2026-12-25

Se realizó una revisión en tres pasadas de los repositorios SCC y SCC-CAYU, contrastando código, contratos, PRs, dependencias y resultados CI publicados. El detalle y las decisiones están en [docs/INTEGRATION-AUDIT-ROUTES-A-B-20261225.md](docs/INTEGRATION-AUDIT-ROUTES-A-B-20261225.md).

Resultado principal:
- Las rutas A1–A10 y B1–B7, el comité mínimo ampliable, el catálogo de especialistas, la preparación gobernada, QCID y perfiles administrativos OPC existen en código/documentación de ramas de trabajo.
- Project Director conserva objetivos, planes versionados, tareas y dependencias; no se encontró evidencia suficiente de consumo continuo de eventos CAYU para seguimiento de hitos y desviaciones.
- Los perfiles administrativos OPC están definidos, pero no se acredita aún su conexión runtime completa a identidad, capacidades y permisos SCC.
- PR #23 acredita preparación de agentes y persistencia de evidencia para un HEAD concreto con CI SUCCESS; no acredita el recorrido completo lifecycle → dispatch → worker → artefacto → reconciliación.
- PR #1 contiene la línea amplia de comité/rutas/worker, pero está no mergeable y no debe integrarse como bloque.
- PR #32 aporta pruebas cross-process y de creación de tarea nativa; la CI SUCCESS citada corresponde a un commit anterior a los últimos tests añadidos.

La siguiente integración se hará por absorción selectiva y pruebas de recorrido. No se crearán motores ni directores paralelos. No se declara aceptación E2E ni se habilita ejecución productiva por esta auditoría.


# 22. Estándar canónico de diseño de software — 2026-12-25

**Este capítulo integra y sustituye la propuesta de estándar de diseño documentada durante esta sesión. Es la única fuente canónica de este tema.** No mantener otro archivo paralelo con el mismo estándar.

## 22.1 Propósito y límite de responsabilidades

SCC-CAYU convierte una necesidad en un producto viable, aprobado, técnicamente especificado, verificable y operable antes de despachar implementación a CAYU.

- **SCC gobierna:** oportunidad, inversión, alcance, requisitos, decisiones de arquitectura, riesgos, presupuesto, aprobaciones, autorizaciones y aceptación.
- **CAYU 0.28.0 ejecuta:** el paquete técnico aprobado, mediante sus tareas, workflows y workers nativos.
- CAYU no decide qué producto necesita el negocio ni sustituye el estudio de mercado, prefactibilidad, factibilidad o aprobación de inversión.
- Un documento o salida de agente no equivale a aprobación.
- La línea base aprobada es versionada e inmutable, ligada al Snapshot/digest y a la autorización SCC exacta.
- No crear managers, motores, ciclos de vida, dispatchers ni state machines paralelos. Reutilizar Project Director, Agent Selector, Prompt Director, QCID, Memory Manager, Copilot y gobierno SCC existentes.

## 22.2 Ruta completa desde la necesidad hasta la operación

La Ruta A para un producto nuevo sigue la secuencia obligatoria siguiente. Las fases de estudio y decisión de inversión preceden a la definición técnica detallada y al despacho de implementación. No se permite comprimir prefactibilidad, factibilidad y decisión SCC en una sola aprobación implícita.

### Fase 0 — Recepción de la necesidad
El cliente/propietario expresa el problema, resultado esperado y contexto. Copilot ayuda a aclarar la necesidad; Memory Manager recupera antecedentes y procedencia; Project Director organiza objetivo, restricciones, dependencias e incertidumbres. SCC registra el encargo, sponsor, autoridad, ownership y límites. Salida: mandato de discovery y plan de investigación. No autoriza inversión de desarrollo ni ejecución productiva.

### Fase 1 — Discovery del producto
Investigar usuarios/clientes, problema real, contexto de uso, mercado, competencia, alternativas (comprar, asociarse, construir o no hacer), propuesta de valor, experiencia de usuario, journeys, service blueprint e hipótesis de éxito. Usar entrevistas, observación, datos y prototipos de bajo costo cuando reduzcan incertidumbre. Registrar evidencia, fuentes, hipótesis, contradicciones e incertidumbres; distinguir hechos de supuestos. Salida: Product Brief y recomendación fundamentada de continuar, reformular o detener.

### Fase 2 — Prefactibilidad
Realizar un primer filtro proporcional comercial, técnico, financiero, legal, de seguridad y operativo. Identificar alternativas débiles, restricciones determinantes, dependencias críticas, orden de magnitud de costos/recursos y riesgos que podrían invalidar la oportunidad. No fabricar precisión: registrar rangos, fuentes, supuestos y confianza. Salida: matriz de prefactibilidad, alternativas descartadas con motivo, incertidumbres críticas y recomendación de pasar a factibilidad, reformular, aplazar o detener.

### Fase 3 — Factibilidad
Profundizar la evaluación de las alternativas viables: costos de desarrollo y operación/TCO, beneficios e ingresos/ahorros, escenarios y sensibilidad, arquitectura posible, datos e integraciones, madurez tecnológica, seguridad, privacidad, propiedad intelectual/licencias, regulación, recursos y competencias, calendario/ruta crítica, soporte, despliegue, mantenimiento, continuidad y sostenibilidad. Comparar tiempo, costo, calidad, riesgo y capacidad de operación; declarar supuestos, confianza y riesgos residuales. Salida: expediente de factibilidad con alternativa recomendada, presupuesto estimado, recursos, calendario, modelo operativo y condiciones de viabilidad.

### Fase 4 — Decisión de inversión de SCC
SCC decide explícitamente **aprobar, rechazar, aplazar o autorizar un piloto limitado**. La decisión identifica autoridad/decisor, evidencia revisada, alternativa seleccionada, alcance permitido, presupuesto/techo de gasto, calendario, condiciones, responsables, riesgos aceptados, criterios de salida y fecha de revisión. Un piloto debe tener límites de tiempo, costo, datos, usuarios y efectos; no equivale a autorización de desarrollo completo ni de lanzamiento. Si se rechaza o aplaza, no se pasa a especificación de producción. La aprobación de inversión habilita continuar el diseño; no sustituye la posterior aprobación formal del diseño ni la autorización exacta de ejecución.

### Fase 5 — Definición del producto y requisitos
Establecer resultados, alcance, usuarios, funcionalidades, exclusiones, reglas de negocio, prioridades, dependencias y criterios medibles de aceptación. Los requisitos no funcionales deben definir objetivo, contexto/carga, método de medición, responsable y punto de verificación: disponibilidad/SLO, latencia, throughput/concurrencia, RTO/RPO, durabilidad, seguridad, accesibilidad, portabilidad, mantenibilidad, observabilidad, costo y entornos según aplique. Incluir clasificación, propiedad, ciclo de vida y retención de datos, privacidad y compliance. Salida: baseline aprobable de requisitos funcionales y no funcionales, trazada a la necesidad y a las condiciones de inversión SCC.

### Fase 6 — Diseño UX/UI y arquitectura
Definir journeys, arquitectura de información, flujos, wireframes/prototipos, estados, interacción y accesibilidad. Diseñar contexto y componentes, dominios, datos, estados/transiciones, ownership, interfaces, APIs/eventos, despliegue, límites de confianza, atributos de calidad, alternativas y trade-offs. Considerar capacidad, resiliencia, backup y recovery. Salida: diseño UX/UI y arquitectura revisables, consistentes con requisitos y factibilidad aprobada.

### Fase 7 — Seguridad, integración y pruebas
Completar threat model (activos, actores, límites de confianza, entry points, amenazas/abuso, mitigaciones y riesgo residual); ADR de decisiones materiales; contratos de integración versionados (schemas, APIs/eventos, authN/authZ, scopes, timeouts, retries, idempotencia, orden, errores, compatibilidad y límites); estrategia de pruebas basada en riesgo (unitarias, componente, contrato, integración, sistema, E2E, regresión, carga, seguridad, accesibilidad y recuperación); y diseño operativo (ownership, SLI/SLO, telemetría, alertas, despliegue, rollback, backup/restore, DR, soporte, runbooks y costo). Salida: artefactos completos y verificables, con responsables y evidencia prevista.

### Fase 8 — Revisión formal del diseño
Especialistas de producto/negocio, arquitectura, ingeniería, integración, seguridad/privacidad, operaciones/SRE, finanzas/legal y QCID revisan el paquete según el riesgo. El Design Review Record registra identidades/roles, versiones, observaciones, severidad, disposiciones, excepciones, riesgos aceptados, decisión y fecha. Estados: Approved, Approved with conditions, Rework required, Rejected o Deferred. Todo hallazgo bloqueante debe resolverse y verificarse antes de aprobar; las condiciones tienen responsable y fecha. La aprobación no se infiere del silencio ni de la finalización de un agente.

### Fase 9 — Especificación técnica y línea base
Consolidar y congelar las versiones aprobadas de los once artefactos del Design Package. Descomponer el trabajo en paquetes/tareas con responsables, dependencias, secuencia, especificación técnica, interfaces/estados, Definition of Done, criterios de aceptación, entornos/datos/evidencias, operación/rollback, presupuesto y capacidades permitidas. Identificar el Snapshot exacto, su digest, versión, aprobadores y timestamp. La línea base es inmutable; un cambio material requiere análisis de impacto, nueva versión, decisión SCC y nuevo Snapshot/digest. Salida: Implementation Baseline inequívoca y lista para autorización.

### Fase 10 — Autorización SCC y ejecución CAYU 0.28.0
SCC verifica que la revisión de diseño y la línea base estén aprobadas, que el Snapshot/digest recibido sea exacto y que alcance, presupuesto, riesgos y condiciones sigan vigentes. SCC emite la autorización para ese alcance exacto. El dispatch consume esa única autorización; no solicita ni crea una segunda autorización. CAYU 0.28.0 recibe el encargo técnico aprobado y ejecuta mediante sus tareas, workers y workflows nativos. Tareas, identidad autenticada del ejecutor, recibos y artefactos deben quedar correlacionados con autorización, Snapshot y digest. CAYU no amplía el alcance por sí mismo.

### Fase 11 — Verificación, aceptación y operación
QCID y verificadores independientes contrastan resultados y evidencia con requisitos, pruebas y baseline; comprueban trazabilidad, seguridad, calidad, operación y riesgos. Los defectos bloqueantes se corrigen y vuelven a verificarse. SCC acepta o rechaza formalmente; la finalización de CAYU/agente no equivale a aceptación. Tras aceptación, SCC autoriza explícitamente el lanzamiento; se ejecuta despliegue controlado con rollback, monitoreo, soporte y ownership. La operación mide resultados, SLO, costo, adopción, seguridad e incidentes y alimenta replanificación y mejora continua.

**Regla de secuencia:** recepción → discovery → prefactibilidad → factibilidad → decisión de inversión SCC → definición/requisitos → UX/UI/arquitectura → seguridad/integración/pruebas → revisión formal → especificación/línea base → autorización SCC/ejecución CAYU → verificación/aceptación/operación. Un piloto autorizado es un encargo separado, limitado y trazable; no habilita automáticamente el desarrollo completo ni el lanzamiento.

## 22.3 Design Package único: once artefactos

| # | Artefacto | Contenido mínimo |
|---|---|---|
| 1 | Product Brief | Problema, usuarios, resultados, valor, evidencia, alcance, supuestos y alternativas |
| 2 | Requirements Specification | Requisitos funcionales/NFR, reglas, prioridad, aceptación y trazabilidad |
| 3 | UX/UI Design | Journeys, flujos, arquitectura de información, prototipos, interacción y accesibilidad |
| 4 | Architecture Design | Contexto, componentes, datos, despliegue, atributos de calidad, interfaces y trade-offs |
| 5 | ADR Register | Decisiones, contexto, alternativas, consecuencias, estado y supersession |
| 6 | Threat Model | Activos, límites, amenazas/abuso, mitigaciones y riesgo residual |
| 7 | Integration Contracts | Schemas/API/eventos, autenticación, errores, retries, idempotencia, compatibilidad y contract tests |
| 8 | Test Strategy | Niveles, cobertura por riesgo, entornos, datos, evidencia, gates y aceptación |
| 9 | Operational Design | SLI/SLO, observabilidad, despliegue, rollback, backup, recovery, soporte y costo |
| 10 | Design Review Record | Revisores, versiones, hallazgos, disposiciones, riesgos aceptados y decisión formal |
| 11 | Implementation Baseline | Paquete congelado, WBS/paquetes, especificación técnica, aceptación y vínculo Snapshot/digest/autorización |

Un archivo existente no se considera completo solo por existir. Cada artefacto debe tener owner, versión, estado, fuentes/evidencia, resultado de revisión y vínculos con requisitos, riesgos, decisiones y paquetes de trabajo. Se puede combinar documentación de bajo riesgo si todos los contenidos y revisiones siguen identificables; alto riesgo exige artefactos revisables en profundidad.

## 22.4 Nueve controles críticos obligatorios

1. **Product discovery y UX:** evidencia de usuario/problema, Product Brief y journeys validados; o justificación de no aplicabilidad.
2. **NFR:** objetivos medibles, contexto/carga, método y responsable de verificación.
3. **ADR:** decisiones materiales, alternativas, consecuencias y estado accepted/rejected/superseded.
4. **Threat modeling:** activos, trust boundaries, amenazas, mitigaciones y disposición de riesgo residual.
5. **Contratos de integración:** interfaces/schemas versionados, auth, errores, retries, idempotencia, compatibilidad y pruebas.
6. **Estrategia de pruebas:** mapeo requisito/riesgo-prueba, niveles, entry/exit criteria y revisión independiente.
7. **Operatividad desde diseño:** SLI/SLO, telemetría, ownership, runbooks, despliegue/rollback y backup/recovery.
8. **Aprobación formal:** revisores, autoridad, decisión, condiciones y versiones exactas.
9. **Trazabilidad integral:** necesidad → resultado → requisito → diseño/ADR/riesgo/contrato → paquete de trabajo → tarea/ejecución CAYU → test → evidencia → decisión/aceptación → resultado operativo.

Un control solo puede marcarse N/A con justificación y disposición de revisor autorizado; nunca por omisión silenciosa.

## 22.5 Aplicación por rutas

**Ruta A — Nuevo producto:** discovery de problema/usuario/mercado; prefactibilidad y factibilidad antes de comprometer inversión de desarrollo; Product Brief, requisitos y UX nuevos; arquitectura objetivo; once artefactos; aprobación formal; baseline congelada antes de CAYU.

**Ruta B — Producto existente:** diagnóstico inicial de solo lectura y baseline as-is; inspección de código, arquitectura, dependencias, datos, contratos, operación, usuarios, incidentes, seguridad y deuda; separar hechos de supuestos; evaluar continuar, reparar, modernizar, transformar, reemplazar o retirar; incluir migración, compatibilidad, integridad, rollback y coexistencia; conservar decisiones válidas y superseder por ADR cuando corresponda; mismo Design Package con arquitectura as-is/to-be.

**Ruta C — Híbrido:** para producto/capacidad nueva que modifica o depende de plataforma, subsistema, datos o interfaces existentes. Separar alcance en workstreams nuevo, existente y compartido/interfaz. Aplicar discovery/factibilidad de A a la propuesta nueva y diagnóstico/intervención de B a cada activo existente. Crear arquitectura, contratos, seguridad y trazabilidad cruzados; un Design Package coherente con evidencias y aceptación diferenciadas donde cambie el riesgo. Ruta C es clasificación híbrida, no tercer motor ni ciclo independiente.

## 22.6 Gates de control y handoff a CAYU

- G0 Intake aceptado: necesidad, sponsor, ownership y límites.
- G1 Discovery validado: problema, usuarios, mercado, alternativas y evidencia.
- G2 Prefactibilidad aprobada: primer filtro y descarte/reformulación de alternativas débiles.
- G3 Factibilidad concluida: costos/beneficios, arquitectura, recursos, calendario, operación y riesgos evaluados.
- G4 Decisión de inversión SCC: aprobar, rechazar, aplazar o autorizar piloto limitado; presupuesto y condiciones registrados.
- G5 Requisitos aprobados: alcance, reglas, NFR y aceptación medible.
- G6 Diseño completo: UX/UI, arquitectura, ADR, threat model, contratos, pruebas y operación.
- G7 Revisión formal aprobada: hallazgos bloqueantes cerrados y decisión registrada.
- G8 Implementation Baseline congelada: once artefactos, paquetes y Snapshot/digest exactos.
- G9 Ejecución autorizada: SCC autoriza ese Snapshot; dispatch consume la autorización única y entonces CAYU ejecuta.
- G10 Verificación y aceptación: QCID/evaluadores y SCC confirman evidencia y aceptación.
- G11 Release/operación: autorización de lanzamiento, readiness, rollback, monitoreo, soporte y captura de resultados iniciales.

Los resultados, costos, calidad e incidentes posteriores al lanzamiento alimentan la etapa transversal de replanificación y continuidad y el ciclo QCID de mejora; no constituyen un gate G12 adicional. El estándar conserva exactamente doce gates: G0–G11. **Hard stop:** no dispatch de implementación completa antes de G4 (decisión de inversión cuando aplique), G7 (revisión formal aprobada), G8 (baseline congelada) y G9 (autorización SCC exacta). Un piloto/prototipo previo solo puede ejecutarse como encargo separado, con alcance, tiempo, costo, datos, usuarios y efectos limitados, autorización SCC explícita y criterios de salida; no implica aprobación productiva ni inversión completa.

## 22.7 Control de cambios

Cambio material si altera resultado, alcance, requisito/NFR, frontera de arquitectura, clasificación de datos, trust boundary, contrato, riesgo, presupuesto, calendario, despliegue o aceptación. Registrar solicitud; analizar impactos en requisitos, arquitectura, ADR, threat model, integración, pruebas, operación, costo y riesgo; identificar artefactos/paquetes afectados; obtener decisión SCC; emitir nueva versión/baseline y Snapshot/digest; despachar solo alcance autorizado; conservar vínculo con baseline supersedida y evidencia previa. Correcciones editoriales no materiales siguen versionado controlado sin reabrir inversión si no cambian significado/alcance.

## 22.8 Responsables existentes

- Copilot: elicita/aclara necesidad y coordina dentro de autoridad.
- Memory Manager: contexto, procedencia y continuidad.
- Project Director: objetivos, plan, dependencias, decisiones y coordinación de baseline.
- Agent Selector: especialistas y revisores según competencia.
- Prompt Director: instrucciones acotadas y versionadas desde paquete aprobado.
- QCID: calidad, evidencia, conformidad y mejora; no autocertifica.
- SCC: inversión, riesgos, diseño, alcance, autorización y aceptación.
- CAYU 0.28.0: ejecución autorizada y evidencia operativa nativa.

No crear un agente permanente por cada rol. Revisiones de alto riesgo requieren independencia; si no es posible, declarar conflicto y exigir revisión compensatoria.

## 22.9 Estado de adopción: norma documentada vs enforcement real

Este capítulo establece el estándar normativo. **No declara que el runtime ya genere, almacene, valide o bloquee automáticamente todos los artefactos y gates.** Las rutas A/B, las 14 etapas/12 gates de la fábrica, las nueve etapas y capacidades transversales ya están documentadas/confirmadas según el baseline vigente. La aplicación efectiva del estándar requiere evidencia concreta para:
- generación/versionado de artefactos por capacidades existentes;
- verificación de completitud en revisión de diseño;
- aprobación formal consumida como precondición real de dispatch;
- trazabilidad persistida de necesidad a pruebas y aceptación;
- binding del manifiesto de artefactos al Snapshot/digest y payload;
- clasificación Ruta C y evidencias por workstream en workflow real.

Cerrar esas brechas extendiendo contratos/gobierno SCC y capacidades existentes; no crear gestores, ciclos, registros o servicios de aprobación paralelos. La documentación no equivale a enforcement ni a E2E.

## 22.11 Implementación ejecutable del estándar — 2026-12-26

Se incorpora una primera capa ejecutable de enforcement en SCC, sin crear otro motor de tareas ni sustituir CAYU 0.28.0:

- Código canónico: `packages/scc_governance/src/scc_core/design_standard.py`.
- API SCC: `POST /v1/design/phases`, `/artifacts`, `/artifact-reviews`, `/controls`, `/reviews`, `/baselines`, `/authorizations` y `/acceptance`.
- Pruebas: `packages/scc_governance/tests/test_design_standard.py`.
- Persistencia: tablas `design_*` dentro de la base SQLite canónica de SCC, no una segunda base.

La capa aplica secuencia de fases 0–11, exige evidencia para fases, versiona los once artefactos, exige revisión independiente de artefactos, registra los nueve controles críticos, bloquea la baseline ante controles FAIL o artefactos faltantes, exige revisión formal APPROVED y congela un Snapshot con digest. Cada fase valida campos de evidencia específicos; la fase de intake exige además un campo distinto para A/B/C/Q. La autorización consume la autorización SCC existente y exige coincidencia exacta de Snapshot/digest. La verificación exige que el intent CAYU correspondiente esté SUCCEEDED y vinculado a la misma autorización, Snapshot y digest; la aceptación queda bloqueada hasta esa verificación.

**Alcance real y límites:** esta entrega implementa contratos, persistencia, validaciones y endpoints de gobierno. No genera automáticamente los once documentos desde los agentes; no acredita por sí sola la veracidad de las referencias de evidencia; no autentica revisores más allá del principal inyectado por el host; no sustituye la decisión de inversión existente; y la verificación de diseño ya consulta el intent CAYU y exige que consuma esa misma autorización, Snapshot y digest; aún falta demostrarlo mediante E2E completo en A/B/C/Q y validar la política diferenciada por ruta. No declarar ejecución CAYU ni E2E de rutas como completadas por la existencia de estos endpoints.

**Rutas A/B/C/Q:** A, B y C son las rutas de producto nuevo, intervención de producto existente e iniciativa híbrida definidas en el estándar. Q se reserva como ruta de calidad/remediación/mejora continua dirigida por QCID, sin creación de producto nuevo; reutiliza el mismo control SCC y el mismo runtime CAYU. La capa actual persiste el identificador A/B/C/Q y aplica el mismo esqueleto de fases; todavía no impone entregables diferenciados por ruta ni una política Q completa. No se debe confundir esta clasificación inicial con workflows E2E terminados.

## 22.10 Registro de modificación — 2026-12-25

Se consolidó en este documento rector la definición completa del estándar de diseño: discovery, prefactibilidad/factibilidad, decisión de inversión, once artefactos, nueve controles, rutas A/B/C, gates, handoff a CAYU, cambio controlado, responsables y límites de evidencia. La propuesta se absorbe aquí para evitar un segundo documento canónico sobre el mismo tema.

# 23. Programa de integración y validación E2E — ocho líneas de trabajo

La ejecución se organiza en ocho líneas dependientes. La secuencia no crea motores ni ciclos de vida paralelos.

1. **Consolidar la línea de integración:** reconciliar PR #22/#51, la rama de integración, el documento rector y los contratos existentes. Mantener una sola línea de trabajo revisable.
2. **Cerrar continuidad Project Director–CAYU–QCID:** correlacionar planes, tareas, eventos, Snapshot, autorización, intent, identidad del ejecutor, recibos y evidencias. Los eventos no implican avance automático ni PASS.
3. **Completar conexiones empresariales:** validar los límites SCC, CAYU, Copilot, Memory Manager, Project Director, Agent Selector, Prompt Director, QCID, OpenCode y Cockpit; reutilizar los registros y servicios canónicos.
4. **Complementar y ejecutar pruebas:** ejecutar por HEAD identificado pruebas unitarias, contratos, integración, aislamiento, seguridad, recuperación y regresión. Registrar comandos, entorno, resultado y evidencia; no mezclar resultados de HEAD diferentes.
5. **Reconciliar documentación:** actualizar este documento rector y los documentos especializados existentes; retirar duplicados solo tras verificar equivalencia, referencias y ausencia de contenido único.
6. **Preparar y ejecutar E2E Ruta A:** calculadora científica nueva, desde recepción, estudios, decisión de inversión y diseño hasta autorización, ejecución, QCID y aceptación.
7. **Preparar y ejecutar E2E Ruta B:** producto existente, diagnóstico de solo lectura, decisión de intervención, cambio autorizado, regresión, integridad y aceptación.
8. **Preparar y ejecutar E2E Ruta C:** capacidad nueva integrada con activos existentes, workstreams diferenciados, contratos compartidos, autorización y aceptación del conjunto.

## 23.1 Evidencia mínima común para cada E2E

Cada corrida debe registrar: identificador de proyecto; ruta y fase; versión del Design Package; Snapshot ID y SHA-256; autorización SCC; Dispatch Intent; identidad autenticada del ejecutor CAYU; task/session IDs; recibos; artefactos y sus digests; resultados de pruebas; evaluación QCID independiente; decisión de aceptación SCC; incidencias y lecciones.

Un E2E solo se considera aprobado si la cadena completa es verificable y los criterios de aceptación están satisfechos. Código presente, pruebas escritas, eventos proyectados o una respuesta correcta del agente no bastan por separado.

## 23.2 Estado inicial de este programa

Las capacidades existentes se reutilizan. El PR #51 y sus pruebas constituyen trabajo en integración, no una corrida E2E aprobada. Los resultados de pruebas históricos pertenecen a sus respectivos HEAD y no se agregan como si fueran una única ejecución. Las limitaciones de identidad autenticada del ejecutor CAYU deben permanecer explícitas hasta que exista un contrato verificable.



## 23.3 Auditoría del seam de identidad y recibo — 2026-12-25

La inspección estática del código de la línea de integración confirma que existen controles sólidos de correlación, pero no demuestra todavía la atribución criptográfica del worker CAYU:

- `packages/scc_governance/src/scc_core/governed_dispatch.py` y `execution_governance.py` persisten autorización e intent; la prueba `test_dispatch_consumes_exact_preapproved_authorization_without_policy_or_second_auth` verifica que el despacho consume la autorización existente para el digest aprobado.
- `opportunity_reconciliation.py` verifica Snapshot persistido, digest, autorización, intent, identidad de la tarea CAYU, recibo, bytes del artefacto y uso medido antes de reconciliar.
- `runtime.py:CayuEventReconciler` proyecta eventos de forma idempotente con checkpoints por sesión. Su invocación es explícita; no constituye por sí sola un reconciliador continuo ni una fuente de identidad autenticada del worker.
- `cayu_opportunity_workflow.py` recibe `task_worker_id` y lease como argumentos del host, pero no obtiene ni verifica una identidad autenticada del proceso worker. El recibo publicado correlaciona proyecto, plan, tarea SCC, solicitud, autorización, Snapshot, sesión y artefacto; **no incorpora `dispatch_intent_id` ni una atestación de identidad autenticada del worker**.
- El verificador SCC compara esos campos del recibo y verifica el contenido del artefacto, pero no puede demostrar una identidad que el productor no entrega mediante una fuente confiable.

Por tanto, no se debe convertir `task_worker_id`, metadata, payload o un evento declarado por el propio workflow en prueba de identidad. La identidad del worker debe derivarse en la frontera confiable de ejecución CAYU/host, separada de la identidad del caller HTTP y del actor que emite eventos. La atestación debe vincularse al task/runtime ID, sesión, Dispatch Intent, Snapshot digest y generación de claim/fencing; SCC debe verificarla antes de aceptar la evidencia atribuible.

**Siguiente cambio técnico acotado:** extender el contrato existente de recibo y su verificador, no crear otro registro ni servicio. Añadir correlación explícita con Dispatch Intent y una referencia de atestación verificable emitida por la frontera confiable; propagarla desde el worker nativo CAYU y probar rechazo ante sustitución, ausencia, replay y lease/fencing obsoleto. No inferir ni fabricar el campo de identidad dentro del workflow.

**Estado de validación:** auditoría estática de archivos y pruebas existentes en GitHub. No se ejecutaron pruebas en este paso. No se afirma E2E, identidad autenticada operativa ni aceptación productiva.

## 23.4 Endurecimiento de la frontera HTTP de worker — 2026-12-25

Se modificó `packages/scc_governance/src/scc_core/api.py` para separar la identidad humana/operativa de la identidad de workload en las transiciones del Dispatch Intent:

- Se añadió `workload_principal_resolver`, independiente de `principal_resolver`.
- `claim`, `claim-submission-recovery`, `submission-started` y `runtime-submission` ahora requieren un principal resuelto por la frontera de workload y el permiso `execution:worker`.
- El `worker_id` del body debe coincidir exactamente con `principal.principal_id`; el body ya no puede elegir la identidad que se registra en el claim.
- Si no existe workload resolver o no se verifica el principal, la API rechaza la transición (fail-closed).
- `dispatch` y `reconcile` conservan sus resolvers y permisos separados.
- Se ampliaron `packages/scc_governance/tests/test_scc_api.py` con casos de suplantación del `worker_id` y ausencia del resolver; el test de ciclo fenced usa un principal de workload de prueba.

**Límite deliberado:** el resolver inyectado es una frontera de confianza; esta modificación no implementa por sí misma HMAC, validación de issuer/audience/JTI, rotación de claves ni bootstrap de credenciales. La inspección de esta rama no encontró `scc_core/workload_auth.py` ni un `server.py` que conecte un verificador real. El entorno de despliegue debe inyectar un resolver respaldado por verificación criptográfica antes de habilitar workers. Sin esa conexión, la API queda cerrada y el worker no podrá reclamar tareas.

**Validación:** los archivos modificados se releen desde GitHub y se comprobaron los nuevos contratos y tests presentes. No se ejecutó pytest ni se afirma PASS. No se ha demostrado todavía autenticación HMAC operativa ni E2E.


# 24. Endurecimiento integrado de las rutas A, B y C y sus fases — 2026-12-26

## 24.1 Alcance de esta consolidación

Esta actualización fortalece la norma y la trazabilidad de las tres rutas. No declara que se hayan creado tres motores ni que se haya reimplementado el resto de SCC-CAYU. Las capacidades transversales, Project Director, Copilot, Memory Manager, Agent Selector, Prompt Director, QCID, gobierno SCC y ejecución CAYU se conservan como capacidades existentes de la línea de integración. La intervención se limita a ordenar sus puntos de entrada, handoffs, controles y evidencias dentro de las rutas.

La secuencia canónica de cada ruta es de doce fases: A1–A12, B1–B12 y C1–C12, según las tablas de 6.2–6.4. Las secuencias antiguas de siete etapas de Ruta B y las etapas 5–10 del documento auxiliar de Ruta A son desgloses especializados o históricos; no sustituyen ni reducen las doce fases canónicas. Sus controles y entregables específicos se conservan y se mapean a la fase canónica correspondiente.

## 24.2 Regla de selección y límites entre rutas

- **Ruta A** se selecciona cuando el objeto principal es crear un producto/capacidad nueva sin un producto existente cuya continuidad o migración sea parte material del encargo.
- **Ruta B** se selecciona cuando el objeto principal es diagnosticar, recuperar, mantener, modernizar, transformar, reemplazar o cerrar un activo existente.
- **Ruta C** se selecciona cuando el resultado exige simultáneamente desarrollar una capacidad nueva y modificar, integrar o preservar uno o más activos existentes. C no es una combinación informal ni una ruta abreviada: debe particionar el alcance en workstreams nuevos, existentes y compartidos, manteniendo la trazabilidad de cada uno y una línea base integrada.

La selección se registra en SCC con motivo, evidencia, alcance, activos afectados, responsable y versión. Si la clasificación cambia, Project Director conserva el historial y SCC registra una decisión de reclasificación; no se renumeran ni reescriben retrospectivamente expedientes aceptados. Una iniciativa puede derivar de A a C o de B a C cuando se descubre una dependencia material, pero la transición exige nueva línea base, análisis de impacto y decisión SCC. No se permite usar C para eludir controles de A o B.

## 24.3 Handoffs endurecidos por fase

Cada fase, para cualquiera de las rutas, debe producir un expediente versionado con: identificador de proyecto y ruta; código de fase; alcance y exclusiones; responsable accountable y revisores; entradas y digest de la fase anterior; entregables; criterios de aceptación medibles; riesgos y dependencias; preguntas abiertas; referencias de evidencia resolubles; decisión SCC; y digest SHA-256 del expediente.

El digest acredita integridad del contenido comparado, no autoría, identidad, firma ni veracidad de la evidencia. La aceptación SCC debe ser autenticada, durable y estar vinculada al digest exacto. Solo ACCEPTED habilita la siguiente fase. ACCEPTED_WITH_CONDITIONS, CONDITIONAL, CHANGES_REQUESTED, REJECTED o ausencia de decisión mantienen el handoff bloqueado, salvo que una política SCC explícita defina un alcance de piloto limitado y una autorización separada. Las condiciones no se convierten implícitamente en permisos.

El expediente debe distinguir:
- **Evidencia observada:** artefacto o medición efectivamente obtenida, con fuente, fecha, método, alcance y responsable.
- **Estimación:** valor calculado o proyectado, con método, rango y sensibilidad.
- **Supuesto:** condición aún no verificada, con propietario y fecha de resolución.
- **Desconocido:** información ausente; no se convierte en resultado negativo ni en PASS.

Los entregables y referencias deben resolverse contra un registro de evidencia. No se aceptan referencias rotas, evidencia vacía, marcadores TBD/TODO, timestamps sin zona horaria ni digest calculado sobre una representación no canónica. Una excepción debe quedar registrada por SCC con justificación, alcance y caducidad; no puede eliminar un control crítico de seguridad, integridad o autorización.

## 24.4 Endurecimiento específico de Ruta A

A1–A4 establecen necesidad, discovery y viabilidad antes de comprometer inversión. A5 es una decisión de inversión SCC separada de las recomendaciones automáticas. A6–A9 definen y revisan requisitos, UX/UI, arquitectura, seguridad, integración y pruebas. A10 congela la línea base mediante el Design Package común y Snapshot. A11 consume la autorización para ese Snapshot exacto y despacha a CAYU. A12 verifica el resultado, obtiene aceptación SCC y define operación.

Controles reforzados:
1. No iniciar desarrollo con requisitos críticos, riesgos de seguridad o criterios de aceptación sin resolver.
2. Separar la aprobación de inversión A5 de la autorización de ejecución A11.
3. Registrar cambios de alcance posteriores a A10 como nueva revisión/Snapshot; nunca modificar el Snapshot autorizado.
4. Vincular cada requisito crítico con diseño, implementación, prueba y evidencia de aceptación.
5. Exigir revisión independiente de arquitectura y seguridad antes de autorizar A11.
6. En A12, distinguir pruebas ejecutadas de pruebas planeadas y resultados simulados de resultados medidos.

## 24.5 Endurecimiento específico de Ruta B

B1–B3 establecen inventario, línea base as-is y diagnóstico con lectura no destructiva. B4–B6 comparan alternativas y viabilidad de intervención. B7 registra la decisión SCC. B8–B10 establecen el estado to-be, migración, seguridad, pruebas, Design Package y Snapshot. B11 ejecuta solo cambios autorizados. B12 valida cada cambio contra la línea base, acepta o devuelve a ejecución y transfiere a operación.

Controles reforzados:
1. Mantener B1 como solo lectura; cualquier acción de descubrimiento con efectos requiere autorización separada.
2. Registrar desconocidos, deuda, dependencias y riesgos sin inferir que un componente no existe por falta de evidencia.
3. Cada cambio B11 debe vincularse a hallazgo, decisión, requisito, componente, versión base, versión resultante, prueba y reversión.
4. B12 debe enumerar y reconciliar el conjunto completo de cambios ejecutados; no puede omitir cambios fallidos ni introducir cambios nuevos.
5. Datos, respaldos, repositorios y entornos productivos no se destruyen durante diagnóstico ni se sobrescriben sin autorización explícita y plan de recuperación probado.
6. Una migración requiere conteos/invariantes, reconciliación, criterio de corte y rollback; un plan escrito no acredita que el rollback haya sido probado.
7. El cierre/reemplazo debe contemplar usuarios, datos, obligaciones, dependencias y retención.

## 24.6 Endurecimiento específico de Ruta C

C1–C2 registran el carácter híbrido y particionan workstreams. C3 descubre la capacidad nueva; C4 diagnostica los activos existentes. C5 evalúa viabilidad individual y conjunta; C6 toma decisiones SCC por workstream y sobre la integración. C7 define requisitos y arquitectura integrada. C8 cubre seguridad, migración, integración y pruebas. C9 revisa multidisciplinariamente. C10 congela la línea base integrada. C11 ejecuta de forma gobernada. C12 acepta los workstreams y el resultado integrado.

Controles reforzados:
1. Cada workstream debe declarar tipo NEW, EXISTING o SHARED, propietario, alcance, dependencias, ruta de origen y criterio de aceptación.
2. Toda interfaz compartida debe tener contrato versionado, responsable de ambos extremos, compatibilidad, manejo de fallos y pruebas contractuales.
3. La factibilidad C5 debe evaluar tanto cada workstream como el sistema integrado; no basta con sumar viabilidades individuales.
4. La decisión C6 puede aprobar, condicionar, aplazar o rechazar workstreams de forma diferenciada, pero ninguna dependencia bloqueada puede ejecutarse por arrastre.
5. C10 debe producir un Snapshot integrado y digest que referencie las líneas base y versiones de todos los workstreams. Un cambio en un componente o contrato compartido obliga a evaluar impacto y, si afecta el alcance autorizado, crear una nueva revisión/Snapshot.
6. C11 debe respetar orden de dependencias y límites de autorización por workstream; la autorización del conjunto no concede automáticamente permisos externos no declarados.
7. C12 debe verificar aceptación por workstream, pruebas de interfaces y aceptación del sistema integrado. Un workstream PASS no compensa un fallo crítico del conjunto.

## 24.7 Integración de las rutas con las 14 etapas y los 12 gates

Las doce fases de cada ruta son la estructura de gobierno y expediente del proyecto. Las catorce etapas de AI Software Factory describen el proceso especializado de producción. Los doce gates son puntos de control; no son fases adicionales ni se deben contar como trece gates.

El mapeo es muchos-a-muchos y se registra por proyecto, sin duplicar etapas:
- Intake/Discovery alimentan A1–A3, B1–B3 y C1–C4.
- Requirements/Planning alimentan A4–A6, B4–B8 y C5–C7.
- Architecture & Design y Team & Prompt Design alimentan A7–A9, B8–B10 y C7–C9.
- Governance & Authorization controla las decisiones SCC y los handoffs A5/A11, B7/B11 y C6/C11; no es una aprobación única reutilizable para cualquier Snapshot.
- Development e Integration se ejecutan dentro del alcance autorizado de A11, B11 o C11, con verificaciones y evidencia por cambio/workstream.
- Verification y Release Readiness alimentan A12, B12 y C12, sin sustituir aceptación SCC.
- Deployment & Operations, Maintenance & Evolution y Learning & Optimization continúan después de la aceptación, dentro de la etapa operativa correspondiente y del ciclo general de nueve etapas/QCID.

Los gates G0–G11 se aplican según el riesgo y el tipo de entrega, con evidencia de entrada/salida. La inaplicabilidad debe justificarse y aprobarse; no se omiten controles por conveniencia. El gate no es una autorización de efectos externos: esa autoridad permanece en SCC.

## 24.8 Endurecimiento de la cadena de ejecución común

Todas las rutas usan la misma cadena gobernada, sin crear motores ni almacenes paralelos:

Solicitud y expediente → Snapshot inmutable → digest → autorización SCC para ese Snapshot → Dispatch Intent idempotente → claim/fencing nativo CAYU → ejecución → resultado/recibo durable → reconciliación SCC → QCID independiente → aceptación SCC.

Invariantes:
- Una autorización por operación/Snapshot aprobado; recovery y reintentos consumen la misma autorización y el mismo intent.
- El digest del Snapshot debe coincidir en la autorización, intent, payload y evidencia final.
- Un intent idempotente no debe originar una segunda tarea por reintento; si el resultado del envío es incierto, se reconcilia antes de volver a enviar.
- SCC valida estado, owner, lease y fencing; CAYU mantiene su mecanismo nativo de claim generation/lease. No duplicar el lease de CAYU.
- Distinguir principal SCC que autoriza, principal de servicio que despacha/reconcilia, workload CAYU que reclama/ejecuta y actor/emisor de cada evento. Ninguna de estas identidades se infiere de hostname, PID, worker_id, task_worker_id, metadata o payload.
- La evidencia de identidad de executor solo puede declararse VERIFIED cuando procede de una raíz de confianza externa al payload y está ligada a task, session, intent, Snapshot digest, claim generation y lease/fencing. Hasta entonces se etiqueta UNVERIFIED y no se usa para aceptación que requiera identidad autenticada.
- El recibo debe correlacionar como mínimo project_id, route_id, phase_id, snapshot_id, snapshot_digest, authorization_id, dispatch_intent_id, runtime_name, runtime_execution_id/task_id, executor attestation/verification status, claim generation/fencing, receipt_id y digests de artefactos/resultados aplicables.
- QCID verifica evidencia y no convierte eventos observados en PASS automático. SCC conserva la decisión final de aceptación.

## 24.9 Matriz de evidencia y cierre

Por cada fase se conserva una matriz de requisito/criterio → entregable → cambio o workstream → prueba → evidencia → revisión QCID → decisión SCC. La matriz se versiona junto al expediente; no se mantiene como una hoja paralela que pueda divergir del proyecto.

El cierre de una ruta exige:
- Todas las fases aplicables aceptadas por SCC y sus expedientes íntegros.
- Design Package y Snapshot correlacionados con la autorización.
- Dispatch Intent y runtime CAYU correlacionados, sin reautorización en recovery.
- Recibos y artefactos persistidos, con digest y verificación de bytes cuando corresponda.
- Pruebas ejecutadas, resultados reproducibles y excepciones aceptadas formalmente.
- Revisión independiente QCID y aceptación humana/SCC según política.
- Operación, soporte, observabilidad, recuperación, riesgos residuales y responsables definidos.

No se declara una ruta E2E completada por tener documentos, módulos o pruebas unitarias aisladas. La declaración E2E requiere evidencia de extremo a extremo para la ruta concreta.

## 24.10 Precedencia y mantenimiento documental

Este apartado amplía y endurece las secciones 6, 18, 22 y 23; no las sustituye. En caso de discrepancia, prevalece la estructura canónica de doce fases A/B/C y los límites de autoridad aquí establecidos. Los documentos auxiliares conservan contratos y controles específicos, pero deben mapearse a esta estructura y no mantener una secuencia competidora.

Documentos auxiliares vinculados:
- `docs/ROUTE_A_STAGES_05_10.md`: contratos de las etapas especializadas 5–10, mapeados a A2–A12 según su alcance; no equivalen a las fases canónicas A5–A10.
- `docs/ROUTE_B_EXISTING_PRODUCT.md`: controles especializados de diagnóstico, cambios, validación y operación B1–B7, mapeados a las doce fases canónicas.
- `docs/SCC_CAYU_OPPORTUNITY_WORKER.md` y `docs/governance/SCC_OPPORTUNITY_RECONCILIATION_WORKER.md`: ejecución, recibos y reconciliación; sus contratos deben incorporar route/phase y dispatch intent sin duplicar identidad o fencing.
- `MASTER-PROJECT-HANDOFF.md`: estado de integración, decisiones y continuidad técnica.

**Estado de esta actualización:** endurecimiento normativo/documental incorporado. No implica que se haya ejecutado una nueva prueba E2E, desplegado un worker, añadido atestación criptográfica o habilitado producción. Los componentes y capacidades existentes se mantienen como baseline; solo se reabre una brecha cuando exista evidencia concreta de incumplimiento.


## 24.11 Criterios de salida por fase para Ruta C y control de interfaces

Esta matriz convierte los doce nombres de fase C1–C12 en condiciones verificables de handoff. No añade etapas ni crea otro expediente: los resultados se registran en el expediente de fase existente y en la matriz de trazabilidad del proyecto.

| Fase | Evidencia/resultado mínimo de salida | Condición de avance |
|---|---|---|
| C1 — Recepción híbrida | Mandato, sponsor, propietario, resultado esperado, activos existentes conocidos, capacidad nueva solicitada, límites y restricciones | El carácter híbrido está justificado; activos y autoridad inicial identificados o marcados explícitamente como desconocidos |
| C2 — Clasificación y partición | Registro de workstreams NEW/EXISTING/SHARED, alcance/exclusiones, owners, dependencias y mapa preliminar de interfaces | Cada elemento del alcance tiene un workstream dueño; los elementos compartidos tienen owners de ambos extremos; no quedan elementos huérfanos |
| C3 — Discovery nuevo | Product Brief de la capacidad nueva, usuarios/problema, alternativas, evidencia, hipótesis y métricas de valor | Problema y valor tienen evidencia suficiente o incertidumbres explícitas con plan y responsable; no se confunde hipótesis con requisito aprobado |
| C4 — Diagnóstico existente | Baseline as-is por activo, inventario de componentes/datos/interfaces, pruebas/operación conocidas, riesgos y desconocidos | Diagnóstico de solo lectura completado dentro del alcance; no se atribuye ausencia o salud sin evidencia; hallazgos tienen fuente y severidad |
| C5 — Viabilidad integrada | Escenarios por workstream, TCO/costos/beneficios, recursos, calendario, riesgos, dependencias, compatibilidad y evaluación del conjunto | Viabilidad individual y de integración evaluadas; se resuelven o aceptan formalmente incompatibilidades y dependencias críticas |
| C6 — Decisión SCC | Decisión por workstream y decisión de integración, presupuesto/límites, condiciones, riesgos aceptados y criterios de salida | Cada workstream queda APPROVED/CONDITIONAL/DEFERRED/REJECTED con autoridad y alcance; los condicionados no se ejecutan fuera de autorización específica |
| C7 — Requisitos y arquitectura integrada | Requisitos trazados por workstream, arquitectura as-is/to-be, límites de confianza, ADR, ownership de datos y catálogo de interfaces | No hay requisito crítico sin owner/aceptación; interfaces críticas tienen contrato y responsables en ambos extremos |
| C8 — Seguridad, migración, integración y pruebas | Threat model, contratos versionados, compatibilidad, estrategia de migración/coexistencia/rollback, matriz requisito-prueba y estrategia de evidencia | Riesgos bloqueantes resueltos o formalmente rechazados; contratos críticos revisables; rollback y pruebas de datos definidos y medibles |
| C9 — Revisión formal | Revisión multidisciplinaria, hallazgos por severidad, disposición, excepciones, revisores y decisiones | Hallazgos bloqueantes cerrados y verificados; conflictos entre workstreams resueltos; no se acepta por silencio |
| C10 — Design Package y baseline | Once artefactos coherentes, matriz de interfaces, baseline de workstreams, secuencia de dependencias, Snapshot integrado y digest | Snapshot referencia versiones exactas de todos los componentes/contratos; la baseline es reproducible y no contiene workstreams sin decisión |
| C11 — Autorización y ejecución | Autorización SCC exacta, Dispatch Intent correlacionado, orden de ejecución, cambios por workstream, recibos y evidencias | Solo se ejecutan workstreams/efectos autorizados; dependencias previas satisfechas; retry conserva autorización e intent; cambios de baseline requieren nueva revisión |
| C12 — Verificación y operación | Validación por workstream, pruebas de interfaz y sistema, reconciliación de cambios/datos, QCID, aceptación SCC y handoff operativo | Todos los workstreams aplicables y el sistema integrado cumplen criterios; fallos críticos no se compensan con PASS parciales; operación solo tras aceptación |

### Contrato mínimo de interfaz compartida

Cada interfaz clasificada SHARED debe tener un registro canónico dentro del Design Package, no un catálogo paralelo. El registro identifica: interface_id, workstreams proveedor/consumidor, owners de ambos extremos, propósito, versión de contrato, esquema/API/evento, autenticación/autorización, clasificación de datos, compatibilidad hacia atrás/adelante, timeouts, retries, idempotencia, orden/duplicados, errores, límites de carga, observabilidad, estrategia de evolución/deprecación y pruebas contractuales.

La interfaz no queda aprobada porque ambos equipos declaren que integraron. Se exige contrato versionado revisado, prueba contractual ejecutada con evidencia y disposición de incompatibilidades. Los cambios incompatibles requieren versión/ADR, análisis de consumidores, migración/coexistencia y aprobación SCC antes de incorporarse a un Snapshot autorizado.

### Regla de dependencias y aceptación

El grafo de dependencias se conserva en el expediente integrado. Cada dependencia tiene productor, consumidor, versión requerida, condición de disponibilidad, evidencia de cumplimiento y responsable. C11 respeta el orden topológico aprobado; un workstream bloqueado no se ejecuta por arrastre ni se marca como terminado por el éxito de otro.

C12 aplica tres niveles de decisión sin duplicar la autoridad: (1) resultado de cada workstream, (2) resultado de cada interfaz crítica y (3) aceptación del sistema integrado. QCID verifica la evidencia; SCC emite la aceptación formal. Un resultado parcial puede quedar registrado como parcial, pero no se presenta como aceptación global. La aceptación condicionada no habilita efectos no autorizados.

### Regla de cambio después de congelar C10

Todo cambio en componente, contrato, dato, dependencia, alcance o criterio que pueda alterar compatibilidad, seguridad, costo, secuencia o aceptación dispara análisis de impacto sobre workstreams consumidores y productores. Si cambia el alcance o contenido autorizado, se crea una nueva revisión y Snapshot/digest, y SCC decide la autorización correspondiente. No se parchea el Snapshot congelado ni se recicla una autorización de una versión distinta.

**Estado:** criterios normativos de salida e interfaces añadidos al documento rector. No se afirma que se haya creado una nueva automatización de gates ni que se hayan ejecutado pruebas E2E adicionales.

## 24.12 Matriz única de trazabilidad: rutas A/B/C × 14 etapas × gates G0–G11

Esta matriz conecta las 36 fases canónicas A1–A12, B1–B12 y C1–C12 con las catorce etapas de AI Software Factory y los doce gates G0–G11. No crea fases, gates, registros ni motores. Las etapas son trabajo; los gates son controles de transición. Una etapa puede alimentar varios gates y una fase puede aportar evidencia a más de uno. SCC es el único decisor; especialistas y QCID producen/revisan evidencia y recomiendan. CAYU ejecuta solo después de G9.

| Gate / transición | Ruta A | Ruta B | Ruta C | Etapas de fábrica | Evidencia mínima | Decisor / bloqueo |
|---|---|---|---|---|---|---|
| **G0 Intake aceptado** | A1 | B1 | C1 | 1 Intake | Encargo, sponsor/propietario, objetivo, límites, criticidad y owner | SCC. Bloquea sin autoridad, owner u objetivo identificable |
| **G1 Discovery validado** | A2 | B2–B3 | C2–C4 | 2 Discovery; 10 Verification | Evidencia de problema/usuarios/alternativas; inventario y baseline as-is; workstreams NEW/EXISTING/SHARED y dependencias en C | SCC. Bloquea con evidencia insuficiente, activos críticos sin tratar o clasificación híbrida incompleta |
| **G2 Prefactibilidad aprobada** | A3 | B4–B5 | C5 (prefactibilidad) | 2 Discovery; 3 Requirements preliminar; 4 Planning preliminar | Filtros comercial, técnico, legal, financiero y operativo; diagnóstico/deuda; opciones y restricciones | SCC. Bloquea sin viabilidad preliminar o disposición de riesgos críticos |
| **G3 Factibilidad concluida** | A4 | B6 | C5 (individual e integrada) | 4 Planning; 5 Architecture & Design; 10 Verification | Costos/beneficios, recursos, calendario, arquitectura viable, riesgos, migración/reversibilidad y operación; integración evaluada en C | SCC. Bloquea sin escenarios, recursos, costos/riesgos materiales o viabilidad conjunta |
| **G4 Decisión de inversión/intervención** | A5 | B7 | C6 | 7 Governance & Authorization; 4 Planning | Decisión explícita aprobar/rechazar/aplazar/piloto o estrategia de intervención; presupuesto, alcance, condiciones y workstreams | SCC exclusivamente. Sin decisión durable no comienza desarrollo/intervención completa |
| **G5 Requisitos aprobados** | A6 | B8 | C7 | 3 Requirements; 2 Discovery; 4 Planning | Requisitos/NFR, reglas, prioridades, exclusiones, trazabilidad y aceptación medible; contratos/requisitos por workstream en C | SCC con revisión técnica. Bloquea requisitos críticos ambiguos o no verificables |
| **G6 Diseño completo** | A7–A8 | B8–B9 | C7–C8 | 5 Architecture & Design; 6 Team & Prompt Design; 9 Integration; 10 Verification | UX/UI, arquitectura/ADR, threat model, contratos, NFR, estrategia de pruebas y diseño operativo | SCC tras revisión especializada/QCID. Bloquea artefactos críticos ausentes, interfaces sin contrato o amenazas sin tratamiento |
| **G7 Revisión formal aprobada** | A9 | B9–B10 | C9 | 5 Architecture & Design; 9 Integration; 10 Verification; 11 Release Readiness como revisión de preparación | Design Review Record, revisores independientes, hallazgos/disposiciones y cierre de bloqueantes | SCC. Bloquea hallazgos críticos abiertos, conflicto no compensado o versión revisada no identificada |
| **G8 Implementation Baseline congelada** | A10 | B10 | C10 | 4 Planning; 5 Architecture & Design; 6 Team & Prompt Design; 7 Governance & Authorization | Design Package de 11 artefactos, paquetes/WBS, dependencias, DoD, aceptación, presupuesto, Snapshot inmutable y digest | SCC. Bloquea artefactos/controles aplicables ausentes, digest discordante o cambios no reconciliados |
| **G9 Ejecución autorizada** | A11 | B11 | C11 | 7 Governance & Authorization; 6 Team & Prompt Design; 8 Development; 9 Integration | Autorización SCC del Snapshot/digest exacto, Dispatch Intent idempotente, alcance/condiciones, workload autenticado y claim/fencing válido | SCC autoriza; CAYU ejecuta. Bloquea autorización ausente/no coincidente, intent duplicado, identidad no autenticada, fencing inválido o alcance excedido |
| **G10 Verificación y aceptación** | A12 | B12 | C12 | 10 Verification; 9 Integration; 12 Deployment & Operations cuando aplique | Pruebas ejecutadas, requisitos/cambios reconciliados, artefactos/digests, recibos correlacionados, QCID independiente y riesgos residuales | SCC acepta/rechaza con evidencia QCID. Bloquea fallos críticos, evidencia no atribuible o criterios incumplidos |
| **G11 Release/operación** | A12 | B12 | C12 | 11 Release Readiness; 12 Deployment & Operations | Readiness, autorización explícita de lanzamiento, rollback/recuperación, SLO, monitoreo, ownership y soporte | SCC autoriza release. Bloquea sin autorización, rollback no aceptable u observabilidad/ownership insuficientes |

### Cobertura explícita de las catorce etapas

| Etapa | Ruta A | Ruta B | Ruta C | Gates alimentados |
|---|---|---|---|---|
| 1 Intake | A1 | B1 | C1 | G0 |
| 2 Discovery | A2–A3 | B2–B5 | C2–C5 | G1–G3 |
| 3 Requirements | A6 | B8 | C7 | G5 |
| 4 Planning | A4, A10–A11 | B6, B10–B11 | C5, C10–C11 | G3, G8–G9 |
| 5 Architecture & Design | A7–A9 | B8–B10 | C7–C10 | G3, G6–G8 |
| 6 Team & Prompt Design | A10–A11 | B10–B11 | C10–C11 | G8–G9 |
| 7 Governance & Authorization | A5, A9–A11 | B7, B10–B11 | C6, C9–C11 | G4, G7–G9 |
| 8 Development | A11 | B11 | C11 | G9; evidencia para G10 |
| 9 Integration | A8–A12 | B9–B12 | C8–C12 | G6–G10 |
| 10 Verification | A8–A12 | B3, B9–B12 | C4, C8–C12 | G1, G3, G6–G7, G10 |
| 11 Release Readiness | A12 | B12 | C12 | Insumo de G7; readiness de G11 |
| 12 Deployment & Operations | A12 | B12 | C12 | G11 |
| 13 Maintenance & Evolution | A12 y ciclo siguiente | B12 y ciclo siguiente | C12 y ciclo siguiente | Alimenta nueva iteración; no crea G12 |
| 14 Learning & Optimization | A12 y ciclo siguiente | B12 y ciclo siguiente | C12 y ciclo siguiente | Alimenta QCID/nueva iteración; no crea G12 |

### Reglas de transición y cierre

1. Cada decisión SCC identifica proyecto, ruta, fase, gate, versión/digest de evidencia, decisor, timestamp con zona horaria, resultado y condiciones. La recomendación de un agente/QCID no sustituye la decisión.
2. No se supera un gate por coincidencia nominal con una fase o etapa: se exige evidencia verificable y decisión SCC.
3. Las etapas 5, 9 y 10 pueden iterar y trabajar por workstream, pero G7/G8 exigen revisión integrada y baseline coherente. En C, cada interfaz SHARED requiere contrato, compatibilidad y prueba.
4. G4, G7, G8, G9 y G11 son decisiones distintas: inversión/intervención, revisión formal, baseline, autorización de ejecución y release. No se fusionan ni se infieren unas de otras.
5. **Hard stop:** no dispatch de implementación completa antes de G4 cuando aplique, G7, G8 y G9. Un piloto requiere expediente/autorización separados. G10 no equivale a tarea CAYU completada; G11 no se deriva automáticamente de G10.
6. Las etapas 13–14 alimentan mantenimiento, aprendizaje y nueva iteración gobernada; no agregan gates ni una fase 13 a A/B/C.
7. En Ruta C, G4/G9 declaran workstreams autorizados; G8 congela interfaces/dependencias; G10 requiere aceptación de cada workstream y del sistema. La aceptación parcial no libera el conjunto si queda bloqueada una dependencia crítica.
8. Esta matriz es normativa. No afirma que los gates estén automatizados en runtime. Enforcement requiere evidencia de persistencia de decisiones, bloqueos reales y E2E por ruta.

**Criterio de cierre documental:** cada fase A/B/C queda trazada a etapas de fábrica, gate(s), evidencia, productor, revisor, decisor SCC y condición de bloqueo. La cobertura operativa solo se declara cuando esos controles se demuestran en el flujo real.

## 24.13 Verificación del seam de gates y ampliación del intake a Ruta C — 2026-12-26

### Evidencia inspeccionada en el HEAD de integración

- `packages/scc_governance/src/scc_core/execution_governance.py` persiste `execution_authorizations` y `dispatch_intents` con project/plan/task, principal, decisión, policy, request digest, Snapshot digest, expiración, revocación, idempotency key, claim/fencing y estado. Los contratos no contienen route_id, phase_id ni gate_id.
- `GovernedDispatchCoordinator` comprueba el alcance, decisión ALLOW, revocación, digest del Snapshot, acción y motor cuando recibe `authorization_id`. Existe además una vía en la que, si no se entrega `authorization_id`, evalúa una política y crea una autorización para la operación. No se ha demostrado en este seam que G4/G7/G8 estén persistidos como precondiciones separadas.
- `api.py` verifica principal/permisos, autorización activa, expiración y correlación del intent en el endpoint de dispatch; las mutaciones de worker exigen principal de workload y `execution:worker`. No se observó en las rutas inspeccionadas una comprobación de identificadores/decisiones G0–G11.
- `project_intake.py` devolvía fases y precondiciones declarativas, sin aprobar gates. Antes de este cambio seleccionaba solo A/B, aunque la norma corporativa ya definía C.

### Implementación acotada

Se amplió `packages/opc_agents/src/opc_agents/project_intake.py` para aceptar `project_kind=HYBRID` y seleccionar Ruta C. La entrada C exige workstreams no vacíos, al menos uno NEW y uno EXISTING, IDs únicos, owner/scope, dependencias referenciadas y no autorreferentes. Cada SHARED exige owner de proveedor y consumidor. El resultado devuelve las doce fases C, precondiciones de ejecución y workstreams normalizados. No crea un motor de rutas ni autoriza tareas.

Se ampliaron `packages/opc_agents/tests/test_project_intake.py` con casos de Ruta C válida, ausencia de uno de los tipos NEW/EXISTING, falta de owners SHARED y dependencias huérfanas. Se actualizó `docs/PROJECT_INTAKE_AND_AGENT_ROUTING.md` para reflejar A/B/C y sus límites.

### Límite y siguiente seam

La implementación de intake C no significa que los gates estén aplicados automáticamente. La evidencia actual demuestra controles de autorización/dispatch exactos, pero no una máquina de estados de gates G0–G11 ni su binding persistente a cada transición A/B/C. No se debe introducir una segunda autorización ni otro almacén de gobierno. El siguiente paso técnico es localizar y reutilizar el servicio de gobernanza de ciclo de vida existente, conectando su decisión al expediente de fase/Snapshot y comprobando el bloqueo en el dispatch existente. Antes de cambiar ese seam debe resolverse la ubicación exacta y contrato del `LifecycleGovernanceService` mencionado por la documentación especializada; no se inferirá su path ni se creará un sustituto.

**Validación:** código, tests y documentación releídos desde GitHub; pytest no ejecutado. No se declara PASS, enforcement completo, E2E ni producción.


## 24.14 Auditoría del servicio persistente de ciclo de vida — 2026-12-26

Se localizó el servicio real en `packages/opc_agents/src/opc_agents/lifecycle_service.py`; la referencia previa a una ruta desconocida queda resuelta. La implementación actual admite únicamente contratos A (etapas 1–10) y B (etapas 1–7). `SQLiteGovernanceStore` en `packages/opc_agents/src/opc_agents/governance_gate.py` también restringe la persistencia de decisiones/transiciones a A/B y sus límites de etapa. Por tanto, el intake C de doce fases no puede avanzar todavía por este servicio.

No se amplían las etapas C reutilizando de forma ficticia verificadores de A/B: no se localizaron contratos verificadores C equivalentes en el servicio actual. La integración correcta exige definir/identificar contratos de expediente y revisión para C y extender el almacén de gobierno existente, conservando autenticación humana, alcance por proyecto, digest, idempotencia y ledger append-only. No se crea otro motor ni otro almacén.

Corrección menor implementada en intake: la aclaración para tipo ausente/inválido ahora enumera NEW, EXISTING e HYBRID; docstring y documentación también reconocen A/B/C. Se añadió prueba para tipo inválido. Los cambios de código y prueba están en esta rama; no se han ejecutado.

**Estado de validación:** inspección estática de archivos y contratos; pytest no ejecutado. No se declara enforcement de Ruta C, gates G0–G11 ni E2E.

## 24.15 Extensión del ledger de gobierno y seam de contratos Ruta C — 2026-12-26

Se amplió `packages/opc_agents/src/opc_agents/governance_gate.py` para admitir decisiones y transiciones C1–C12. Para bases SQLite A/B existentes, la inicialización ejecuta una migración transaccional que reconstruye ambos ledgers, copia las filas, restablece índices y triggers append-only y valida claves foráneas antes del commit. Se conservan los límites de validación históricos del servicio para A1–A10 y B1–B7; C admite 1–12.

`packages/opc_agents/src/opc_agents/lifecycle_service.py` admite `route_c_contracts` solo cuando se inyecta un conjunto exacto de doce contratos `LifecycleContract`. Si no se proporcionan, C falla cerrada. No se declaran verificadores C de dominio implementados: los contratos concretos de expediente/revisión por fase deben conectarse desde implementaciones verificadoras reales. El test con lambdas valida el seam de inyección y el flujo del servicio, no la suficiencia de los contratos de dominio.

Se añadieron pruebas para persistencia C1–C12 (incluido C12), rechazo de rutas/fases inválidas, rechazo sin contratos C y migración de un ledger A/B con decisión y transición preexistentes. La prueba de migración comprueba conservación de registros, integridad referencial y trigger append-only.

**Estado:** cambios y pruebas escritos en la rama de integración. No se ejecutó pytest ni se ejecutó la migración en un entorno local durante esta intervención. Hasta ejecutar las pruebas sobre el HEAD exacto y validar una copia de base real, la migración queda pendiente de verificación. No declarar Ruta C completa, gates G0–G11 aplicados ni E2E.

## 24.16 Corrección del esquema SQLite para transiciones C en bases nuevas — 2026-12-26

La revisión posterior de governance_gate.py detectó una divergencia en el esquema de inicialización: la tabla governance_decisions admitía A/B/C, pero lifecycle_transitions de una base nueva seguía restringida a A/B. Además, authorize_transition rechazaba C aunque record_decision y commit_transition ya contemplaban el flujo de transición.

Corrección implementada en el mismo store:
- El esquema de lifecycle_transitions para bases nuevas admite A/B/C.
- authorize_transition admite C y aplica límites de aplicación A1–A10, B1–B7 y C1–C12.
- La migración de bases A/B existentes mantiene su reconstrucción transaccional y los registros históricos.
- Se añadió una prueba que construye el store desde una base nueva y persiste/recupera una transición C12 completa.

La restricción SQL de etapa continúa siendo el rango estructural 1–12; los límites diferenciados A/B/C se validan en la capa de aplicación. La migración y la nueva prueba siguen sin ejecución local: el cambio corrige la inconsistencia por inspección del código y añade cobertura, pero no se declara PASS.

**Límite vigente:** el servicio de ciclo de vida aún requiere doce contratos C explícitos y no existen en este cambio verificadores de dominio C por fase. Tampoco se demuestra enforcement G0–G11 ni E2E. No se habilita producción.

## 24.17 Contrato integrador ejecutable de Ruta C — 2026-12-26

Se incorporó `packages/opc_agents/src/opc_agents/route_c.py` como contrato integrador de las doce fases híbridas. No reemplaza los contratos de dominio A/B: proporciona una envoltura común, secuencial y verificable para enlazar los resultados por proyecto, solicitud, workstreams, evidencia, revisión y digest.

Controles implementados:
- C1–C12 exigen el conjunto exacto de entregables definido por fase y referencias de evidencia no vacías por cada entregable.
- La partición NEW/EXISTING/SHARED exige IDs únicos, owner/scope, dependencias existentes, ausencia de autorreferencias y owners de proveedor/consumidor para SHARED.
- La partición de workstreams permanece idéntica a lo largo de la cadena de fases; cada fase posterior exige dossier y review aceptados de la fase anterior, enlazados al digest exacto.
- C6 exige una decisión SCC por cada workstream: APPROVED, CONDITIONAL, DEFERRED o REJECTED.
- C10 exige Snapshot ID y SHA-256; C11 exige que el Snapshot coincida exactamente, referencias de autorización SCC e intent existente, y que los workstreams autorizados coincidan exactamente con los aprobados en C6.
- C12 mantiene el mismo Snapshot ID/digest y hereda el conjunto autorizado de C11.
- Los reviews están enlazados al digest del dossier, proyecto, solicitud y fase.

Se conectó `LifecycleGovernanceService` a los verificadores reales de Route C por defecto para C1–C12. La inyección explícita de contratos sigue disponible para pruebas/control especializado, pero ya no es requisito para usar la ruta integrada. El ledger SCC existente continúa siendo el único que persiste la decisión humana y transición; este contrato no crea otro almacén ni autoriza side effects.

Se añadió `tests/test_route_c.py` con pruebas para cadena de doce fases, integridad de digest, workstreams incompletos, owners SHARED, dependencias huérfanas, deriva de partición, decisión por workstream, alcance de autorización y correlación Snapshot.

**Límite importante:** las referencias de evidencia son referencias declaradas y verificadas estructuralmente; este contrato no abre ni autentica por sí mismo los artefactos externos, no ejecuta pruebas de interfaz y no demuestra que un Snapshot/authorization/intent referenciado exista en sus sistemas propietarios. Tampoco sustituye los verificadores A/B de origen por fase. La prueba de código aún debe ejecutarse sobre el HEAD exacto; no se declara PASS ni E2E.


## 24.18 Persistencia del Snapshot y alcance de workstreams en autorización SCC — 2026-12-26

Se extendió el almacén canónico `packages/scc_governance/src/scc_core/execution_governance.py` a schema v5. La autorización persistente ahora incorpora `snapshot_id`, `snapshot_digest_sha256` y `authorized_workstream_ids`; el Dispatch Intent hereda y persiste `snapshot_id`, `approved_snapshot_digest` y el mismo conjunto de workstreams. La migración v4→v5 añade columnas con defaults compatibles para registros históricos; no reescribe ni inventa Snapshot IDs para autorizaciones antiguas.

La creación de un intent para una autorización Route C exige conservar exactamente el Snapshot y el conjunto de workstreams de la autorización. El reintento con la misma idempotency key compara autorización, request digest, Snapshot digest/ID y workstreams; cualquier deriva se rechaza. La API de lectura de autorización e intent expone estos campos. El endpoint SCC de dispatch admite los campos opcionales de Ruta C y, cuando el intent contiene Snapshot, exige coincidencia exacta antes de llamar al runtime.

Se extendió `SCCAuthorizationAdapter` para verificar el Snapshot y workstreams Route C contra los registros de autorización e intent recuperados desde SCC. Se añadieron dos pruebas unitarias del adaptador para scope exacto y discrepancia de workstreams.

**Compatibilidad y límites:** las autorizaciones históricas sin `snapshot_id` permanecen identificadas como legacy y no se convierten automáticamente en autorizaciones Route C. Para una autorización híbrida nueva, el productor de autorización debe proporcionar explícitamente Snapshot ID, digest SHA-256 y workstreams aprobados. Este cambio no crea una autorización adicional ni un ledger paralelo. Tampoco demuestra todavía que el productor de autorización C11 esté conectado a este nuevo contrato, ni que los campos lleguen al worker CAYU en una E2E completa.

**Validación:** cambios escritos en la rama; archivos actualizados mediante commits de GitHub. No se ejecutó pytest, migración SQLite real ni E2E. No declarar PASS, dispatch operativo completo ni producción.


## 24.19 Endurecimiento de tipos y compatibilidad de autorizaciones — 2026-12-25

Se endureció `ExecutionGovernanceStore` en dos puntos: `authorize()` ahora exige tipos explícitos para Snapshot ID y digest, y solo acepta un digest SHA-256 explícito cuando existe Snapshot ID; las autorizaciones legacy mantienen `snapshot_digest_sha256` vacío y siguen usando `request_digest` en el contrato anterior. Esto evita convertir accidentalmente una autorización legacy en Route C o romper compatibilidad por asumir que todo `request_digest` histórico es SHA-256.

`create_intent()` valida que los workstream IDs suministrados sean una lista/tupla de strings no vacíos y sin duplicados antes de normalizarlos. `SCCAuthorizationAdapter` rechaza scopes malformados en las respuestas de autorización e intent, en lugar de ordenarlos o filtrarlos silenciosamente.

**Estado:** cambios escritos en la rama de PR #52. No se ejecutaron pruebas ni migración. El productor C11 sigue sin estar conectado de forma demostrada al contrato extendido; tampoco se ha demostrado todavía el transporte y enforcement de estos campos en el worker CAYU. No declarar C11 cerrado ni E2E.


## 24.20 Despacho gobernado consume autorización Route C preaprobada — 2026-12-25

Se extendió `GovernedDispatchCoordinator.dispatch()` para consumir una autorización Route C ya persistida. Cuando recibe `authorization_id`, compara el payload con el Snapshot ID, digest SHA-256 y workstreams almacenados en esa autorización; cualquier diferencia bloquea el despacho antes de la llamada al runtime. Una autorización legacy no puede transportar campos Route C.

El Dispatch Intent se crea/reutiliza con el mismo `authorization_id` y hereda Snapshot ID, digest y workstreams de la autorización. Se corrigió la separación entre `request_digest` (digest de la solicitud autorizada) y `snapshot_digest_sha256` (digest del Snapshot): no deben tratarse como el mismo valor. El scope se conserva en el payload de operación enviado al runtime.

Se añadieron pruebas para comprobar consumo de autorización previa sin invocar política ni crear una segunda autorización, persistencia del scope en el intent, propagación al payload de runtime y rechazo de workstreams alterados. Las pruebas se añadieron, pero no se ejecutaron.

**Límite restante:** la creación/decisión humana de la autorización Route C C11 debe seguir viniendo del flujo SCC propietario. El contrato Route C valida referencias, pero no se ha localizado un productor de C11 que construya y persista esa autorización con los argumentos extendidos. Tampoco se ha ejecutado el worker CAYU ni verificado recibo E2E.


## 24.21 Conservación del scope Route C hasta el worker nativo CAYU — 2026-12-26

La inspección del seam real encontró una pérdida de contexto entre el endpoint SCC y el task store nativo: `opportunity_dispatch._task_input()` reconstruía una lista blanca del input y omitía `snapshot_id`, `snapshot_digest_sha256` y `authorized_workstream_ids`. Aunque SCC validaba esos campos antes de llamar al runtime y `SCCAuthorizationAdapter` podía verificarlos, el worker recibía una tarea sin el scope Route C explícito. Esto impedía demostrar la verificación de ese alcance en la frontera de ejecución.

Corrección implementada:
- El bridge conserva los tres campos Route C en el input durable de la tarea nativa.
- Rechaza un scope parcial y valida Snapshot ID, SHA-256 lowercase y workstream IDs únicos/no vacíos antes de crear o recuperar la tarea.
- Compara el scope recibido con el scope persistido en el Dispatch Intent SCC antes de crear/recuperar la tarea.
- El schema de `OPPORTUNITY_EVALUATION_INPUT_SCHEMA` permite los campos Route C opcionales, manteniendo `additionalProperties: false`.
- Se amplió `test_opportunity_dispatch.py` para comprobar que Snapshot/digest/workstreams llegan intactos a la tarea y que el fixture del intent conserva el mismo alcance.

La tarea nativa ya pasa el input completo a `SCCAuthorizationAdapter.verify()` en `opportunity_worker.py`. El adaptador compara el scope de la tarea con la autorización y el Dispatch Intent consultados a SCC antes de iniciar el workflow. Esta corrección cierra la pérdida de campos en el bridge; no crea autorización ni almacén nuevo.

**Límites que permanecen:** no se ha identificado/conectado el productor C11 que transforma la decisión humana C6 y el Snapshot C10 en una autorización persistente `ALLOW` mediante `ExecutionGovernanceStore.authorize()`. El bridge exige que el intent ya exista; no debe inventar principal, plan/tarea, policy, límites ni vencimiento. Tampoco se ha ejecutado pytest ni una E2E con worker/SQLite reales. Los cambios están escritos en la rama; no se declara PASS ni C11 completo.


## 24.22 Productor SCC de autorización C11 e idempotencia de autorización — 2026-12-26

Se incorporó `packages/opc_agents/src/opc_agents/route_c_authorization.py` como servicio de aplicación para conectar el ledger humano de SCC con el almacén canónico de autorización de ejecución. El servicio no crea un ledger paralelo y no delega la decisión de política a CAYU.

Precondiciones verificadas:
- Dossier C6 y C10 válidos por contrato, mismo proyecto/solicitud/partición de workstreams y decisiones heredadas.
- C6 y C10 tienen decisión humana APPROVED persistida y transición append-only exacta, vinculadas al digest del dossier.
- C6 contiene al menos un workstream APPROVED; el alcance autorizado se deriva exclusivamente de esas decisiones.
- C10 aporta Snapshot ID y digest SHA-256 lowercase.
- SCC recibe un `execution_principal_id` explícito de su frontera de identidad confiable; no se confunde el revisor humano con la identidad de ejecución.
- El servicio de política SCC decide ALLOW/DENY/REQUIRES_APPROVAL y proporciona policy version, límites y vencimiento. Para ALLOW exige que los límites permitan explícitamente la acción y el motor solicitados.

Persistencia:
- `ExecutionGovernanceStore.authorize()` admite `idempotency_key` opcional y persiste la relación en una tabla auxiliar dentro del mismo SQLite canónico, en la misma transacción que la autorización. No se añade un segundo almacén.
- El fingerprint cubre proyecto, plan, tarea, principal, decisión, policy version, límites, request digest, Snapshot, workstreams y vencimiento. Reutilizar la clave con contenido distinto produce conflicto.
- `get_authorization_by_idempotency_key()` permite recuperar el registro exacto. El productor comprueba scope, decisión, revocación y vencimiento antes de reusar la autorización; después crea/reutiliza el Dispatch Intent con su idempotencia existente.
- Si la autorización se persistió y el proceso cayó antes de crear el intent, el retry recupera esa misma autorización y completa el intent; no crea una segunda autorización ni vuelve a evaluar una política para ese mismo key.

Se añadió `packages/opc_agents/tests/test_route_c_authorization.py` para cubrir approvals C6/C10 persistidas, scope Snapshot/workstream, autorización e intent únicos y retry sin segunda evaluación de política. Se añadieron dos pruebas al test de ExecutionGovernanceStore para idempotencia exacta y rechazo de scope alterado.

**Secuencia correcta de C11:** verificar C6/C10 → obtener decisión de política SCC → persistir/reutilizar autorización → persistir/reutilizar intent → construir el dossier final C11 con las referencias devueltas → revisión/aceptación C11 → transición de ciclo de vida. Esto elimina la circularidad anterior de exigir que el dossier C11 contenga una autorización antes de que SCC la produzca.

**Límites:** el caller debe proporcionar un principal de ejecución obtenido de la frontera confiable SCC, y una política real que autorice explícitamente acción/motor; la política deny-by-default no autoriza. El productor no activa ejecución por sí mismo. No se ejecutó pytest ni E2E en esta intervención; no declarar PASS ni Ruta C completa.


## 24.23 Composición del productor C11 dentro del servicio de ciclo de vida — 2026-12-26

Se conectó el productor C11 al servicio de aplicación de ciclo de vida mediante inyección explícita:
- `LifecycleGovernanceService.authorize_route_c_stage_11()` delega al productor SCC y falla cerrado si no está configurado.
- `build_route_c_lifecycle_service()` compone el servicio de ciclo de vida con `RouteCExecutionAuthorizationService`, el ledger humano y el almacén de ejecución existentes.
- La factory exige que ambos almacenes apunten al mismo archivo SQLite SCC. Rechaza bases separadas y `:memory:`, porque las conexiones SQLite independientes no comparten el mismo estado en memoria.
- Después de preparar la autorización e intent, el llamador construye el dossier C11 con las referencias devueltas; C11 sigue pasando por `LifecycleGovernanceService.advance()` para verificación de dossier, review y transición humana exacta.

Pruebas añadidas:
- `test_lifecycle_service.py`: el seam de preparación C11 falla cerrado cuando no se inyecta productor.
- `test_route_c_authorization.py`: factory conecta los dos almacenes a un único archivo y rechaza bases divididas.

**Estado:** composición implementada en el servicio de ciclo de vida; no se ha identificado aún un endpoint/API o caller productivo que instancie esta factory y ejecute el flujo C6/C10→C11. La factory es el seam canónico disponible, no evidencia de activación en runtime. No se ejecutaron pruebas ni E2E. PR #52 continúa Draft y sin merge.


## 24.24 Registro durable e inmutable de expedientes y revisiones Route C — 2026-12-26

La inspección del API confirmó que no existía un registro durable de dossiers/reviews Route C que permitiera al productor C11 recuperar C6 y C10 por identificador. No se conectó un endpoint que confiara en dossiers enviados por el cliente.

Se añadió `packages/opc_agents/src/opc_agents/route_c_store.py`:
- `SQLiteRouteCStore` persiste dossiers y reviews verificados en el mismo archivo SQLite canónico de SCC.
- Las tablas `route_c_dossiers` y `route_c_reviews` mantienen digest, proyecto, solicitud, fase y contenido JSON.
- Triggers bloquean UPDATE y DELETE; las inserciones son append-only.
- Los IDs son idempotentes solo para contenido idéntico; reutilizarlos con otro contenido produce conflicto.
- La lectura reconstruye dataclasses y vuelve a verificar digest y relación review→dossier.
- La búsqueda por proyecto/solicitud/fase falla si encuentra más de un dossier, exigiendo ID exacto.

Se extendió `LifecycleGovernanceService`:
- acepta el registro Route C como dependencia opcional y comprueba que usa la misma base SCC.
- `authorize_route_c_stage_11_from_store()` recupera C6/C10 y sus reviews por IDs, verifica que las revisiones acepten la fase y que correspondan a los digests persistidos, y solo entonces delega al productor de autorización.
- La factory canónica construye el registro durable junto al productor C11.

Se añadió `test_route_c_store.py` para persistencia/reapertura, verificación de digest, inmutabilidad y correspondencia de reviews. Se ajustó la prueba de composición para comprobar que el registro utiliza la base SCC compartida.

**Límite:** el registro y el método de aplicación están implementados, pero el API WSGI todavía no expone endpoints para registrar/consultar estos expedientes ni para invocar la preparación C11. La integración productiva de esos handlers y la identidad/permisos de revisión siguen siendo necesarias. No se ejecutaron pruebas ni E2E; no declarar cierre de C11.


## 24.25 Frontera HTTP autenticada para preparación C11 — 2026-12-26

Se añadió packages/opc_agents/src/opc_agents/route_c_application.py como fachada de aplicación. No acepta objetos dossier/review ni credenciales desde el cliente: recibe identificadores persistidos C6/C10 y reviews, resuelve la credencial del ledger mediante un credential_resolver de servidor y deriva execution_principal_id exclusivamente de AuthenticatedPrincipal.principal_id.

Se extendió scc_core.api.create_app() con inyección opcional route_c_application y el handler POST /v1/route-c/c11/authorize:
- exige principal_resolver confiable y permiso route-c:authorize-execution;
- falla cerrado con 503 si no se inyecta la fachada;
- delega la operación a la fachada y devuelve referencias de autorización/intent y scope Snapshot;
- no importa opc_agents desde scc_governance, evitando dependencia circular.

Se añadieron pruebas API para servicio ausente, principal ausente, permiso insuficiente, identidad derivada del principal autenticado y rechazo de campos de identidad enviados en el body.

**Límites aún abiertos:** este endpoint solo prepara autorización e intent C11. No existen todavía handlers HTTP para alta/consulta de dossiers y reviews; esos registros deben ser creados por un caller interno de confianza y persistidos en SQLiteRouteCStore. Además, la API no demuestra por sí sola que el caller que persiste una review sea el revisor humano autorizado ni que el review_id esté enlazado al decision_id del ledger; esa correlación debe cerrarse antes de considerar completo el flujo de aprobación. La fachada tampoco queda activa hasta que el composition root inyecte route_c_application y el resolver de credenciales. No se ejecutaron pruebas ni E2E.


## 24.26 Correlación inmutable review Route C ↔ decisión humana SCC — 2026-12-26

Se añadió la tabla append-only route_c_review_decision_bindings en el SQLite canónico. Cada vínculo contiene review_id, decision_id, digest del registro de decisión y fecha. Los triggers impiden UPDATE/DELETE; una review o decisión no puede vincularse a otro registro. SQLiteRouteCStore ahora resuelve el dossier exacto desde el review persistido.

LifecycleGovernanceService.bind_route_c_review_to_decision() valida la review contra su dossier exacto, verifica la decisión humana APPROVED mediante el ledger SCC y exige que exista la transición persistida con el mismo proyecto, solicitud, fase, digest y digest de aprobación. Solo entonces añade el vínculo inmutable. authorize_route_c_stage_11_from_store() exige que los decision_id suministrados coincidan con los vínculos persistidos de C6 y C10 antes de llamar al productor C11.

Se añadió una prueba del vínculo inmutable, idempotencia exacta y rechazo de reasignación. No se ejecutaron tests ni E2E. La vinculación requiere invocar explícitamente el método de lifecycle después de persistir review y transición; aún no hay endpoint de registro/revisión ni composición productiva activa.


## 24.27 Corrección del cableado HTTP C11 y de la sintaxis de la API — 2026-12-26

La relectura del archivo `packages/scc_governance/src/scc_core/api.py` encontró dos defectos introducidos en el handler C11: (1) el código del handler contenía secuencias literales `\\n` en lugar de saltos de línea Python, lo que invalidaba la sintaxis del módulo; y (2) `create_app()` no declaraba el parámetro `route_c_application`, aunque el handler y las pruebas ya intentaban inyectarlo. En consecuencia, la ruta no podía considerarse conectada ni siquiera a nivel de construcción de la aplicación.

Corrección aplicada:
- Se restituyeron los saltos de línea reales en el bloque del handler C11 y en la constante de permiso.
- Se añadió `route_c_application: Any | None = None` a la firma de `create_app()`, manteniendo la inyección opcional y fail-closed cuando no existe fachada.
- Se unificó el manejo de `PermissionError` con los errores de autorización para responder 403, evitando convertir una denegación de la fachada en un 500 genérico.
- Se releyó el archivo desde la rama y se verificó que no quedan secuencias literales `\\n`, que la firma contiene el parámetro y que el handler conserva la resolución de principal y comprobación de permiso antes de delegar.

**Estado de verificación:** corrección escrita y releída en GitHub. No se ejecutó compilación Python, pytest ni prueba HTTP en runtime; no se declara PASS. El composition root sigue sin estar identificado/conectado: la fachada solo queda operativa cuando el ensamblador real de la aplicación inyecta `route_c_application`, el resolver de principal y el resolver confiable de credenciales. Tampoco existen aún endpoints de alta/consulta de dossiers y reviews. PR #52 continúa Draft, abierto y sin merge.


## 24.28 Auditoría del composition root SCC y frontera de despliegue — 2026-12-26

Se inspeccionó el árbol real de la rama, no solo búsquedas de símbolos. Resultado:

- `cayu-app/app.py` declara explícitamente ser el composition root de CAYU 0.28.0. Construye `CayuApp`, stores operativos, provider, environment, agentes y task types. Es el ensamblador del motor operativo y no debe recibir la autoridad ni el ledger de SCC.
- `cayu-app/run.py` invoca `run_project_entrypoint(build_app, ...)`; `deploy/entrypoint.sh`, `Dockerfile` y `compose.yaml` despliegan únicamente el servidor generado CAYU. No son un servidor SCC ni un composition root SCC.
- `packages/scc_governance/src/scc_core/api.py` expone `create_app(service, bearer_token, ...)`, pero no existe en el árbol inspeccionado un módulo de producción que construya `SCCService`, `SQLiteStore`, `SQLiteGovernanceStore`, `ExecutionGovernanceStore`, `RouteCLifecycleApplication` y sus resolvers y luego entregue la app a un servidor WSGI.
- Los usos localizados de `create_app()` pertenecen a pruebas. No se debe confundir la construcción de la app de pruebas con un servidor desplegable.
- `SCCService` usa `DenyByDefaultAuthorizer` cuando no recibe política; su dispatch exige un `GovernedDispatchCoordinator`. No es seguro construir un composition root que sustituya estos componentes por credenciales, identidades o políticas ficticias.
- `RouteCExecutionAuthorizationService` requiere un `ExecutionPolicy` real, un ledger humano, un almacén de ejecución y credenciales/resolvers confiables. La API C11 requiere además un `principal_resolver` autenticado y el permiso `route-c:authorize-execution`. Ninguno debe derivarse de valores del body HTTP ni de valores hardcodeados.

**Conclusión arquitectónica:** el composition root que falta es el de SCC, no el de CAYU. Debe residir en la frontera de despliegue/gobierno SCC y ensamblar las dependencias propietarias de SCC. No se añadió un factory improvisado ni se modificó `cayu-app/app.py`: hacerlo acoplaría el control plane a la aplicación operativa y ocultaría la ausencia de identidad/política/secret management de producción.

**Contrato mínimo para implementarlo:** (1) ruta y permisos del archivo SQLite SCC canónico; (2) fuente de credenciales del ledger humano y resolver de principal autenticado; (3) proveedor de política SCC versionada y deny-by-default; (4) adaptador de runtime CAYU autenticado; (5) configuración de bearer/service secret desde entorno o secret manager, nunca desde código; (6) lifecycle, execution governance y Route C store apuntando al mismo archivo SQLite; (7) health/readiness y cierre ordenado de recursos. La factory debe fallar al arrancar si falta cualquier dependencia obligatoria y no debe habilitar dispatch por defecto.

**Estado:** auditoría estructural completada con archivos y responsabilidades identificados. No existe evidencia de un servidor SCC productivo en esta rama. No se creó ni activó uno porque los proveedores confiables de identidad, credenciales y política no están configurados/identificados. No se ejecutaron pruebas. PR #52 continúa sin merge y sin activación productiva.


## 24.29 Auditoría de identidad, política y runtime CAYU nativo — 2026-12-26

Se inspeccionaron los contratos reales de `identity.py`, `execution_policy.py`, `execution_governance.py`, `runtime.py`, `governed_dispatch.py`, `cayu_native_integration.py`, `cayu_integration.py`, `cayu_ipc.py`, `service.py` y `api.py` en la rama de integración.

**Hallazgos confirmados:**

1. **Identidad:** `AuthenticatedPrincipal` es un contrato de identidad verificada, no un autenticador. `create_app()` requiere resolvers inyectados para usuario y workload; el bearer token de la API es una frontera adicional y no reemplaza esos resolvers. No existe proveedor real de identidad configurado en el repositorio.
2. **Política:** `DenyByDefaultExecutionPolicy` mantiene el cierre seguro. `AllowPolicyFromConfig` solo comprueba allowlist de acciones y límites globales de tokens; no restringe principal, proyecto, plan, tarea, motor ni contexto, y su expiración debe ser válida y futura al evaluar. Por tanto, no es una política productiva suficiente para autorizar ejecución multiusuario ni Route C. No se debe habilitar con una lista de acciones genérica.
3. **Gobernanza durable:** `ExecutionGovernanceStore` persiste autorizaciones, intents, claims y fencing en SQLite. `GovernedDispatchCoordinator.dispatch()` admite el camino preautorizado con `authorization_id`, digest exacto, motor y Snapshot/workstreams; también conserva un camino de autorización automática mediante policy cuando no se entrega `authorization_id`. Ese segundo camino no sustituye el contrato C11 y no debe utilizarse para despachar un Snapshot Route C.
4. **Runtime:** existen dos adaptadores explícitos: HTTP (`CayuHTTPTransport`) y local nativo IPC (`CayuIPCTransport`). `build_native_cayu_scc_integration()` compone runtime, evidence verifier y dispatcher, pero no inicia CAYU, no prueba health durante la construcción y deja `execution_enabled=False` por defecto. El gateway Unix socket de CAYU debe existir y aplicar su propio allowlist/protocolo. El builder HTTP también es solo un ensamblador de adaptadores.
5. **Servicio/API:** `SCCService` exige `GovernedDispatchCoordinator` para dispatch y bloquea la ruta directa al runtime. Sin embargo, el handler genérico `POST /v1/operations/dispatch` llama al método de servicio sin pasar autorización C11; ese handler corresponde al flujo genérico policy→authorization y no es un endpoint de dispatch preautorizado Route C. No se debe presentar como sustituto de C11.
6. **Composición:** los builders nativos/HTTP no construyen el proveedor de identidad, el resolver de credenciales del ledger humano, la policy contextual ni el servidor WSGI. La ausencia de composition root SCC permanece confirmada.

**Decisión de integración:** no crear un segundo runtime ni fusionar el gateway CAYU dentro de SCC. El próximo seam debe ser el composition root propio de SCC, pero solo después de disponer de proveedores concretos de identidad humana/workload, credenciales del ledger, política contextual versionada y secretos. El root debe seleccionar explícitamente un único transporte CAYU (IPC nativo preferido para despliegue local; HTTP solo si el despliegue lo requiere), compartir el SQLite canónico, construir la fachada Route C y exponer readiness separado de liveness. La ejecución seguirá deshabilitada por defecto.

**No se modificó código de seguridad ni se habilitó ejecución:** no hay proveedor confiable real que permita completar esos enlaces sin inventar identidad, secretos o permisos. No se ejecutaron tests, compile, health check ni E2E. El código existente fue inspeccionado y sus SHA quedaron identificados durante la auditoría; PR #52 continúa Draft, abierto y sin merge.


## 24.30 Auditoría de despliegue SCC, gateway IPC y contrato HTTP Route C — 2026-12-26

Se inspeccionaron el árbol completo de la rama, `.env.example`, `Dockerfile`, `compose.yaml`, `deploy/entrypoint.sh`, `deploy/README.md`, `docs/governance/SCC_HTTP_API.md`, el script de reconciliación y los tests del bootstrap HTTP/IPC.

**Hallazgos:**

- Los artefactos Docker/Compose/entrypoint despliegan únicamente CAYU 0.28.0. No existe servicio SCC en Compose, servidor WSGI SCC, supervisor ni composition root productivo SCC.
- `run_scc_reconciliation.py` es un worker de reconciliación que requiere una base SCC ya existente y credencial de readback CAYU. No inicia la API SCC y no resuelve identidad humana/workload.
- `.env.example` documenta solo credenciales de operador CAYU; no define secretos SCC, principal resolver, workload resolver, credenciales del ledger humano ni política contextual.
- El builder nativo IPC y sus pruebas existen. Las pruebas usan un socket simulado; el árbol no contiene un gateway IPC productivo del lado CAYU. Por tanto, el protocolo cliente tiene cobertura de contrato, pero no hay evidencia de gateway desplegable.
- El test de bootstrap HTTP construye el adaptador con ejecución deshabilitada y una policy deny-by-default; no acredita conectividad ni ejecución real.
- La documentación HTTP no reflejaba todavía el endpoint C11 añadido a la API. Se actualizó `docs/governance/SCC_HTTP_API.md` con su permiso, body permitido, validaciones, dependencia de fachada y límites. También se documentó que CAYU deployment y SCC deployment son fronteras separadas.

**Decisión:** no agregar SCC al contenedor CAYU ni inventar un gateway IPC. El despliegue SCC debe ser un servicio separado, con un punto de entrada propio y proveedores reales. Antes de implementar ese punto de entrada, deben identificarse los mecanismos de identidad y credenciales que ya operan en el entorno de despliegue; los tests actuales solo proporcionan dobles de prueba y no son proveedores de producción.

**Estado:** documentación de API actualizada y releída pendiente de verificación final; no se modificó código de runtime, no se añadieron credenciales, no se habilitó ejecución y no se ejecutaron tests/health/E2E. El siguiente paso es completar la matriz de contratos de configuración y localizar el mecanismo de autenticación existente en el entorno real antes de construir el servicio SCC. PR #52 permanece Draft, abierto y sin merge.


## 24.31 Auditoría de identidad y normalización del ledger Route C — 2026-12-26

Se inspeccionaron en la rama activa `scc_core/identity.py`, `scc_core/api.py`, `scc_core/project_access.py`, `scc_core/operation_authority.py`, `route_c_application.py`, la configuración de deployment y los tests de API/composición.

**Contrato de identidad observado:**

- `AuthenticatedPrincipal` es una aserción de identidad ya verificada. El propio módulo declara que no autentica credenciales y que solo debe ser construido por un verificador o middleware confiable.
- `create_app()` aplica un bearer token compartido como primera frontera de servicio. Ese token no representa una identidad humana multiusuario y no sustituye a `principal_resolver` ni a `workload_principal_resolver`.
- Las rutas C11, Copilot y ejecución exigen resolvers inyectados y permisos explícitos; si el resolver falta, la ruta falla cerrada. No se encontró implementación de proveedor OIDC/JWT/JWKS ni configuración de issuer/audience/keys que permita afirmar que exista autenticación de producción.
- `ProjectAccessStore` implementa ACL por proyecto, pero consume un `principal_id` ya confiable; no autentica al sujeto.
- `OperationAuthorityResolver` reconstruye la cadena de autoridad desde registros SCC durables; es verificación de autoridad de ejecución/reconciliación, no proveedor de identidad.
- `RouteCLifecycleApplication` resuelve la credencial del ledger mediante una función de servidor inyectada. No hay contrato de secretos ni implementación productiva de ese resolver en el deployment inspeccionado.
- `.env.example` contiene credenciales de operador CAYU únicamente. No se deben reutilizar como identidad humana SCC.

**Corrección de código:** `LifecycleGovernanceService` comparaba la identidad del archivo SQLite Route C y del ledger de ciclo de vida mediante igualdad literal de cadenas, aunque la fábrica ya comparaba rutas normalizadas. Se cambió la validación para resolver ambas rutas con `Path.expanduser().resolve()`, rechazar `:memory:` y fallar si las rutas no identifican el mismo archivo. Se amplió el test de composición para usar una ruta absoluta y otra relativa al mismo archivo, cubriendo el caso que antes se rechazaba.

**Límites y decisión:** no implementar autenticación por headers arbitrarios, no elevar el bearer token compartido a identidad de usuario y no añadir un proveedor criptográfico sin issuer, audience, claves, política de rotación y fuente de configuración verificables. El siguiente seam de seguridad es una integración explícita con el proveedor real del entorno y un resolver de credenciales del ledger; ambos deben tener tests de firma/claims, expiración, audiencia, revocación, separación humano/workload y denegación por defecto.

**Verificación:** los cambios se escribieron en la rama PR #52. No se ejecutaron pytest, lint, compile, tests de integración ni pruebas contra un proveedor real; por tanto, el nuevo caso está añadido pero no se declara PASS. No se modificó deployment, no se añadieron secretos y no se habilitó ejecución productiva.


## 24.32 Diferenciación de autenticación CAYU operador y workload SCC — 2026-12-26

Se inspeccionaron de nuevo los archivos activos de la rama: `cayu-app/README.md`, `cayu-app/pyproject.toml`, `packages/scc_governance/src/scc_core/api.py` y `packages/scc_governance/tests/test_scc_api.py`.

**Evidencia de CAYU 0.28.0:**

- `[tool.cayu.serve].auth` apunta a `cayu.server.environment_auth:OPERATOR_BASIC_AUTH`.
- El servidor de deployment requiere `CAYU_OPERATOR_USERNAME` y `CAYU_OPERATOR_PASSWORD` y utiliza HTTP Basic para el Developer Dashboard.
- El README exige exponer el listener HTTP únicamente detrás de un proxy TLS confiable.
- Esta credencial autentica al operador del dashboard CAYU. No acredita identidad de worker CAYU ante SCC, no establece issuer/subject/motor para workload y no reemplaza el resolver de identidad humana SCC.

**Evidencia de SCC:**

- `create_app()` exige un bearer token compartido no vacío como frontera inicial de servicio y compara el header Authorization mediante `hmac.compare_digest`. El docstring declara expresamente que ese token no es un sistema de identidad multiusuario.
- `principal_resolver` y `workload_principal_resolver` son dependencias inyectadas. La API valida que devuelvan `AuthenticatedPrincipal` y comprueba permisos, pero no implementa por sí misma verificación criptográfica de identidad.
- El resolver usado por `test_scc_api.py` es `trusted_workload_test_resolver`, un doble de test que lee `scc.authenticated_principal` del entorno WSGI y construye una identidad con issuer `test-workload-issuer`. El propio docstring lo califica como test double; no debe reutilizarse en deployment.
- No se encontró en esta rama un módulo activo `workload_auth.py`, `server.py` o `motor_registry.py` que implemente el proveedor HMAC/workload descrito en documentación histórica o resultados de búsqueda indexados. Los paths históricos no existen en el HEAD auditado y no se consideran evidencia de código activo.

**Consecuencia:** no conectar la autenticación Basic de CAYU al resolver humano ni al resolver de workload SCC. Tampoco presentar el bearer compartido como identidad de usuario. El deployment SCC sigue sin composition root ni proveedores de identidad productivos acreditados.

**Siguiente implementación autorizable técnicamente:** seleccionar primero el mecanismo de identidad humana real disponible en el entorno y definir el contrato de claims confiables. Para workload, implementar/verificar un verificador de credenciales machine-to-machine con issuer, audience, motor, subject, expiración, key id, rotación y protección anti-replay persistente; integrar su resultado con `workload_principal_resolver`. No aceptar identidad desde JSON ni desde headers arbitrarios. Añadir pruebas negativas de firma inválida, audiencia/issuer incorrectos, expiración, replay, motor no autorizado y separación entre identidad humana y workload.

**Estado:** auditoría de código/documentación completada. No se cambió el contrato de autenticación ni se habilitó deployment. No se ejecutaron tests, lint, compile ni E2E. La rama no dispone de proveedor humano real; no se inventa uno para cerrar artificialmente esta brecha.


## 24.33 Absorción de identidad workload y servicio SCC en la línea canónica — 2026-12-26

Se contrastaron PR #29–#32 con el HEAD de esta rama. El código de identidad HMAC, Motor Registry, bootstrap administrativo, servidor SCC y deployment existía en una cadena separada de PRs, pero no estaba absorbido en la línea #51/#52. La ausencia se comprobó directamente: los módulos `workload_auth.py`, `motor_registry.py`, `server.py`, `Dockerfile.scc` y el servicio SCC de Compose no existían en el HEAD previo de esta rama.

**Absorción realizada en esta rama de integración:**

- Se incorporaron `workload_auth.py` y `motor_registry.py` desde la implementación previamente validada de PR #29.
- Se incorporó el bootstrap de una sola vez mediante `scc-admin bootstrap-motor`, reutilizando el mismo Motor Registry y sin crear un segundo ledger ni permisos de despacho.
- Se incorporó `AuthenticatedPrincipal.motor_id` para transportar la identidad de motor verificada.
- Se conectó `WorkloadTokenVerifier` al `create_app()` canónico cuando existe configuración protegida `SCC_WORKLOAD_TOKEN_KEYS`; los resolvers explícitamente inyectados continúan disponibles para pruebas.
- Las mutaciones de ciclo de vida worker verifican también la vinculación activa issuer/subject/motor en el Motor Registry.
- Se incorporaron `scc_core.server.create_deployment_app()`, `Dockerfile.scc` y el servicio SCC separado en `compose.yaml`, manteniendo CAYU en su propio servicio, puerto y volumen.
- Se portaron las pruebas de identidad, API, bootstrap, servidor y frontera multiproceso, además de la prueba del cliente OPC.
- Se restauró en CI el job de construcción y liveness aislado del contenedor SCC.

**Límites que permanecen explícitos:**

1. La implementación de PR #24 es un proveedor humano de desarrollo, no un IdP productivo. No se elevó a producción ni se inventó un proveedor externo.
2. El servidor SCC incorporado usa un runtime deliberadamente no disponible; el servicio de identidad/worker puede arrancar y responder, pero no se declara dispatch productivo.
3. La fachada Route C y el resolver de identidad humana/credenciales del ledger todavía requieren composición con un proveedor humano confiable y una política contextual aprobada. El servidor básico no los configura automáticamente.
4. El bootstrap CLI registra el motor y la vinculación workload; `operator_id` es un rótulo de auditoría declarado, no identidad humana autenticada.
5. Los secretos reales, la provisión del motor, la rotación/revocación operativa y el despliegue local no se han ejecutado desde esta intervención.

**Validación:** las suites de PR #29 y #32 tienen ejecuciones históricas satisfactorias en sus HEAD originales. La absorción en esta rama es un HEAD nuevo y debe validarse de nuevo. No se hereda el PASS histórico. La ejecución de CI del HEAD previo `d032bfed` falló en los tres jobs; por eso la validación de esta nueva integración es obligatoria.

**Estado:** código y pruebas portados a `integration/canonical-e2e-routes-20261225`; PR #52 permanece abierto, Draft y sin merge. No se habilitó producción. Próximo paso: inspeccionar el resultado del nuevo CI, corregir cada fallo y completar las pruebas de integración de la composición SCC/Route C y el ciclo worker.


## 24.34 Correcciones derivadas del CI y estado de validación — 2026-12-26

Se recuperaron los logs del workflow del HEAD anterior `d032bfed`. Los fallos reales fueron:

- CAYU `cayu check`: `NameError: name 'true' is not defined`, originado por el booleano JSON escrito como literal Python en el schema de `cayu-app/operations/opportunity_tasks.py`.
- OPC Agents: 23 errores de colección por `ModuleNotFoundError: No module named 'scc_core'`; el job aislado de OPC no incluía el source package SCC en `PYTHONPATH`.
- SCC Governance: 2 fallos; token de fencing cero respondía 400 cuando el contrato de la prueba lo clasifica como claim obsoleto (409), y una prueba de migración seguía esperando schema v4 aunque el contrato actual declara `SCHEMA_VERSION = 5`.

**Correcciones aplicadas en la rama:**

1. Se corrigió `true` a `True` en el schema Python de la tarea CAYU.
2. Se amplió el `PYTHONPATH` del job OPC a `src:../scc_governance/src`, resolviendo la dependencia fuente real entre paquetes en el monorepo.
3. Se ajustó la validación de fencing para que el entero cero llegue a la comprobación de propiedad/token y se clasifique como claim obsoleto, mientras valores negativos o tipos incorrectos continúan siendo inválidos.
4. Se actualizó la prueba de migración v1 para exigir la versión canónica actual v5, conservando la comprobación de la tabla de capacidad.

**Estado de validación:** los cambios se publicaron en la rama, pero no se ha obtenido todavía un nuevo workflow asociado al HEAD posterior a estas correcciones. Los resultados previos (580 passed, 2 failed, 34 subtests en SCC) describen el HEAD anterior y no validan estas correcciones. No declarar CI verde.

Siguiente paso: ejecutar el workflow completo sobre el HEAD actualizado y corregir cualquier fallo adicional. Después validar el contenedor SCC, el bootstrap de prueba, la autenticación worker y la cadena de ejecución/reconciliación. PR #52 continúa abierto, Draft y sin merge.


## 24.35 Credenciales independientes en la frontera SCC ↔ CAYU — 2026-12-26

Se revisó la ruta HTTP de oportunidad en `cayu-app/integrations/http/__init__.py` y el cliente en `packages/opc_agents/src/opc_agents/scc_dispatch.py`. La frontera SCC→CAYU utiliza `CAYU_SCC_DISPATCH_TOKEN` para proteger el endpoint interno de CAYU. La comunicación CAYU→SCC usa `SCC_API_BASE_URL` y `SCC_API_BEARER_TOKEN`; las mutaciones de worker además usan `SCC_WORKLOAD_TOKEN_KEYS` y el token HMAC de un solo uso.

Se añadió `CAYU_SCC_DISPATCH_TOKEN` a `.env.example` como secreto independiente. No debe reutilizarse como bearer SCC ni como clave HMAC. El secreto HMAC del cliente CAYU debe corresponder al key id configurado en `SCC_WORKLOAD_TOKEN_KEYS`; la clave se comparte únicamente entre esos dos componentes y nunca se publica.

**Estado:** documentación de configuración actualizada. No se configuraron secretos reales ni se ejecutó una llamada E2E contra servicios levantados. La presencia de rutas y clientes no demuestra conectividad operativa. Próxima validación: comprobar ambos sentidos de la frontera en un entorno aislado y verificar rechazo de credenciales incorrectas.


## 24.36 HMAC dispatch identity and Route C regression fixes — 2026-12-26

La primera ejecución posterior a la absorción de workload identity encontró fallos nuevos que no podían resolverse únicamente copiando los módulos:

- El cliente OPC todavía no emitía el token HMAC por operación; se portó el cliente de PR #32 que firma tokens cortos con `kid`, issuer, subject, motor, audiencia, iat, exp y JTI único. El cliente ya no transmite `worker_id` en JSON.
- El API SCC ahora deriva el propietario del claim como `workload:` + SHA-256(issuer + NUL + subject), después de verificar el token y el binding activo en Motor Registry. No acepta identidad de worker desde el cuerpo HTTP.
- Se definió `_route_c_contracts()` con doce contratos integrados, enlazados a los verificadores de dossier/review Route C.
- Se corrigió la verificación de Route C para conservar y validar las decisiones C6 en las fases 7–12, en vez de rechazarlas después de C6.
- Se corrigió el test de autorización C11 para resolver las rutas relativas/absolutas al mismo archivo SQLite.
- Se corrigió la comparación del digest del Snapshot: el API del Dispatch Intent expone el valor como `approved_snapshot_digest`, no como `snapshot_digest_sha256`.
- Se corrigió el test multiproceso para capturar `urllib.error.HTTPError` con su nombre cualificado.

El workflow anterior a estas correcciones registró fallos en esas áreas; no se heredan como PASS. La nueva ejecución debe confirmar el comportamiento de los cuatro jobs sobre el HEAD que incluye estos cambios. La identidad workload se deriva del principal verificado; el cliente no puede elegir el fencing owner mediante JSON.


## 24.37 Segunda validación CI y corrección del test de tampering — 2026-12-26

Workflow GitHub Actions `51893144272`, sobre HEAD `ee9e09f16c8082607e3450a1d91a641cd8b54e76`:

| Job | Resultado |
|---|---|
| CAYU app: `cayu check` + pytest + ArtifactStore | PASS |
| SCC container: build + isolated liveness | PASS |
| OPC Agents | PASS |
| SCC Governance | 601 passed, 1 failed, 34 subtests passed |

El único fallo SCC fue `test_workload_token_is_single_use_and_tamper_evident`. La prueba alteraba el último carácter Base64URL de la firma. Ese carácter contiene bits de padding no significativos y la mutación podía decodificar al mismo byte; el test no garantizaba alterar la firma criptográfica. Se corrigió para alterar un carácter inicial de la firma, que sí cambia el material firmado y debe producir rechazo HMAC.

La corrección está publicada en el HEAD posterior `1ba81627395593b4806eec4125818887e72124ae`. Todavía no hay una nueva ejecución CI asociada a ese HEAD. Por tanto, la suite SCC queda pendiente de reejecución; no declarar PASS. Los otros tres jobs sí pasaron en la ejecución anterior.


## 24.38 Precisión de la prueba de integridad HMAC — 2026-12-26

La prueba de tampering se modificó para alterar un carácter significativo del segmento de firma, no el último carácter Base64URL cuyos bits de padding pueden no cambiar el byte decodificado. La verificación criptográfica de producción no se debilitó ni se modificó: el cambio es exclusivamente en la construcción del caso adversarial. El nuevo test está escrito en `packages/scc_governance/tests/test_scc_workload_identity.py`; falta su reejecución en CI sobre el HEAD que lo contiene.


## 24.39 HEAD de revalidación integral — 2026-12-26

Se crea una rama de revalidación a partir del HEAD de integración `cb370bfde805dd2d0c5eca0426b5220fdc0b33d8`. Incluye la absorción de workload HMAC, Motor Registry, servidor SCC aislado, bootstrap, cliente OPC con tokens de un solo uso, derivación de worker ID desde issuer/subject autenticados, contratos Route C de doce fases y las correcciones de regresión registradas en 24.34–24.38.

La ejecución anterior `51893144272` confirmó CAYU, OPC y el contenedor SCC en PASS; SCC Governance registró 601 passed y un único fallo en la prueba de tampering por alterar bits de padding Base64URL. La prueba se corrigió para alterar un byte efectivo de la firma. Esta rama se utiliza para obtener una nueva ejecución CI sobre el código corregido, no para declarar el resultado anticipadamente.


## 24.40 Absorción de D3, decisiones de recursos e identidad local de desarrollo — 2026-12-26

Se amplió la auditoría a la cadena PR #23–#28. Se comprobó que contenía capacidades exclusivas ausentes de la línea #52 y se incorporaron al mismo árbol, sin crear un segundo SQLite ni otro motor:

- **D3 / preparación de encargos:** `agent_preparation.py`, `lifecycle_preparation.py`, el contexto de ciclo de vida y el endpoint `POST /v1/lifecycle/preparations`. El endpoint exige principal confiable y permiso `lifecycle:prepare`, ensambla Project Director + Project Memory + Copilot Memory desde el SQLite canónico, verifica digest del contexto y persiste evidencia inmutable en el `audit_events` existente. El resultado es `PREPARED_PENDING_SCC_APPROVAL`; no autoriza ni despacha.
- **Agent Director:** `ProjectContext` incorpora `lifecycle_context` y su digest SHA-256; ambos quedan vinculados en el prompt manifest como evidencia no confiable, no como instrucciones.
- **Identidad local de desarrollo:** se incorporó `DevelopmentIdentityProvider`, pruebas de integración Copilot y el CLI `scc-dev-idp`. Solo se habilita con `SCC_ENVIRONMENT=development` y `SCC_DEV_IDP_ENABLED=true`. No es proveedor productivo ni se usa como identidad humana de producción.
- **Decisiones de recursos:** se incorporaron la tabla append-only `governance_resource_decisions` (separada de `governance_decisions`, que conserva las decisiones de gates del ciclo de vida), sus triggers, validaciones de digest, idempotencia y revocación; además `GovernanceDecisionService` con política inyectada.
- **Revisiones de recursos:** `GovernanceResourceStore` registra revisiones inmutables de `project_profile_revision` y `preparation_bundle_revision`, en el mismo archivo SQLite. `build_governance_decision_service()` compone recursos y decisiones sobre el mismo `SQLiteStore`.
- **Documentación especializada:** se absorbieron los contratos D3, auditoría de decisiones, identidad de desarrollo, base de decisiones, servicio de decisiones, revisiones de recursos y los expedientes E2E de aceptación y rutas.

**Límites preservados:** el proveedor de desarrollo no sustituye un IdP humano productivo; GovernanceDecisionService exige un authorization_resolver real y no crea roles por defecto; el adaptador D3 debe ser inyectado por el host y no produce aprobación, dispatch ni ejecución; las revisiones de recursos no implican aprobación. El servicio SCC predeterminado continúa fail-closed para runtime productivo.

**Validación:** estas absorciones se incorporaron después del workflow verde 51893386256, por lo que todavía requieren una nueva suite completa. No heredan automáticamente el PASS anterior. Próximo paso: ejecutar CI de PR #52 sobre el HEAD que contiene 24.40 y corregir fallos reales. No fusionar PR #52 a main ni habilitar producción.


## 24.42 Resolución de conflictos de esquema y composición D3 — 2026-12-26

La validación del HEAD previo encontró dos problemas de integración:

1. La tabla `governance_decisions` ya pertenece al ledger de decisiones de gates A/B/C gestionado por `SQLiteGovernanceStore`. El ledger de decisiones de recursos tenía un esquema distinto y colisionaba con ese nombre. Se separó correctamente como `governance_resource_decisions`, manteniendo ambos dominios en el mismo SQLite canónico y sin duplicar el almacén: gate decisions siguen en `governance_decisions`; approvals de project profile/preparation bundle en `governance_resource_decisions`.
2. `copilot_http.py` pasaba el adaptador D3 a `SCCCopilot`, cuyo constructor no lo acepta. Se corrigió la composición: el adaptador se entrega a `create_app()` y no al objeto Copilot. La factory desde environment también propaga el adaptador.

Se añadió prueba de composición para demostrar que `GovernanceResourceStore` y `GovernanceDecisionService` comparten el `SQLiteStore` canónico. Se mantuvo la separación de responsabilidades: D3 prepara; el ledger de gates registra decisiones de ruta; el ledger de recursos registra aprobaciones de revisiones; SCC policy decide; CAYU ejecuta.

El workflow anterior registró CAYU y contenedor SCC en PASS, mientras OPC y SCC fallaron por esos dos conflictos. Las correcciones están publicadas; se requiere una nueva corrida integral antes de declarar absorbido/validado el bloque PR #23–#32.


## 24.45 IK_llama, catálogo de capacidades, OpenCode y límites de ejecución nativa — 2026-12-26

Se absorbió el PR #44: CAYU 0.28.0 incorpora IK_llama.cpp como provider opcional explícito mediante Chat Completions OpenAI-compatible. La selección requiere `CAYU_PROVIDER=ik-llama`, `IK_LLAMA_BASE_URL` y un `CAYU_MODEL` exacto expuesto por `/v1/models`; el uso de HTTP plano queda restringido a loopback. Se añadieron la configuración visible no secreta, el catálogo de capacidades, pruebas del provider y documentos de arquitectura/selección.

También se absorbieron la matriz de 23 capacidades OpenCode y el plan de integración de fases 1–5. **Son una matriz y un plan, no la implementación operativa de las 23 capacidades.** El catálogo actual no es un router dinámico multi-capacidad. CAYU sigue siendo el único motor operativo; OpenCode, IK_llama y los especialistas son capacidades.

Se absorbieron la auditoría de rutas A/B, la evidencia de dependencias PR, la documentación de aislamiento de Human Review, el mapa maestro de arquitectura y el registro de versiones upstream. Se restauró expresamente la exclusión de CAYU 0.27.0: no se copia ni ejecuta en la línea activa; la evidencia histórica de Git puede permanecer.

**Brecha técnica de producción confirmada por el mapeo nativo:** el adapter actual todavía llama `CayuApp.create_task`; no expone el recibo durable de `TaskCreationOperation`. La E2E de una tarea no prueba replay atómico tras timeout ambiguo. La siguiente integración requiere una frontera pública soportada en CAYU 0.28.0; no se permite acceso privado al task store ni un segundo motor.

Referencias especializadas: `CAYU-0.28.0-SCC-INTERFACE-MAPPING.md`, `docs/IK-LLAMA-PROVIDER.md`, `docs/CAYU-CAPABILITY-SELECTOR.md`, `docs/OPENCODE-23-CAPABILITIES-INTEGRATION-PLAN.md`, `docs/INTEGRATION-AUDIT-ROUTES-A-B-20261225.md` y `cayu-app/docs/EXECUTION_PROFILE_LOCAL_DEV.md`.


## 24.46 Endurecimiento de Design Standard — 2026-12-26

Se realizó una segunda pasada de endurecimiento sobre la implementación ejecutable del estándar de diseño:

1. La fase 8 ya no acepta un identificador de revisión arbitrario: exige una revisión formal APPROVED existente y perteneciente al mismo proyecto.
2. La revisión formal valida la estructura de hallazgos y condiciones; APPROVED no puede conservar hallazgos ni condiciones pendientes.
3. El revisor formal debe ser independiente de los propietarios de todos los artefactos vigentes, además de mantenerse la revisión independiente por artefacto.
4. El Snapshot congelado incorpora el contenido completo de la evidencia de cada fase, su digest, estado y autor. Su hash queda vinculado a la evidencia, no solamente al estado READY.
5. La escritura de fases y la congelación del baseline se serializan con transacciones SQLite de escritura inmediata para reducir carreras entre escritores concurrentes.
6. Verificación y aceptación validan el formato SHA-256 del Snapshot y los campos de actor/evidencia antes de persistir.
7. La API de Design Standard valida campos obligatorios y opcionales por endpoint y rechaza campos desconocidos o ausentes como errores de validación.

**Límite de verificación:** estos cambios están publicados en la rama de integración, pero no se declara suite ejecutada ni CI verde sobre el nuevo HEAD. Tampoco se declara E2E real de CAYU. Permanecen pendientes la comprobación automatizada del HEAD exacto, la autenticidad de referencias externas de evidencia, la garantía de identidad humana productiva y la atomicidad distribuida entre la autorización SCC existente y el estado del Snapshot. PR #52 permanece abierto como Draft; no se fusiona ni se habilita ejecución productiva.

8. Una decisión terminal de aceptación queda protegida contra una segunda decisión contradictoria sobre el mismo Snapshot; la selección de la revisión formal más reciente usa orden determinista.



## 24.47 Endurecimiento de calidad de evidencia por fase y Ruta Q — 2026-12-26

Se reforzaron los contratos ejecutables de las fases 1–9 y el recorrido Q:

- **Discovery:** exige hallazgos, segmentos, alternativas, fuentes, tamaño de muestra, confianza y limitaciones.
- **Prefactibilidad:** exige opciones, restricciones, riesgo/costo preliminar, rango de costo, hipótesis de beneficio y comparación estructurada.
- **Factibilidad:** exige evaluación técnica/económica, cronograma, riesgos, TCO, dependencias, sensibilidad y capacidad de entrega.
- **Decisión de inversión:** exige referencia y responsable de decisión, criterios, alternativas descartadas, condiciones y justificación. CONDITIONAL_GO requiere condiciones; NO_GO requiere alternativas descartadas.
- **Definición del producto:** exige requisitos, alcance, métricas de éxito, exclusiones, criterios de aceptación, priorización y trazabilidad.
- **UX/UI/arquitectura:** exige UX, UI, arquitectura, ADR, accesibilidad, validación de usabilidad, atributos de calidad y referencias al sistema de diseño.
- **Seguridad e integración:** exige threat model, contratos de integración, estrategia de pruebas, clasificación de datos, controles de seguridad, privacidad, modos de fallo y observabilidad.
- **Revisión formal:** conserva la vinculación a una revisión APPROVED real y exige referencias de evidencia en la fase.
- **Línea base:** exige especificación técnica, plan de implementación, criterios de aceptación, estrategia de release/rollback, recursos y control de cambios.

Las fases 0–9 exigen referencias de evidencia no vacías. Se validan tipos y semántica: arreglos, objetos, texto, números no negativos, rangos de confianza/probabilidad y rechazo de campos desconocidos.

**Ruta Q** incorpora requisitos adicionales por fase: señal de calidad estructurada; taxonomía de defectos, población afectada y baseline/objetivo medible; contención y registro de riesgos; análisis de causa raíz, costo correctivo y probabilidad de recurrencia; responsable de decisión y disposición del riesgo residual; requisitos correctivos y criterios de regresión; recorridos de usuario y accesibilidad; matrices de pruebas de regresión/seguridad y observabilidad; evaluador de calidad independiente; umbrales de salida, ventana de monitoreo y disparadores de reapertura. El objetivo de calidad debe superar el baseline medido y el evaluador independiente no puede ser el revisor formal.

**Límite:** SCC valida estructura y consistencia de la evidencia declarada; no demuestra por sí solo que las entrevistas, estimaciones, análisis de seguridad o resultados de pruebas sean auténticos. La autenticidad de fuentes, credenciales del evaluador y E2E operativo siguen requiriendo verificación específica.

9. La revisión formal se vincula a una ruta concreta. No puede registrarse antes de que las fases 0–7 de esa misma ruta estén READY; la fase 8 solo acepta la revisión APPROVED del mismo proyecto y ruta. Se incorpora migración compatible para la columna de ruta; las revisiones históricas migradas quedan asociadas por defecto a A y no se reutilizan para otra ruta.



## 8.1 Hallazgos de enforcement del ciclo de vida — 2026-12-26

La revisión de código de la rama documental identificó dos brechas que impiden declarar enforcement completo de la secuencia de ingreso:

1. **Desalineación de Ruta A.** `project_intake.py` expone doce fases A1–A12. En cambio, `lifecycle_service.py` define diez contratos A1–A10 y actualmente asocia A1 con estudio preliminar, A2 con preinversión, A3 con product blueprint y A4 con factibilidad. Esta correspondencia no representa de forma inequívoca la secuencia normativa Discovery → prefactibilidad → factibilidad → decisión SCC → definición. No renumerar ni reutilizar contratos hasta elaborar una tabla de equivalencia de artefactos, decisiones y datos persistidos; preservar compatibilidad histórica.
2. **Secuencialidad no demostrada en persistencia.** `LifecycleGovernanceService.advance()` valida dossier/review y delega en `SQLiteGovernanceStore.commit_transition()`. El método persistente comprueba principal humano, rol, decisión exacta, alcance, digest e idempotencia. En la implementación inspeccionada no consulta ni exige que la etapa predecesora del mismo proyecto/ruta haya sido aceptada. Por tanto, la persistencia no prueba por sí sola que el ciclo no pueda saltarse etapas.

**Bloqueo de aceptación:** no declarar el lifecycle A/B/C endurecido en runtime hasta resolver ambos puntos con migración compatible, pruebas de secuencia/rechazo, replay, concurrencia y recuperación. No basta con añadir una validación solo en memoria o en el servicio HTTP; el control de orden debe ser transaccional en el almacén canónico SCC.

La verificación anterior es una inspección estática del código en `docs/intake-evaluation-sequence-20261226`; no es resultado de pruebas ejecutadas.


## 8.2 Separación de fases canónicas y contratos históricos de Ruta A — 2026-12-26

Se establece que las doce fases canónicas A1–A12 de `project_intake.py` representan el proceso de producto y gobernanza del encargo. Los diez contratos A1–A10 de `LifecycleGovernanceService` representan contratos históricos de dossier/revisión y entrega. No son dos numeraciones equivalentes. El ledger de transiciones ahora exige el prefijo completo de contratos históricos y congela la ruta A/B/C por proyecto/solicitud, pero esto no acredita por sí solo el cumplimiento persistente de las doce fases canónicas.

La correspondencia de cobertura, los contratos existentes y las brechas se registran en [docs/ROUTE-A-PHASE-CONTRACT-MAPPING.md](docs/ROUTE-A-PHASE-CONTRACT-MAPPING.md). La arquitectura objetivo mantiene identidades separadas `RoutePhaseId` y `LifecycleContractId`, y requiere un registro persistente de fases canónicas en el almacén SCC existente, con evidencia, autoridad, digest, replay, concurrencia y recuperación. No se renumeran ni migran automáticamente expedientes históricos.

**Evidencia CI:** el workflow completo del PR #56 sobre HEAD `f0c3e28f5c0f80230290ef06891ed3762fbb23b7` finalizó en `success` en los cuatro jobs: `opc_agents`, `cayu-app`, `scc_governance` y `scc-container`. Este resultado no constituye E2E integral ni demuestra enforcement individual de las doce fases Route A.


## 8.3 Correlación de autorización, despacho y recibo CAYU — 2026-12-26

La inspección del código de la rama documental confirma que `ExecutionGovernanceStore` conserva autorización e intent en el SQLite canónico, con Snapshot ID/digest y workstreams; `create_intent()` valida decisión ALLOW, vigencia, revocación, scope, digest e idempotencia. El adaptador SCC de CAYU verifica la autorización, el intent, su relación, el estado SUBMITTED y el runtime_execution_id. La composición Route C exige que los ledgers de lifecycle y execution compartan el mismo archivo SQLite.

Se identificó una brecha posterior al despacho: el productor de `scc.opportunity.dossier.receipt.v1` incluye `authorization_ref`, `snapshot_id` y `snapshot_digest`, pero no `dispatch_intent_ref`; el verificador de recibo inspeccionado no exige ni coteja esos campos con el intent persistido. Tampoco se acredita en ese recibo una identidad de workload/ejecutor independiente del task ID. En consecuencia, no está cerrada la correlación íntegra autorización → intent → runtime → receipt.

**Acción requerida:** versionar el contrato de recibo para CAYU 0.28.0, incluir las referencias exactas a autorización/intent/Snapshot/digest/runtime/operación y la identidad autenticada del workload; hacer que SCC recupere el intent y verifique la correlación antes de aceptar la evidencia. Añadir pruebas negativas de sustitución, ausencia, receipt cruzado y mismatch de identidad. Los recibos históricos v1 no se reescriben ni se elevan retroactivamente al nuevo gate.

**Estado:** brecha identificada y documentada en `docs/ROUTE-PHASE-PERSISTENCE-DESIGN.md`, sección 9. No se declara corregida ni se cierra A12/C12 por este hallazgo. La persistencia de `RoutePhaseId` continúa siendo diseño y no enforcement runtime.

**CI:** workflow `51912393287` (HEAD `7bb3f157f44657a81e878fd288bdda53912d6aea`) finalizó con 4/4 jobs success. El commit posterior `20624080fe354a1aabd77c4a53935db7d24f90c7` actualizó esta auditoría y aún no tiene workflow asociado; el PASS anterior no se atribuye a ese commit.


## 8.4 Primera implementación del recibo CAYU v2 — 2026-12-26

Se implementó el contrato `scc.opportunity.dossier.receipt.v2` en el flujo de oportunidad:

- El productor vincula el recibo al `dispatch_intent_ref` de la autorización SCC verificada.
- El recibo transporta Snapshot ID/digest y runtime_execution_id.
- El verificador SCC compara esos valores con el OperationRequest persistido y el contexto de Snapshot, y los incorpora al digest de evidencia.
- Se añadieron pruebas negativas para referencia de intent ausente/alterada, digest de Snapshot distinto e identidad runtime distinta.

**Límites no resueltos:** el verificador final aún no vuelve a consultar el intent persistido en ExecutionGovernanceStore para comprobar su estado y scope durante la reconciliación; tampoco existe en este contrato una identidad autenticada de workload independiente del actor/identidad SCC. Por tanto, la correlación mejoró, pero no se declara cadena completa autorización→intent→runtime→receipt ni aceptación A12/C12 cerrada. Los recibos v1 históricos no se reinterpretan ni se migran retroactivamente.

La implementación y sus pruebas están publicadas en la rama del PR #56. La aprobación CI debe comprobarse sobre el HEAD exacto antes de declarar PASS. La persistencia de RoutePhaseId sigue siendo diseño, no enforcement runtime.


## 8.5 Verificación final contra el intent canónico — 2026-12-26

Se amplió la verificación de evidencia de oportunidad para recuperar el intent mediante `ExecutionGovernanceStore.get_intent`, inyectado por la composición nativa SCC-CAYU. SCC compara intent ID, authorization ID, proyecto, plan, tarea, Snapshot ID/digest aprobado, runtime CAYU, runtime_execution_id y estado SUBMITTED. La verificación falla cerrada si el lector canónico no está configurado, el intent no existe o hay discrepancias.

Se añadieron pruebas para validar el intent persistido y rechazar referencias de recibo alteradas. El digest de evidencia incluye la correlación autorización→intent→Snapshot→runtime.

**Límite:** todavía no está acreditada una identidad autenticada de workload CAYU independiente del actor SCC, worker de despacho y task ID. No se declara cadena completa ni cierre de A12/C12 hasta resolver esa identidad y obtener CI verde sobre el HEAD exacto.


## 8.6 Pruebas negativas del intent canónico — 2026-12-26

Se amplió `packages/scc_governance/tests/test_scc_cayu_opportunity_evidence.py` con casos negativos que alteran por separado el registro canónico recuperado: authorization ID, Snapshot ID, digest aprobado, runtime_execution_id y estado. También se verifica el rechazo cuando el intent no existe y cuando no se configura `intent_reader`.

Estas pruebas comprueban el comportamiento fail-closed de la lectura canónica; no sustituyen una prueba de integración contra SQLite real ni una prueba de identidad autenticada del worker CAYU.

**Commit de pruebas:** `a79db9129b8e47cc40b9fcaab67514c3d91f91c0`.  
**CI:** aún no se ha localizado un workflow asociado a este commit mediante la consulta de ejecuciones por SHA. Por tanto, las pruebas están añadidas, pero su ejecución en CI queda pendiente de confirmación. No se declara PASS para este commit.


## 8.7 Correlación de workload identity con el recibo — 2026-12-26

Se conectó la identidad de workload ya autenticada por SCC con la evidencia final de oportunidad. `SCCAuthorizationAdapter` recupera `submission_worker_id` reconstruido desde el evento canónico de runtime submission y exige el formato derivado por SCC `workload:` + SHA-256 de `issuer + NUL + principal_id`. El valor se transporta en `VerifiedSCCAuthorization` y el productor lo incluye como `workload_identity_ref` en el recibo v2. El verificador final recupera el intent desde SQLite, deriva el valor esperado de `claim_owner`, exige igualdad con el recibo y añade la referencia al digest de evidencia.

Se añadieron pruebas para intent sin claim owner autenticado, claim owner malformado, sustitución de identidad en el recibo y lectura de identidad en el adaptador. Esto vincula el recibo con el workload que SCC autenticó y que reclamó el intent. No prueba por sí solo que la clave HMAC esté aislada correctamente en el host, que el servicio SCC esté desplegado con secretos reales, ni la E2E cross-process completa.

**Commits de implementación y pruebas:** `d0d85eab`, `c4ed7236`, `8b786567`, `f386ec97`, `2362a1a0`, `af2c723e`, `55db0a86`.

**CI:** pendiente de confirmación sobre el HEAD final de esta secuencia. La ejecución CI 4/4 anterior no se atribuye a estos commits. Producción permanece deshabilitada.


## 24.41 Consolidación canónica y absorción del trabajo histórico — 2026-12-26

Se concentró el trabajo en una sola línea de integración y en un único PR abierto. El inventario pasó de 36 PR abiertos a **un solo PR abierto (#1)**. El PR #56 se consolidó dentro de #1 mediante un merge commit con ambos historiales y se cerró como integrado en la rama de #1. No se fusionó `main`.

### 24.41.1 Absorción de PR y dependencias

- PR #23–#32: auditoría recursiva documentada en PR #54; cero rutas ausentes en el árbol de integración. Las versiones compartidas se conciliaron en sus implementaciones canónicas: SQLiteStore único, SCC API con D3/HMAC/Route C, Agent Director con digest de contexto y CAYU con dispatch/readback.
- PR #33–#38: sus documentos y cambios de governance, workload identity, E2E, CAYU 0.28.0 y OpenCode están representados en el árbol integrado.
- PR #20: `agent_preparation.py` ya era idéntico y consumido por lifecycle preparation. El adaptador `governed_admission.py` se consideró obsoleto frente a `opportunity_dispatch.py` + `TaskCreationOperation`.
- PR #4: las 17 rutas cambiadas están presentes en versiones posteriores; no se sobrescribieron con su implementación antigua.
- PR #5 y #6: absorbidos por descendencia en la línea #56 y luego en #1.
- PR #8, #9, #14, #15, #17, #18, #19 y #16: absorbidos o reconciliados en los apartados siguientes.
- PR #21, #23–#38, #51, #52, #54 y #57: cerrados como absorbidos/supersedidos; PR #57 no se fusionó por separado.
- PR #43–#49 ya estaban fusionados; PR #39–#42 y #50 permanecen como historial cerrado y no se reabren.

### 24.41.2 AGENT-COMPONENTS-LAB

Se absorbieron los 45 archivos del PR #19 en un único commit `1224a4e1b79db5925b092ae445ce277d9854040c`, sin colisiones de rutas. Incluye perfiles Prompt Engineering, Component Evaluation y Evaluation Evidence Reviewer; inventario inicial de 23 componentes y un slot sin identificar; prompts DRAFT, manifiestos, metodología, cola, preflight CAYU 0.28.0 y validadores.

Esto versiona perfiles/contratos; no significa que los agentes estén registrados o ejecutándose ni que los componentes estén instalados/evaluados. La raíz local `/home/arki/AGENT-COMPONENTS-LAB` no se movió ni se duplicó como otro repositorio.

### 24.41.3 ECC para OpenCode

Se absorbieron 27 archivos del PR #8 y se amplió el test de digest existente. El submódulo `vendor/ECC` queda fijado al commit `794513ac4b188d2bca645a9e44e258c89c8ba92e` (ECC v2.2.3); commit de absorción `6c9c7066223f35ed9fa686060103c5314ea8eec4`.

ECC es una capacidad especializada de OpenCode, no un runtime alternativo ni una autoridad. No se inicializó el submódulo, no se ejecutó el instalador, no se instalaron paquetes npm ni se activaron hooks/permisos.

### 24.41.4 Modelo empresarial y documentación

- PR #9 se absorbió en esta sección 4: Dirección, Operaciones, Finanzas, Contabilidad, Administración, Compras/Logística, Talento, Legal/Cumplimiento, Tecnología, Gestión de Proyectos, divisiones técnicas y Calidad/Riesgo/Auditoría.
- PR #18 se cerró como supersedido: sus estados de 2026-12-21 estaban desactualizados y sus capacidades ya están representadas en las secciones 4–8 y en `MASTER-PROJECT-HANDOFF.md`. No se conservaron cuatro documentos duplicados.
- PR #14 se absorbió en el runbook existente `docs/DUAL_GPU_OPPORTUNITY_RUNBOOK.md`: workload HMAC, separación entre workload principal y worker CAYU, claim generation y criterios de cancelación/revocación. No se creó otro runbook.
- PR #15 y #17 se verificaron byte a byte como ya presentes en el árbol canónico; se cerraron sin copiar de nuevo.

### 24.41.5 Revisor independiente SCC

El workflow conserva cinco fases y ahora incorpora seis contribuciones model-backed: tres dictámenes independientes, Red Team, integrador y reviewer SCC independiente. El reviewer se ejecuta antes de la verificación determinista/publicación; un rechazo o finding critical/important bloquea el handoff. Su identidad, sesión, issues, sugerencias y digest forman parte del dossier. SCC verifica de forma independiente reviewer, digest y ausencia de findings bloqueantes.

El uso durable requiere las seis sesiones. El reviewer se registra en A400; RTX 3060 y RTX A400 siguen siendo endpoints independientes, sin sumar VRAM ni configurar multi-GPU. Se conserva el recibo v2 con `executor_identity` y `claim_generation`.

### 24.41.6 Evidencia CI y correcciones

- Run #2258 (`51974441072`): 4/4 SUCCESS; CAYU 71 + ArtifactStore 4; SCC Governance 721 + 34 subtests; OPC Agents 302/1 skipped; SCC container build/liveness/stop.
- Run #2260 (`51974476877`): 4/4 SUCCESS con el mismo conjunto de suites; `cayu check` sin diagnostics.
- Run #2288 (`51977288124`): una expectativa de cinco llamadas `step()`; corregida para seis.
- Run #2295 (`51977828108`): SCC esperaba cinco sesiones; corregido a seis.
- Run #2299 (`51978095121`): aserción de tokens 75→90 y fixture ArtifactStore sin reviewer; ambos corregidos.
- Run #2301 (`51978344737`), HEAD `1fe466705391885ff94ec7083f8a9c8fc9adae35`: **4/4 SUCCESS**. CAYU 71 passed, `cayu check` diagnostics vacíos, ArtifactStore adapter 4 passed; OPC Agents 306 passed/1 skipped; SCC Governance 724 passed/34 subtests; SCC container build/start/liveness/stop SUCCESS. Advertencia Starlette/httpx no bloqueante.
- El merge commit final `d8cc9e014f14d64aeacfd444deb02eb1c6b93272` y esta reorganización documental tienen un CI nuevo en curso; no se sustituye el resultado de #2301 por una suposición sobre ese nuevo run.

### 24.41.7 Estado de PR y límites

El PR #56 fue consolidado en el PR #1 mediante merge commit `d8cc9e014f14d64aeacfd444deb02eb1c6b93272`, cuyos padres son el HEAD consolidado de #56 y el HEAD actualizado de #1. La rama fundacional de #1 fue fast-forwarded a ese commit. **Solo queda PR #1 abierto**. Su base es `main` y GitHub informa `mergeable=true` tras incorporar la cabeza de main como segundo padre en el merge commit `721d6327b1aa36830318fd46ad7d15d2afd1defb`. CI #2316 terminó 4/4 SUCCESS; el PR #1 está clean/mergeable frente a main, pero permanece abierto/Draft y no se fusiona automáticamente.

Las suites de componentes están verdes en el run #2301. La E2E integral en una sola corrida —SCC HTTP independiente, CAYU HTTP, worker nativo independiente, SQLite persistente, ArtifactStore real, recibo/readback, reconciliación, interrupción, recuperación y replay— todavía no está acreditada. Tampoco se ha demostrado inferencia GPU live ni terminación remota de inferencia tras cancelación.

Los PR cerrados no implican borrado de sus ramas remotas. El conector disponible no expone delete-ref; no se afirma que las ramas se hayan borrado. Su eliminación requiere una operación Git remota separada después de verificar que ninguna rama cerrada sea dependencia de un PR abierto.


### 24.41.8 Integración de main y configuración de inferencia local

Se integró la cabeza de `main` (`67a7686f232f1d2aad77b900ba22028d5538eb11`) en la rama de PR #1 mediante merge commit `721d6327b1aa36830318fd46ad7d15d2afd1defb`, preservando el head anterior de PR #1 como primer padre. La comparación encontró 28 rutas tocadas por ambas líneas: 11 ya eran idénticas y 17 se resolvieron conservando las versiones más avanzadas de PR #1 (rutas A/B/C de 12 fases, workflow de seis contribuciones, receipt v2, durable usage y proveedores). Se importaron 15 rutas de main que faltaban: CHANGELOG, ADR-0003, el protocolo de protección de repositorio y los presets systemd/scripts de inferencia.

Los presets mantienen RTX 3060 y RTX A400 como servicios separados; se actualizaron los puertos a **11800** y **11801** para coincidir con los endpoints locales actuales. Los scripts `install.sh` y `verify.sh` no usan `set` ni `exit`; no se ejecutaron ni se habilitaron servicios. La documentación exige verificar modelo, device mapping, puertos y disponibilidad antes de instalar.

No se importó `cayu-app/scripts/run_cayu_http_server.py`: el launcher separado quedó supersedido por el CLI nativo `cayu serve` y el router de integración ya existente. Tampoco se recuperó la copia antigua de `docs/00-RUTA-COMPLETA-E2E-SCC-CAYU.md`; se conserva el documento canónico en raíz y el puntero de compatibilidad.

El PR #1 ahora es mergeable frente a main, pero permanece abierto/Draft hasta el CI nuevo y la E2E integral.

### 24.41.9 Validación final de integración de main — run #2316

Workflow `51979532270`, HEAD `6fb8511cdcfed33c60ee17bc8f103b0e283b5682`: **4/4 jobs SUCCESS** tras incorporar main, los módulos de protección, los presets de inferencia y la corrección de puertos:
- CAYU: 71 passed; `cayu check` diagnostics vacíos; ArtifactStore adapter 4 passed.
- OPC Agents: 306 passed, 1 skipped.
- SCC Governance: 724 passed, 34 subtests.
- SCC container: build/start/liveness/stop SUCCESS.
- Advertencia Starlette/httpx no bloqueante.

GitHub informa PR #1 `mergeable=true`, `mergeable_state=clean`. El PR sigue abierto/Draft; el CI verde no sustituye la aceptación E2E integral ni autoriza producción.


### 24.41.10 Pruebas de los activos de seguridad y despliegue

Se añadió `packages/opc_agents/tests/test_protection_and_inference_presets.py` para:
- verificar imports de los módulos de protección sin ejecutar operaciones;
- comprobar que RTX 3060/A400 se mantienen como servicios separados en 11800/11801, sin tensor-split/multi-GPU;
- validar sintaxis Bash de `install.sh` y `verify.sh` y hacer cumplir la preferencia de no usar comandos `set` ni `exit`.

La prueba no instala servicios ni ejecuta los instaladores. CI pendiente para el nuevo test.


### 24.41.11 Corrección de prueba de preset GPU

La prueba inicial asumió que el device estaba literal en `ExecStart`; el unit file usa variables de entorno (`SCC_LLAMA_3060_DEVICE`/`SCC_LLAMA_A400_DEVICE`) y el env example define CUDA0/CUDA1. Se ajustó el test para verificar el contrato real sin endurecer una forma de configuración distinta. Commit: `d63f8cfc14a77a40407b80031b7349f866a526cf`. CI pendiente.


### 24.41.12 Preflight del worker exige reviewer

El worker nativo ahora incluye `scc.reviewer` en `_REQUIRED_AGENTS`; no puede reclamar tareas si falta el reviewer. Se actualizaron pruebas del worker para verificar el bloqueo por reviewer ausente y el receipt v2 con identidad/generación. Commits: `95c10c8390d6272b8c8a3211bf7c955ac6c07d6a` y `3d34a4b0af235b984c8620660cbae05572aafbca`. CI pendiente.


### 24.41.13 SQLite exclusivo en dependencias CAYU

Se retiró el extra `postgres` de `cayu-app/pyproject.toml`; la dependencia queda `cayu[otel,server]==0.28.0`. La configuración de stores continúa usando SQLite (`data/cayu.db`). No se instala ni requiere PostgreSQL. Commit `eef75b220a5b0b7513961c3a2ac484f2fc6bbfe3`. CI pendiente.


### 24.41.14 SQLite-only enforcement en runtime

Además de retirar el extra PostgreSQL, `cayu-app/configuration/storage.py` ahora valida el target configurado y rechaza cualquier backend que no sea SQLite antes de abrir stores. El task-step store se construye únicamente con `SQLiteTaskStepStore`; se eliminó la ruta `PostgresTaskStepStore`. Se añadió una prueba que confirma rechazo de `CAYU_DATABASE_URL=postgresql://...`. Commits `961c9154a8853d21d53ce54841c4f3f50452fa38` y `15921e40d2001ebe2571821e0ebe47b8bbcac5cf`. CI pendiente.


### 24.41.15 Un solo agregador de uso durable

Se eliminó la función duplicada `measured_model_usage` dentro de `cayu_opportunity_workflow.py`; el workflow usa ahora el único agregador `opportunity_usage.py`, actualizado para exigir seis sesiones. Las pruebas existentes se alinearon con seis contribuciones y validan suma de tokens y fail-closed si falta una sesión. Commits `6aad9128e4e5438e6b6a0851f7562a142a10d196`, `e7285f5e149b53790f0fa4a2e95f76aaca7f1437`, `84b402b977aa220596e3e6508cbd3cebabeaf47f`, `2f82222ac299f391957df92b6cec30873c6a211a`. CI pendiente.


### 24.41.16 Corrección de total de tokens en test de seis sesiones

La primera CI de la consolidación del agregador único tuvo 308 passed, 1 skipped y un fallo en el total esperado: la suma correcta de `(2 * base) + 1` para bases 1–6 es 48, no 42. Se corrigió la aserción en commit `b2269b486eb3948e2826887a8f6c02d51f08be73`. No fue un fallo del agregador ni del workflow. CI pendiente.


### 24.41.17 CI final de SQLite-only y agregador único — run #2374

Workflow `51980855684`, HEAD `27b1072caa769f7f661826b8cbdff454cf8cae52`: **4/4 SUCCESS**.
- OPC Agents: 309 passed, 1 skipped.
- CAYU: 72 passed, `cayu check` diagnostics vacíos, ArtifactStore adapter 4 passed; una advertencia Starlette/httpx no bloqueante.
- SCC Governance: 724 passed, 34 subtests.
- SCC container: build/start/liveness/stop SUCCESS.

Este run valida el agregador único de seis sesiones, la eliminación del camino PostgreSQL, el rechazo de URLs PostgreSQL, el worker preflight con reviewer y los tests de seguridad/presets GPU. Sigue sin ser una corrida E2E live de todo el ciclo.


### 24.41.18 Reconciliación documental de despacho y E2E — 2026-12-26

Se verificó el código vigente en `feature/opc-agent-catalog-v1`: endpoint interno CAYU → `submit_opportunity_evaluation()` → SCCDispatchClient → reserva del runtime ID determinista → `CayuApp.create_task_operation(TaskCreationOperation)`; el worker nativo incorpora `worker_id` y `claim_generation` al resultado durable y el verificador SCC correlaciona el receipt v2.

Se actualizaron `00-RUTA-COMPLETA-E2E-SCC-CAYU.md`, `OPERATIONS.md` y `MASTER-PROJECT-HANDOFF.md` para retirar afirmaciones obsoletas y distinguir las pruebas unitarias/SQLite restart de la E2E integral todavía no ejecutada. El gate sigue siendo la ejecución con SCC HTTP, CAYU HTTP y worker nativo independientes, ArtifactStore real, readback, reconciliación y recuperación por fallos. No se declara producción ni inferencia GPU live.

Commits documentales: E2E `55a04d8c6967dfe5abb0af272dca8d66c88a090c`; OPERATIONS `59d205ec9f2f868ca1cf837c003006f7f296e132`; handoff `9a26af0d23b308a4fdffc0176dd814cf960a81d8`.


## 24.42 Reconciliación de integración paralela y SRS — 2026-12-26

### 24.42.1 Absorción de Fases 0–5

PR #58 fue fusionado en `main` mediante merge commit `73bc2c0bcddd4e991f7ae9e1e212bbf9efafcd90`. El PR integró los cambios de endurecimiento de Security Gate, TDD, reviewer, auditoría, observaciones, worker y despliegue HTTP. No se debe volver a importar el commit paralelo `077d187` ni duplicar los módulos que PR #58 ya integró.

La revisión del run #2495 (ID `52024186832`) encontró CI **FAIL**, aunque SCC Governance y SCC Container pasaron:
- CAYU: 69 passed; 2 failed. Los tests fallidos son `test_ik_llama_is_an_explicit_provider_choice` (API key no entregada al provider) y `test_cayu_run_performs_live_ik_llama_chat_completion_over_http` (el CLI detecta varios agentes y exige `--agent`).
- OPC Agents: 303 passed, 1 skipped; 3 failed. Se detectó discrepancia entre contrato de seis contribuciones y árbol de workflow evaluado, rechazo de contexto no JSON con excepción no normalizada y referencia a `_measured_model_usage` inexistente en un test.
- SCC Governance: SUCCESS.
- SCC Container: SUCCESS.

La comparación con `feature/opc-agent-catalog-v1` detecta una diferencia funcional relevante: esa rama conserva el workflow de seis contribuciones y `opportunity_usage.py` exige las seis sesiones (`strategic`, `technical`, `financial`, `red_team`, `integrator`, `reviewer`). En `main`, el agregador observado exige cinco sesiones y la prueba contiene una llamada a `_measured_model_usage` que no está importada/definida. La consolidación debe preservar el contrato de seis contribuciones, no degradarlo a cinco.

**Decisión de reconciliación:** utilizar el código de seis contribuciones del PR #1 como referencia funcional y absorber selectivamente el endurecimiento de PR #58. No reemplazar archivos completos ni aceptar resoluciones de conflicto `--theirs` sin comparar contratos, porque eso puede eliminar la sexta contribución, los controles del reviewer o el agregador correcto. Corregir primero las tres fallas OPC y las dos fallas CAYU con pruebas de regresión. No se declara CI PASS para el merge #58.

PR #1 continúa siendo el único PR abierto, Draft y no fusionado. Su HEAD observado antes de esta actualización era `32c7ee3f72be846a596ef13a1a11cf69ba12af8d`; no fusionar a `main` ni habilitar producción por esta actualización documental.

### 24.42.2 Absorción del SRS

Se incorpora `docs/SRS_REQUIREMENTS_GOVERNANCE_CONTRACT.md`. El SRS se absorbe como artefacto `REQUIREMENTS_SPECIFICATION` dentro del Design Standard existente. No se crea `srs_documents`, otro registro ni endpoints paralelos `/v1/srs`.

La revisión de código confirmó que el Design Standard ya dispone de:
- tipo de artefacto `REQUIREMENTS_SPECIFICATION`;
- persistencia SQLite versionada, contenido JSON y digest;
- revisión de artefactos;
- Snapshot con manifiesto y digest;
- endpoints `/v1/design/artifacts` y `/v1/design/artifact-reviews`.

La brecha que queda por verificar/implementar no es un nuevo almacén: es el schema SRS, validación de RF/RNF, trazabilidad requisito→diseño→componente→prueba→evidencia, propagación de IDs de requisito a resultados CAYU y un gate de aceptación que compruebe cobertura crítica. El SRS aprobado debe quedar dentro del Snapshot exacto; cualquier modificación requiere nueva versión/Snapshot y nueva autorización para ese alcance.

Se rechaza el mapeo automático propuesto entre RNF y límites de autorización: P95 no equivale a `max_wall_seconds`, uptime no equivale a `deadline_at`, y algoritmos de hashing no se demuestran con `allowed_actions`. Cada RNF requiere método, entorno, métrica, umbral y evidencia de verificación propios.

### 24.42.3 Estado

- PR #58: MERGED; su CI posterior al merge FALLÓ en CAYU y OPC Agents.
- PR #1: único PR abierto, Draft; no fusionado.
- Seis contribuciones del comité: contrato preservado en PR #1; reconciliar contra el árbol de `main`.
- SRS: contrato documental añadido; implementación SRS específica no declarada.
- SQLite-only: se mantiene; no introducir PostgreSQL.
- E2E integral multiproceso SCC→CAYU con worker nativo, ArtifactStore, receipt y reconciliación: no acreditada por este run.


## Contratos de interoperabilidad — 2026-12-27

La matriz de 15 capacidades dispone ahora del registro canónico `docs/contracts/SCC-CAYU-15-CAPABILITY-CONTRACT-REGISTRY.md`. Los estados de implementación se mantienen separados de la existencia contractual y de la aceptación E2E. Las brechas deben cerrarse con pruebas de conformidad y runtime, no solo con documentación.


## 24.43 Estado técnico y documental reconciliado — 2026-12-27

**Punto de corte verificado:** rama `feature/opc-agent-catalog-v1`, HEAD
`497b40911ffbc36ff192e1fbe4f8f6cb6aae964a`. Este apartado prevalece sobre
estados históricos anteriores cuando describan los mismos componentes, pruebas o
brechas. No elimina el valor histórico de las secciones previas.

### 24.43.1 Rutas A, B y C: separación de propósito

Las rutas resuelven **clases distintas de encargo**. No deben compararse como si
fueran tres variantes del mismo flujo ni homogeneizar sus reglas de avance por
ordinal:

- **Ruta A — producto nuevo:** necesidad sin producto existente que pueda
  intervenirse; comprende discovery, prefactibilidad, factibilidad, decisión de
  inversión SCC, definición/diseño, baseline, autorización de ejecución y
  aceptación. Su secuencia canónica es A1–A12.
- **Ruta B — intervención de producto existente:** parte de un producto,
  repositorio o activo ya existente y organiza diagnóstico, evaluación de estado,
  estrategia de intervención, arquitectura objetivo, ejecución controlada,
  validación y operación/evolución. Su secuencia es B1–B7.
- **Ruta C — encargo híbrido:** combina capacidad nueva con activos existentes.
  Primero particiona el trabajo en workstreams NEW/EXISTING/SHARED y mantiene
  decisiones, alcance y autorizaciones por workstream. Su secuencia es C1–C12.

La selección de ruta debe respetar el tipo de encargo definido en la documentación
de intake y en los contratos de cada ruta. La cantidad de fases no implica
equivalencia semántica. Tampoco se debe trasladar automáticamente a B o C una
regla específica de A.

**No se modifica en esta actualización el comportamiento de aceptación condicional
de B/C.** La diferencia observada entre el avance de B y C se conserva como
comportamiento de cada contrato hasta verificar su intención normativa contra la
documentación específica y sus pruebas. No se debe “corregir” esa diferencia
mediante una unificación superficial. Cualquier cambio futuro requiere evidencia
de que contradice el caso de uso documentado de esa ruta.

Referencias de contrato:
- `docs/ROUTE-A-PHASE-CONTRACT-MAPPING.md`: identidad y correspondencia de fases
  y contratos, incluida la descripción diferenciada de B y C.
- `packages/opc_agents/src/opc_agents/route_b.py` y `route_c.py`: enforcement
  específico de cada ruta.
- `packages/opc_agents/README.md`: contratos y secuencias de OPC Agents.

### 24.43.2 Ruta A: enforcement actualizado A1–A12

Se reforzó el ledger SQLite de Ruta A en
`packages/scc_governance/src/scc_core/route_a_ledger.py`. Las identidades de
fase canónica A1–A12 permanecen separadas de los contratos históricos de
LifecycleGovernanceService. No se deben inferir equivalencias por ordinal.

Cambios verificados en el código:

1. **A1–A10:** la aceptación de fase exige evidencia persistida READY en
   `design_phase_evidence`, digest coincidente y validaciones específicas de
   fase. La ausencia de la tabla/evidencia falla de forma cerrada.
2. **A8:** exige el conjunto de evidencia de seguridad, integración, pruebas,
   clasificación de datos, privacidad, modos de fallo y observabilidad.
3. **A9:** exige una revisión formal APPROVED vinculada al mismo proyecto y
   Route A.
4. **A10:** exige Snapshot congelado y manifiesto canónico con digest válido.
   El manifiesto debe declarar Route A y vincular la entrada `phase_evidence["9"]`
   con estado READY, el mismo `evidence_digest` y el mismo objeto de evidencia
   persistido que se intenta aceptar. Esto evita aceptar A10 usando un Snapshot
   que no contenga exactamente la evidencia de la fase.
5. **A11:** `accept_authorization_phase()` exige autorización SCC ALLOW activa,
   no revocada ni expirada, para el mismo proyecto y el Snapshot ID/digest exactos.
   La evidencia de autorización se canoniza y su digest se valida antes de
   aceptar A11.
6. **A12:** la operación `accept_route_a_execution()` valida referencias de
   Snapshot, autorización, intent, evidencia CAYU y artefacto; requiere separación
   entre identidad de ejecución, verificación QCID y aceptación SCC. Después
   registra la aceptación y la fase A12. El replay está diseñado para ser
   idempotente, pero las pruebas actuales de reinicio que usan stores simulados
   **no demuestran todavía recuperación durable real de SQLite tras reiniciar
   procesos**.

El gate de preparación de ejecución requiere A1–A10. A11 es el gate de autorización
y A12 es verificación/aceptación posterior; no se introduce circularidad haciendo
que el dispatch dependa de A11 para poder crear la autorización que A11 valida.

### 24.43.3 CI del HEAD vigente

Workflow Tests, run `52172831174`, HEAD
`497b40911ffbc36ff192e1fbe4f8f6cb6aae964a`: **4/4 jobs SUCCESS**.

- `cayu-app (tests + check + OPC ArtifactStore)`: SUCCESS.
- `scc-container (build + isolated liveness smoke)`: SUCCESS.
- `opc_agents (unit tests; adapter tests in cayu-app)`: SUCCESS.
- `scc_governance (imported SCC core tests)`: SUCCESS.

Este resultado valida las suites ejecutadas sobre ese SHA, incluido el test fixture
actualizado para el binding de evidencia A10 al Snapshot. No equivale a una
corrida E2E integral SCC → CAYU → SCC y no habilita producción.

### 24.43.4 Brechas que siguen abiertas; no volver a auditar lo ya confirmado

El trabajo siguiente debe concentrarse en estas brechas concretas:

1. Sustituir las pruebas simuladas de recuperación A12 por pruebas con SQLite
   file-backed, cierre/reapertura de conexiones y reinicio real del proceso en
   los límites durables pertinentes.
2. Completar y ejecutar una E2E multiproceso que incluya SCC HTTP independiente,
   CAYU HTTP, worker nativo, SQLite persistente, ArtifactStore real, receipt v2,
   readback, reconciliación, QCID, aceptación SCC, replay y recuperación tras
   interrupción. La prueba HTTP cross-process existente que cubre autenticación
   y transporte no debe describirse como ejecución integral CAYU.
3. Verificar idempotencia de dispatch ante petición duplicada y respuesta perdida,
   asegurando que un replay consuma la autorización original y no cree una
   segunda autorización ni una segunda ejecución.
4. Mantener diferenciadas las reglas de B y C y comprobar cada una contra su
   documentación y pruebas específicas antes de cambiar cualquier política.

No reabrir auditorías de las cuatro suites que ya terminaron SUCCESS en el run
indicado salvo que cambie el código cubierto, falle CI o aparezca evidencia
concreta de regresión. La documentación debe registrar el SHA y el alcance de
cada prueba para evitar trasladar resultados entre commits.

### 24.43.5 Estado ejecutivo al punto de corte

| Elemento | Estado verificable |
|---|---|
| Rama/HEAD | `feature/opc-agent-catalog-v1` / `497b40911ffbc36ff192e1fbe4f8f6cb6aae964a` |
| CI del HEAD | 4/4 SUCCESS — run `52172831174` |
| A10 Snapshot/evidencia | Binding exacto implementado y cubierto por fixture/test; CI del HEAD verde |
| A11 autorización | Gate de autorización exacta implementado; sujeto a E2E integral |
| A12 aceptación | Flujo implementado; recuperación durable real SQLite pendiente |
| Ruta B | Caso de intervención de producto/activo existente; contrato B1–B7 independiente |
| Ruta C | Caso híbrido NEW/EXISTING/SHARED; contrato C1–C12 independiente |
| E2E integral SCC → CAYU → SCC | Pendiente; no acreditada por el CI de suites |
| Producción | No habilitada por este estado |

**Regla de continuidad:** tomar este punto de corte como base. No repetir inventarios,
auditorías generales ni rediseños de capacidades ya confirmadas. Avanzar sobre las
brechas enumeradas y actualizar esta sección solo cuando haya un cambio de código,
prueba o decisión verificable.


## 24.44 Specification Engineering — integración básica por rutas A/B/C

**Fecha:** 2026-12-27  
**Estado:** integración documental inicial completada; endurecimiento runtime pendiente.

Se incorporó `docs/specification-engineering/` con una guía común y tres plantillas especializadas:
- `README.md`: método, autoridad, trazabilidad, calidad y límites de integración.
- `ROUTE-A-TEMPLATE.md`: especificación de producto nuevo.
- `ROUTE-B-TEMPLATE.md`: baseline AS-IS, impacto y especificación TO-BE de intervención.
- `ROUTE-C-TEMPLATE.md`: especificación integrada con partición persistente NEW/EXISTING/SHARED.

### 24.44.1 Principios de integración

1. La selección de plantilla depende de la ruta ya clasificada por el proceso canónico; Specification Engineering no vuelve a clasificar ni altera el contrato de ruta.
2. Los agentes especialistas producen propuestas y evidencia referenciada. La revisión técnica independiente verifica consistencia. SCC conserva la decisión y aprobación.
3. Los documentos de especificación no crean Snapshot, autorización ni dispatch. Se conectan al Design Standard y al proceso de autorización existente cuando alcanzan sus gates.
4. CAYU 0.28.0 sigue siendo el único motor operativo; no se incorpora Spec Kit CLI ni Spec Kitty como motor paralelo.
5. No se crea una base de datos ni un registry adicional. SQLite y las fuentes de verdad existentes permanecen.
6. Ruta B conserva la baseline del activo existente, análisis de impacto, compatibilidad, migración y regresión. Se respeta la correspondencia de sus agrupaciones especializadas con fases canónicas documentada en `ROUTE_B_EXISTING_PRODUCT.md`.
7. Ruta C conserva identidad, alcance, responsables y dependencias de workstreams NEW/EXISTING/SHARED a lo largo de su cadena; la especificación integrada no fusiona ni sustituye las decisiones SCC por workstream.

### 24.44.2 Fuentes de patrones

| Fuente | Uso básico adoptado | No adoptado |
|---|---|---|
| GitHub Spec Kit | SDD, aclaración, análisis de consistencia, checklist y separación spec/plan/tasks | CLI/lifecycle paralelo |
| Spec Kitty | Referencia para paquetes de trabajo y revisión trazable | Orquestador, tablero o gestor de worktrees |
| Docker Sandbox Kit Spec | Referencia para contratos de capacidades y conformance de sandboxes | Generador general de requisitos o runtime nuevo |
| dceoy/speckit-agent-skills | Baseline, specify, clarify, analyze, checklist y converge como patrones de skills | Duplicación de integraciones por runtime |
| MartyBonacci/spec-kit-extensions | Impact analysis, modificación, bugfix, refactor, hotfix y deprecación | Dependencia runtime externa |

No se copió código de terceros en esta integración inicial. Las plantillas y reglas se redactaron para SCC-CAYU. Cualquier incorporación futura de código debe pasar revisión de licencia, procedencia, seguridad, compatibilidad y mantenimiento.

### 24.44.3 Alcance real y límites

**Completado:** guía canónica, plantillas A/B/C, requisitos mínimos, estructura de evidencia, checklist metodológico, reglas de revisión y separación de autoridad.

**Pendiente de endurecimiento:** esquema estructurado versionado, validación automática, integración runtime con agentes/Design Standard, persistencia gobernada de especificaciones de producto, enlaces automáticos requisito→tarea→prueba→evidencia y pruebas de integración/E2E.

No declarar todavía un generador automático de especificaciones ni una integración runtime completa. Esta entrega es una base documental operativa para que los agentes la utilicen de forma controlada y para que el siguiente endurecimiento se apoye en contratos explícitos.

### 24.44.4 Criterio de continuidad

Usar las plantillas existentes y no volver a diseñar el formato desde cero. El siguiente cambio debe identificar la interfaz runtime más pequeña para que CAYU invoque la capacidad y reciba un expediente estructurado, reutilizando los contratos y almacenes existentes. No crear agentes, stores o registries paralelos si las capacidades actuales pueden absorber esta responsabilidad.

## 24.45 Endurecimiento de alcance A11/A12 y aceptación condicional C — 2026-12-27

**Rama:** `feature/opc-agent-catalog-v1`  
**Estado:** cambios enviados; CI del HEAD actualizado pendiente.

### 24.45.1 Ruta C

- `ACCEPTED_WITH_CONDITIONS` exige condiciones explícitas.
- La aceptación condicional no desbloquea la siguiente fase C.
- El avance requiere nueva revisión `ACCEPTED` vinculada al digest exacto del expediente corregido.
- `LifecycleGovernanceService` exige `ACCEPTED` para las transiciones C1–C12.
- Las decisiones `CONDITIONAL` por workstream en C6 siguen siendo distintas de la aceptación de fase y no se consideran aprobación para C11.

### 24.45.2 Ruta A

- A11 comprueba que el Snapshot referenciado pertenece al mismo proyecto y ruta de la fase antes de consumir la autorización SCC existente.
- A12 exige que la aceptación `ACCEPTED` esté ligada al mismo Snapshot, digest, proyecto y ruta, y que el Snapshot tenga estado terminal `ACCEPTED`.
- Se añadieron pruebas negativas para referencias A11/A12 de otro proyecto.
- Se añadió una prueba de lectura desde un proceso independiente para confirmar la persistencia SQLite de la aceptación A12 y del Snapshot terminal.
- Se reutilizan `DesignStandardStore`, `ExecutionGovernanceStore`, `BudgetLedger` y `QualityDirectorStore`; no se añade otro ledger ni se genera una segunda autorización.

### 24.45.3 Evidencia y límites

Los cambios de código están en commits `7e5e8ff`, `a3ea172`, `d838901`, `bfb8079`, `cbd7101` y `b8581b2`; la documentación de ruta está en `e77838f` y `e1d22f1`. El HEAD de esta actualización documental se debe leer de la rama, no inferir de esos commits intermedios.

Las pruebas añadidas no sustituyen la E2E completa: el test de reinicio cubre recuperación de Snapshot/aceptación SQLite en un proceso nuevo, mientras que la verificación integral de autorización, dispatch CAYU, receipt durable, reconciliación, QCID y aceptación independiente sigue pendiente de una corrida cross-process reproducible.

No se declara CI verde para los nuevos cambios hasta que los jobs terminen SUCCESS en el HEAD exacto.
## 24.46 Corrección del harness HTTP cross-process — 2026-12-27

El test `packages/scc_governance/tests/test_scc_cross_process_workload_e2e.py` iniciaba el servidor SCC con WSGI single-threaded. Se cambió a `ThreadingWSGIServer` en sus dos escenarios para permitir callbacks HTTP concurrentes durante el dispatch. Esto corrige una limitación del entorno de prueba identificada en el deadlock SCC↔CAYU; no se debe interpretar como prueba de que el worker nativo CAYU ya ejecuta E2E ni como solución de producción. La E2E integral permanece pendiente.

Commit de código: `8ff9b47`. Registro E2E: `f297cd8`. El CI del HEAD posterior debe validar esta modificación.

## 24.47 Contrato común de contribución Specification Engineering — 2026-12-27

**HEAD de código consultado:** `caedcbc7f0316632c86d14d949cb613b914b80f0`.

Se añadió `packages/opc_agents/src/opc_agents/specification_contribution.py` con el contrato versionado `scc.specification.contribution.v1`. El artefacto representa una contribución de un especialista a una especificación de producto, no la especificación técnica del agente.

El contrato común:
- fija project_id, request_id y route en cada contribución;
- exige requisitos tipados con ID estable, enunciado, prioridad, origen/evidencia, criterio de aceptación y método de verificación;
- comprueba que los source_refs de cada requisito existan en el registro de evidencia de la contribución;
- valida dependencias entre requisitos al ensamblar contribuciones de varios agentes;
- rechaza IDs de requisito duplicados;
- exige identidad de activo en Ruta B;
- conserva workstream_id/kind y asset identity en Ruta C, y requiere workstreams NEW y EXISTING;
- calcula un digest SHA-256 determinista del bundle.

Se añadieron pruebas en `packages/opc_agents/tests/test_specification_contribution.py`. La primera ejecución del job OPC Agents en run `52176494201`, SHA `eadc7391`, detectó dos fallos en los fixtures de Ruta C porque reutilizaban el mismo ID FR-001 en contribuciones separadas. La implementación mantuvo la regla correcta de IDs globalmente únicos; se corrigieron los fixtures para usar IDs distintos en commit `caedcbc7`. El CI del HEAD `caedcbc7` debe confirmar la corrección antes de marcar el contrato como validado.

**Límite funcional:** el contrato es una interfaz de validación y ensamblado; no invoca modelos ni agentes, no es consumido todavía por el Agent Director/CAYU, no adapta automáticamente el bundle a los dossiers nativos A/B/C, no persiste la especificación en Design Standard, y no crea Snapshot, autorización ni dispatch. No se declara generación automática ni trazabilidad E2E.

No se añade otro store ni registry. El siguiente paso es conectar este contrato con las asignaciones del Agent Director existente y con la invocación de agentes mediante CAYU 0.28.0, respetando los validadores y contratos nativos de cada ruta.


## 24.48 Planificación de prompts de especificación mediante Agent Director — 2026-12-27

Se añadió `packages/opc_agents/src/opc_agents/specification_prompt_plan.py`. El módulo reutiliza `AgentDirector`, `AgentRegistry`, `ContextOverlay` y `compile_prompt()` para producir un prompt manifest y una asignación por sección solicitada. Cada asignación conserva proyecto, request, agente, manifest digest, catálogo, referencias de policy/tools y task ID determinista.

La capa valida ruta A/B/C, secciones no vacías y sin IDs duplicados, pertenencia de cada especialista al catálogo OPC y resultado íntegro de la validación de prompt. Los prompts instruyen al especialista a devolver una contribución `scc.specification.contribution.v1` y delimitan expresamente que no puede aprobar SCC ni crear Snapshot, autorización o dispatch.

Pruebas añadidas en `packages/opc_agents/tests/test_specification_prompt_plan.py`: las tres rutas, agentes desconocidos, IDs de sección duplicados, ruta inválida y límites de autoridad/contexto del prompt.

**Qué sí demuestra:** existe ahora una interfaz de planificación que conecta secciones de especificación con los prompts y assignments del Agent Director existente. No se ha creado otro catálogo ni otro director.

**Qué no demuestra:** los agentes todavía no son invocados; no hay enqueue de tareas de especificación desde CAYU, no se han reunido contribuciones reales, no hay adaptadores hacia `ProductBlueprint`, `RouteBDossier` o `RouteCStageDossier`, ni persistencia/aceptación en Design Standard. El planificador no constituye generación automática.

**CI:** el HEAD de rama después de estos cambios debe validarse por completo. Las ejecuciones anteriores que validan solo commits intermedios no sustituyen CI verde del HEAD actual.


## 24.49 Matriz de capacidades y brechas de Specification Engineering — 2026-12-27

Se incorporó `docs/specification-engineering/SPECIFICATION-CAPABILITY-MATRIX.md` para relacionar las capacidades metodológicas con los contratos A/B/C y los especialistas OPC ya existentes. La matriz distingue cobertura contractual de ejecución runtime y documenta los límites de adaptación de cada ruta. No propone nuevos agentes ni otro motor.

La matriz confirma como brechas: invocación real de especialistas desde tareas nativas CAYU; adaptación validada a los constructores A/B/C sin saltar precondiciones; revisión técnica coordinada; persistencia gobernada en Design Standard/SQLite; correlación requisito→tarea→prueba→evidencia; y E2E. También fija criterios de cierre y evita atribuir a los agentes autoridad SCC.

Commit de la matriz: `61b38905a0680792584f830177d427923fc89149`.


## 24.50 Ejecución de contribuciones especialistas en CAYU — 2026-12-27

### Objetivo

Cerrar la brecha entre la planificación de prompts por Agent Director y la ejecución efectiva de una asignación especializada en CAYU 0.28.0. Cada tarea debe conservar identidad, alcance y digest, y producir una contribución verificable sin otorgar autoridad de aprobación al agente.

### Implementación

1. `cayu-app/operations/specification_tasks.py`: contrato JSON Schema y registro nativo de `scc.specification.contribute`. El input transporta project/request/route/section/agent, PromptManifest y AgentAssignment.
2. `cayu-app/app.py`: registra el nuevo tipo de tarea en el composition root de CAYU, junto al registro existente.
3. `packages/opc_agents/src/opc_agents/cayu_specification_workflow.py`: workflow individual basado en `WorkflowBase` y `step()`. Verifica el digest del PromptManifest y la correspondencia de identidad de la asignación antes de invocar al especialista. Solicita salida estructurada según el contrato de contribución.
4. `cayu-app/operations/specification_worker.py`: ejecuta el tipo de tarea mediante `run_task_worker`, verifica lease/worker/claim generation, reconstruye los dataclasses del contrato común y solo entonces completa la tarea. `cayu-app/operations/workers.py` expone ambos entry points de tareas, oportunidades y especificaciones, sobre el mismo runtime CAYU.
5. `create_specification_contribution_task`: usa el task_id determinista del Agent Director. Un enqueue repetido con input idéntico devuelve la tarea existente; una colisión del mismo ID con contenido diferente se rechaza.
6. `cayu-app/tests/test_specification_contribution_worker.py`: cubre registro del task type, enqueue idempotente y ejecución individual con proveedor scripted.

### Para qué sirve

Permite que cada sección planificada se convierta en una tarea CAYU nativa asignada a un especialista OPC, que el agente sea invocado mediante el workflow API existente y que el resultado se almacene en el TaskStore como una contribución validada. La identidad de proyecto, solicitud, ruta, sección, agente y manifest digest acompaña el resultado.

### Límites y estado

- La implementación cubre una asignación individual; todavía no coordina el lote completo de especialistas de un plan.
- El resultado durable en TaskStore no es todavía un expediente gobernado persistido en Design Standard.
- No hay adaptadores completos a ProductBlueprint, RouteBDossier ni RouteCStageDossier.
- No se crea Snapshot, autorización, dispatch ni decisión SCC.
- No se añade otro runtime, scheduler, registry, worker pool o base de datos.
- La prueba scripted debe ejecutarse en CI antes de declarar el circuito validado.

### Commits de implementación y documentación

- `0a0c6633` — contrato y registro de tarea nativa.
- `423d2b64` — workflow de contribución mediante CAYU.
- `6b03a815` — worker nativo y validación tipada.
- `395134cb` — registro desde app composition root.
- `d40edad4` / `98c3a7b2` — prueba de ejecución y ajuste del stop event.
- `b05f04fb` — documentación del circuito.
- `b7710d96` — matriz de capacidades actualizada.

**No declarar generación multiagente, ensamblaje completo ni E2E de Specification Engineering hasta que estén implementados y probados los siguientes incrementos.**


## 24.51 — Corrección de input JSON para tareas de contribución OPC

CI confirmó que scc_governance, scc-container y opc_agents pasaban, pero cayu-app fallaba en el nuevo test del worker: TaskCreate rechazó el input por contener un valor no JSON-compatible. El fallo se localizó en el límite de serialización entre los artefactos compilados por Agent Director y el TaskStore nativo de CAYU, no en cayu check ni en la validación del workflow.

Se incorporó _json_value() en cayu-app/operations/specification_tasks.py para normalizar recursivamente mappings, secuencias, enums y fechas a JSON estricto y rechazar cualquier tipo no admitido. La operación se realiza antes de TaskCreate y antes de la comparación de idempotencia. Commit: 6322f1cbf9bcf0aa2b64f1f0a89e7957f06bee65. La corrección está enviada; su validez queda pendiente del CI del nuevo HEAD.


## 24.52 — Diagnóstico del fallo durante ejecución de contribución

La normalización JSON resolvió el rechazo de TaskCreate, pero el siguiente CI evidenció un segundo fallo: la tarea fue reclamada y terminó FAILED durante la ejecución del worker. Se instrumentó el handler con eventos JSONL de claim/failure/completion y se amplió el mensaje de aserción del test para mostrar el registro durable fallido. La instrumentación excluye prompts y respuestas del modelo. No se modifica la política de retries, los leases ni el contrato de contribución. Commits: 3101335c804758d36d96674cdee12654407ca8c2 y 3242a977b59a4b84f9896dc6b59cf3408c862910.


## 24.53 — Registro de proceso worker de especificaciones

La inspección de cayu-app/pyproject.toml detectó una brecha de wiring: tool.cayu.workers y tool.cayu.worker_processes solo declaraban opportunity. La existencia de operations.workers.py no registraba automáticamente el worker en el supervisor. Se añadió specification = operations.specification_worker:run_specification_worker y specification = 1 bajo las tablas de configuración nativas de CAYU. Se conserva un único supervisor/runtime CAYU. La configuración está incorporada, pero su descubrimiento y arranque efectivos quedan sujetos a CI y a una prueba de proceso controlada. Commit: 90c732980f0ee6522637d3c0f8a04da0ad2c2857.

### Durable result serialization correction (2026-12-27)

The first native specialist execution reached result persistence but CAYU rejected the result as non-portable JSON (`invalid_json_type`, path `$ /#11/#7` in the durable diagnostic; the actual payload location is the nested contribution requirements). The cause was `dataclasses.asdict()` preserving tuple-valued contract fields. The worker now recursively normalizes the complete execution result to JSON-native objects before `complete_managed_task`; a regression assertion checks that requirements and their reference arrays are lists after durable readback. This does not alter the contribution contract, task ownership, approval boundary, or persistence backend. CI must still verify the change before this execution path is considered validated.


## 24.54 — Verificación de descubrimiento del worker por CAYU CLI

Se incorporó una prueba de integración de configuración que invoca `resolve_worker_project("specification")` y `_load_worker_target` del CLI de CAYU 0.28.0 sobre el pyproject.toml real. Verifica que el supervisor/CLI identifica el worker configurado, obtiene el entry point esperado, lee `worker_processes = 1` y resuelve la función real `run_specification_worker`. Alcance preciso: descubrimiento y resolución del callable. No equivale a demostrar el spawn de un proceso hijo ni el arranque operacional supervisado; esos pasos permanecen pendientes. Commit de la regresión: `bcbbf9d37344f22bfd8050e57131612c92770871`.


## 24.55 — Firma del worker incompatible con CAYU CLI y corrección

El nuevo test de descubrimiento falló porque `run_specification_worker` exponía parámetros keyword-only para pruebas (`max_tasks`, `recover_abandoned`), mientras CAYU 0.28.0 exige que el target declarado en `[tool.cayu.workers]` sea async y acepte exactamente `(app, stop)`. Se corrigió separando el runner interno acotable `_run_specification_worker` del entry point público `run_specification_worker(app, stop)`. El test de ejecución individual usa el helper interno; el test CLI resuelve el entry point público. La corrección conserva el worker y TaskStore existentes. Pendiente CI del nuevo HEAD.

## 24.54 — Reconciliación de historial con main (2026-12-27)

Se reconcilió la rama `feature/opc-agent-catalog-v1` con el HEAD de `main` mediante un commit de merge explícito: `97f0402e23a52183b222dc8b2a2d2ca926e786a2`. Padres: HEAD previo de la rama `aee68c54eb29ca0ff4e70b26cb8f9a3411ea7068` y `main` `2a639b298db1f7b8d8ae02a7cd0dc91b24894941`. El árbol del merge conserva íntegramente el árbol de la rama canónica, que contiene las versiones más recientes de los siete archivos conflictivos y las capacidades posteriores ya integradas.

Criterios de resolución verificados:

- `00-SCC-CAYU-REFINAL.md`, `ARCHITECTURE.md`, `MASTER-PROJECT-HANDOFF.md`, `README.md` y `ROADMAP.md`: se conserva la versión de la rama canónica, actualizada al 2026-12-27 y con el estado y contratos posteriores. Las versiones de `main` eran anteriores y no aportaban contenido técnico que justificara sustituirlas.
- `cayu-app/operations/opportunity_worker.py`: se conserva la versión canónica con diagnóstico estructurado, instrumentación de ciclo de vida y preflight inyectable. Se verificó que el preflight predeterminado conserva `require_opportunity_runtime`, por lo que no se elimina el control de runtime presente en `main`.
- `cayu-app/tests/test_ik_llama_provider.py`: se conserva la prueba canónica ampliada, que cubre descubrimiento del proveedor, endpoint local y flujo de inferencia scripted. No se revierte al test reducido de `main`.

Auditoría de archivos presentes solo en `main`:

- `cayu-app/scripts/run_cayu_http_server.py`: no se incorpora; el harness canónico `cayu-app/e2e_support/process.py` ya levanta CAYU 0.28.0 mediante su servidor nativo y el router SCC, con proceso de worker separado.
- `scripts/run_scc_server.py`: no se incorpora como segundo servidor. Su solución de concurrencia está absorbida en `serve_scc()` de `cayu-app/e2e_support/process.py`, que usa `ThreadingMixIn` para evitar el deadlock del callback SCC durante el dispatch.
- `scripts/audit_worker.py`: no se incorpora; es un auditor genérico adicional con ruta SQLite predeterminada fija y no forma parte del circuito canónico de reconciliación/ArtifactStore. No se añade un verificador paralelo sin demostrar una necesidad distinta.

La reconciliación incorpora la historia de `main` como segundo padre sin sobrescribir la línea canónica ni fusionar la PR. La PR #1 permanece abierta y en Draft. El merge commit aún requiere CI propio; los resultados verdes de commits anteriores no se atribuyen a este SHA. Próximo gate: confirmar que GitHub marca la PR como integrable y ejecutar los cuatro jobs sobre el HEAD reconciliado antes de continuar con el ensamblaje multiagente.


## 24.56 — CI verde del HEAD reconciliado y brecha de coordinación multiagente (2026-12-27)

El HEAD documental `1617e9ccd745b0432b7f8a9be9e06e3ba1e2a54e` completó el workflow `52183461841` con resultado SUCCESS y sus cuatro jobs en verde:

- CAYU app: `cayu check`, suite pytest y pruebas del adaptador OPC ArtifactStore.
- SCC Governance: suite completa de gobierno.
- SCC container: validación de Compose, build, arranque, liveness y parada.
- OPC Agents: suite de agentes y regresiones de persistencia de Route A.

Esto valida el HEAD indicado dentro del alcance del workflow; no demuestra por sí solo el E2E multiproceso integral ni inferencia GPU real. PR #1 sigue abierta, Draft, mergeable y sin fusionar.

### Resultado de la inspección de especificación

Se verificaron los siguientes componentes existentes: `compile_specification_prompt_plan()`, `create_specification_contribution_task()`, `SpecificationContributionWorkflow`, `specification_task_handler()`, `_run_specification_worker()` y `assemble_specification_bundle()`. El worker individual ya persiste un resultado JSON durable en el TaskStore y tiene pruebas de ejecución individual, normalización JSON e idempotencia de enqueue. El ensamblador puro ya valida identidad de proyecto/solicitud/ruta, IDs duplicados, dependencias y reglas de workstreams de Ruta C, y genera digest determinista.

No se encontró todavía una coordinación integrada que, para un plan con múltiples entradas, encole/recupere todas las asignaciones, espere resultados terminales, detecte tareas ausentes o fallidas, valide la correspondencia exacta entre cada resultado y su entrada del plan, ensamble el bundle y lo publique mediante el ArtifactStore existente con readback verificable. No se debe duplicar el ensamblador ni crear otro TaskStore o ArtifactStore.

### Siguiente incremento aprobado técnicamente

Implementar una capa fina de coordinación en `cayu-app/operations` que reutilice el plan del Agent Director, el TaskStore nativo, el worker existente, `assemble_specification_bundle()` y el ArtifactStore del entorno CAYU. El contrato debe incluir: conjunto esperado de task IDs derivado del plan; espera acotada; rechazo explícito de faltantes, estados no completados e identidades/digests discordantes; reconstrucción tipada de contribuciones; publicación idempotente por identidad estable; verificación de bytes y digest mediante readback. Añadir pruebas de múltiples especialistas, incompletitud, fallo, deriva de identidad, replay y lectura durable. La persistencia y el ensamblaje no conceden aprobación SCC ni crean Snapshot/autorización.

No se declara implementado este coordinador en esta sección: aquí queda registrado el resultado de auditoría y el límite preciso del siguiente cambio de código.


## 24.57 — Primera implementación de coordinación de especificaciones (2026-12-27)

Se añadió `cayu-app/operations/specification_coordinator.py` como capa fina de coordinación sobre los componentes existentes. `execute_specification_plan()`:

1. Recibe un `SpecificationPromptPlan` no vacío y deriva el conjunto esperado de IDs de tareas desde las asignaciones inmutables del Agent Director.
2. Encola las asignaciones mediante `create_specification_contribution_task()`, conservando la idempotencia del TaskStore.
3. Espera con timeout acotado la finalización de cada tarea ya ejecutada por el worker nativo separado; no inicia un worker ni runtime paralelo.
4. Rechaza desaparición, fallo/cancelación, timeout y resultados sin contrato o identidad exactos.
5. Reconstruye las contribuciones tipadas y usa `assemble_specification_bundle()` existente.
6. Publica un artefacto con ID determinista en el ArtifactStore del entorno CAYU, y verifica bytes, tamaño, digest y metadata mediante readback.
7. Marca explícitamente el resultado como pendiente de revisión SCC; no aprueba, no crea Snapshot y no autoriza ejecución.

Se añadió `cayu-app/tests/test_specification_coordinator.py` con cobertura de plan de dos secciones/especialistas, ensamblaje/publicación/readback, bloqueo ante tarea fallida y replay con identidad estable. Los tests usan dobles herméticos de TaskStore y ArtifactStore; no constituyen todavía una prueba de worker multiproceso ni de persistencia SQLite tras cerrar/reabrir el proceso.

Commits de código y pruebas:
- `035de3ea0419fc701fa916153a5dd891398d2d12`: coordinador inicial.
- `2083c86af98e38b45e31b85bc74220aceffeebd9`: corrección de validación de ruta y limpieza de import.
- `431414de5f05fd727b43338d63d2ba87696e7a85`: pruebas del coordinador.

**Estado:** implementación incorporada a la rama, pendiente de CI. Antes de integrarla en los contratos A/B/C se debe validar el nuevo HEAD con CI y luego añadir una prueba de proceso que ejecute varios especialistas con el worker CAYU real, lea el bundle tras reinicio/reapertura del ArtifactStore y verifique recuperación/idempotencia.

### 24.58 — Preflight y señal de disponibilidad del worker de especificación

Se detectó que el proceso independiente de especificación escribía su marcador de disponibilidad antes de ejecutar cualquier comprobación del runtime. Además, el contenido del marcador estaba escapado como texto literal `\\n`. Esa señal no demostraba que el TaskStore estuviera disponible ni que el especialista requerido estuviera registrado; por tanto, `wait_for_file()` podía declarar listo un proceso que aún no podía consumir tareas.

Corrección incorporada:
- El runner interno `_run_specification_worker()` admite el hook opcional `runtime_preflight`; el entry point público `run_specification_worker(app, stop)` conserva exactamente la firma exigida por CAYU CLI. El proceso del harness invoca el runner interno para aplicar el preflight de prueba.
- El proceso E2E verifica TaskStore y presencia de `sdlc.business_analyst` antes de publicar el marcador, y solo después entra al worker.
- El marcador se escribe con salto de línea real (`ready\\n`).
- Se añadió una regresión que verifica que un rechazo del preflight impide iniciar el polling.

Commits: `303f8957d30a55b57125352c8897bc68a3ffc73e`, `ccc596474c4532404b477533241f774d81512d78`, `f4c7f3156db01365258a8df820638591f15bd208`.

Límite: el preflight demuestra disponibilidad mínima del TaskStore y del agente scripted; no demuestra todavía que una tarea de especificación haya sido reclamada, ejecutada y completada entre procesos. El proveedor E2E aún debe producir el contrato de contribución válido para el workflow; no se declara E2E multiagente completado. CI de estos commits pendiente.

### 24.59 — Proveedor E2E de contribuciones y prueba multiproceso con SQLite

Se amplió el proveedor scripted exclusivo del harness para reconocer el contrato scc.specification.contribution.v1 y devolver una contribución tipada con requisito, evidencia, criterio de aceptación, método de verificación, dependencias, supuestos e incógnitas. El runtime E2E registra sdlc.business_analyst; no se modifica el catálogo productivo ni se habilita inferencia GPU para esta prueba.

Se añadió una prueba de integración que:
1. Configura una base SQLite temporal compartida por el proceso padre y el worker independiente.
2. Compila una asignación con Agent Director.
3. Arranca el worker nativo de especificación como proceso separado y espera su preflight.
4. Ejecuta el coordinador, que encola la tarea en el TaskStore compartido y espera el resultado del worker.
5. Valida la publicación del bundle y el readback de bytes/digest desde el ArtifactStore.
6. Cierra y vuelve a abrir la aplicación para comprobar que el resultado de la tarea sigue disponible en SQLite.
7. Comprueba que el bundle permanece PENDING_SCC_REVIEW y no concede aprobación, Snapshot ni autorización.

Archivos: cayu-app/e2e_support/runtime.py y cayu-app/tests/test_specification_contribution_worker.py.

Commits: 1538d6b3de1a4cf319440a86510c15cb474d457a, dba8727d5b730419be34a4c4b93f60e490e2925a, be3bf2078adfcf809a26771425e114ded338308c, 3e6b9d1b13808693b68380bc11f3a542af791a4d, f9b02c9596f841e13ad738d30c06a56311a2e9a1, 284b7de89644284ab98703c7cac7689f92577e66, 7dfb5e182a44685e8f54381eee7b82df6b2167e0.

Estado de validación: el código y la prueba están incorporados, pero la prueba no se declara aprobada hasta que CI la ejecute satisfactoriamente en el HEAD que contiene todos estos cambios. La prueba cubre una asignación de especialista, no aún varias especialidades concurrentes ni las rutas completas A/B/C.


## 24.60 — Corrección de identidad de ArtifactStore para el bundle de especificación (2026-12-27)

La ejecución E2E del worker nativo de especificación llegó a completar la tarea y la coordinación del bundle, pero falló al publicar el artefacto en el `LocalArtifactStore`: `Invalid local artifact id`. El fallo no estaba en SQLite, el worker ni la validación de la contribución; estaba en el prefijo del identificador generado por el coordinador (`spec_`).

Se alineó el identificador determinista del bundle con el formato ya utilizado y validado por el flujo de artefactos de oportunidad (`art_` + SHA-256 truncado). La identidad sigue derivándose del proyecto, solicitud, ruta y digest del plan; por tanto, el replay exacto conserva identidad estable y no permite sustituir contenido bajo la misma identidad. Se añadió una aserción de regresión para exigir el prefijo canónico.

**Estado de evidencia:** el workflow del HEAD anterior `fcc7040` registró 109 pruebas aprobadas y una fallida; los otros tres jobs (SCC Governance, OPC Agents y contenedor SCC) finalizaron correctamente. La corrección quedó en los commits `0971224` y `4ccdf1d`. El resultado CI del HEAD posterior todavía debe verificarse; no se declara resuelto hasta que el job CAYU y el workflow completo pasen en el nuevo HEAD.

**Límite funcional:** este test cubre un especialista en proceso independiente, persistencia SQLite, publicación y readback del bundle. No equivale todavía al E2E integral SCC → autorización de Snapshot → dispatch → CAYU → recibo → reconciliación SCC, ni habilita ejecución productiva.

## 24.61 — E2E multiproceso con dos especialistas distintos (2026-12-27)

Se amplió el proveedor scripted exclusivo de pruebas para seleccionar la identidad de especialista desde el prompt inmutable del Agent Director y producir contribuciones distintas para Business Analyst y Solution Architect. Cada rol devuelve un `contribution_id` y `requirement_id` propios; la validación del worker continúa exigiendo que `contributor_agent_id` coincida exactamente con la asignación de la tarea.

La prueba multiproceso con SQLite ahora compila dos secciones (funcional y arquitectura), registra ambos agentes en el runtime aislado, y entrega ambas tareas al mismo worker nativo de especificación. Verifica:
- dos tareas completadas por el proceso worker independiente;
- correspondencia exacta entre agente asignado y contribución devuelta;
- bundle publicado con dos contribuciones y dos requisitos;
- readback del artefacto y persistencia de ambas tareas tras cerrar/reabrir la aplicación;
- estado `PENDING_SCC_REVIEW`, sin aprobación SCC, Snapshot ni autorización.

Esto es un incremento de cobertura de ejecución multi-especialista, no una prueba de concurrencia paralela: el worker sigue configurado con concurrencia 1 y procesa ambas asignaciones de forma secuencial. Tampoco demuestra todavía la integración con revisión SCC, Snapshot, dispatch o recibo E2E. El proveedor es determinista y no representa inferencia real de modelos ni GPU.

Commits: `5529e089` (proveedor y registro de agente) y `cbf8b6dc` (prueba multiproceso de dos especialistas). **Validación CI de estos commits pendiente**.

## 24.62 — Diagnóstico y corrección de selección del especialista en E2E (2026-12-27)

El primer CI del incremento de dos especialistas falló en la tarea de Business Analyst. El fallo se produjo durante la ejecución de la tarea, antes del ensamblaje del bundle; no se atribuye al ArtifactStore ni a SQLite. La inspección del workflow mostró que el proveedor scripted intentaba identificar Solution Architect buscando el ID literal `sdlc.solution_architect` en el texto enviado al modelo. Sin embargo, el workflow invoca al agente por separado y el prompt puede no contener ese ID literal. El selector podía devolver una contribución de identidad incorrecta.

Corrección:
- El proveedor scripted reconoce también el alcance textual explícito de arquitectura (`solution architecture` / `component boundaries`), además del ID literal cuando esté presente.
- Se añadió una prueba unitaria que comprueba salidas diferenciadas BA y Solution Architect.
- El preflight del proceso worker ahora exige que ambos especialistas del plan E2E estén registrados.
- El coordinador incluye el motivo de fallo durable del TaskStore cuando este lo expone, sin volcar prompts ni respuestas del modelo.

Commits de corrección: `8b398a3f`, `e07d5093`, `ec641116`, `fae742d8`. El test de dos especialistas y su corrección quedan **pendientes de nuevo CI**. No se considera resuelto hasta que el nuevo HEAD pase los cuatro jobs.


## 24.63 — Corrección del contrato del proveedor scripted E2E (2026-12-27)

El siguiente CI volvió a fallar en la misma prueba: 109 pasaron y falló la ejecución de Business Analyst. El mensaje durable disponible fue `Structured output validation failed after 3 attempt(s)`. La corrección anterior, basada en buscar frases en el prompt, no resolvía la fragilidad del límite de proveedor.

Se inspeccionó el contrato real de CAYU 0.28.0 en `ModelRequest` y `structured_output_spec_payload()`. El request expone:
- `request.options["structured_output"]["schema"]`: esquema JSON efectivo (la clave es `schema`, no `json_schema`).
- `request.options["agent_metadata"]`: metadata registrada en el `AgentSpec`.
- `request.tools`: catálogo de herramientas expuesto al proveedor.

El proveedor E2E ahora toma la identidad del especialista desde `agent_metadata.scc_agent_id`, toma el esquema desde `structured_output.schema` y valida la respuesta scripted contra ese esquema con Draft 2020-12 antes de emitir la llamada de herramienta. No infiere el rol por coincidencias de texto y falla cerrado ante identidad no registrada o metadatos ausentes. Los dos agentes E2E se registran con metadata explícita.

La prueba unitaria reproduce la forma de request que recibe un `ModelProvider`, sin depender del contenido de `messages`, y utiliza el esquema real `CONTRIBUTION_OUTPUT_SCHEMA`. Verifica respuestas diferenciadas para Business Analyst y Solution Architect y rechazo de un agente no asignado.

Commits: `92aadb8b`, `dc194c8a`, `2d1de725`, `849c35a7`, `0c20432e`. La evidencia CI de este HEAD aún no está disponible; la corrección está implementada en la rama, pero no aprobada. La PR continúa Draft y no se habilita ejecución productiva.


## 24.64 — Reparación de sintaxis del runtime E2E (2026-12-27)

El workflow disparado por el HEAD `002f5cf5` no llegó a ejecutar las pruebas de CAYU: la recopilación se interrumpió al importar `e2e_support/runtime.py`. El log identificó un `SyntaxError` en el registro de agentes: el bloque `AgentSpec` contenía secuencias literales `\\n` en lugar de saltos de línea reales. Los jobs de SCC Governance, OPC Agents y SCC container sí finalizaron correctamente; CAYU App falló durante la colección.

Se reparó el bloque de registro y se ordenaron los imports en `cayu-app/e2e_support/runtime.py`. La corrección quedó en el commit `bde04a92a8647ab5523bf78864a2065003bb3246`. El workflow nuevo `52190861773` aparece en estado queued al registrar esta nota. Por tanto, el arreglo está comprometido, pero aún no tiene evidencia de CI aprobada. Mantener PR Draft; no habilitar ejecución productiva ni declarar aceptado el E2E.


## 24.65 — Diagnóstico de CI y corrección del fixture multi-especialista (2026-12-27)

El workflow `52190892587` superó OPC Agents, SCC Governance y SCC container, pero falló CAYU App: 104 pruebas pasaron y 6 fallaron. Los fallos se agruparon en dos causas concretas:

1. Cuatro pruebas preexistentes del proveedor de opportunity usan requests de prueba sin atributo `options`. El proveedor E2E accedía directamente a `request.options`, rompiendo compatibilidad del fixture anterior.
2. Las dos pruebas nuevas de especificación generaban IDs `E2E-BA-001` y `E2E-SA-001`, que no satisfacen el patrón contractual `^[A-Z][A-Z0-9]*-[0-9]{3,}$` porque incluyen dos separadores. El formato correcto del fixture es `E2EBA-001` y `E2ESA-001`.

Se corrigió el acceso a options con `getattr(request, "options", {})`, preservando el fallback para requests legacy; y se ajustaron los IDs de requisito en proveedor y prueba para respetar el schema real. Commits: `2e34ec60` y `5b5b6886`. El CI de este nuevo HEAD debe ejecutarse y pasar antes de declarar estable el proveedor. No se modificó el contrato de producción ni se relajó el esquema.


## 24.66 — Persistencia autoritativa y recuperación tipada de Stage 2 Route A (2026-12-28)

La auditoría de 24.65 identificó que SCC persistía la transición y el digest de Stage 2, pero no recuperaba el contenido completo de `PreinvestmentDossier` y `PreinvestmentReview`. Se implementó `SQLitePreinvestmentStore` en `packages/opc_agents/src/opc_agents/preinvestment_store.py`, usando el mismo archivo SQLite canónico que `SQLiteGovernanceStore`. No se crea otra base ni se delega la autoridad a CAYU ArtifactStore.

El registro conserva el contenido tipado completo, aplica append-only, valida los contratos y digests en escritura/readback, vincula la revisión al dossier exacto y permite binding inmutable al registro de decisión humana SCC. `LifecycleGovernanceService` incorpora las operaciones de persistencia, binding y recuperación de Stage 2; la recuperación vuelve a comprobar identidad, digest, decisión APPROVED, autorización del principal humano y transición persistida.

Pruebas incorporadas: persistencia y reapertura SQLite, rechazo de contenido alterado, rechazo de revisión discordante, binding inmutable y recuperación tras reabrir el registro únicamente con la decisión SCC exacta.

**Estado de validación:** implementación incorporada; CI del HEAD posterior pendiente. No se conecta todavía Stage 3 desde un expediente fabricado ni se declara completa la integración Route A. El siguiente paso, después de CI verde, es conectar el propietario real del workflow Route A para resolver el expediente Stage 2 desde este registro y construir el `BlueprintInput` nativo; luego probar reinicio/reapertura y revisión SCC independiente de Stage 3.

## 24.67 — Conexión Route A Stage 2 → Stage 3 (2026-12-28)

Se incorporó `LifecycleGovernanceService.build_route_a_stage3_blueprint(...)` para cerrar la discontinuidad entre la recuperación durable de Stage 2 y la construcción nativa del Product Blueprint Stage 3. El método resuelve los identificadores exactos de dossier/revisión/decisión, exige el binding persistido a la decisión humana SCC y la transición durable, compara la identidad de proyecto/solicitud con `BlueprintInput`, y sustituye los objetos Stage 2 del input por los objetos recuperados del registro SQLite canónico antes de ejecutar `adapt_route_a_blueprint`.

Este cambio solo conecta el límite de construcción. No crea decisión SCC, no acepta Stage 3, no genera Snapshot ni autorización y no demuestra el ciclo completo. CI y pruebas de integración específicas siguen pendientes.

## 24.68 — Pruebas Stage 2 → Stage 3 (2026-12-28)

Se incorporaron pruebas positivas y negativas para `build_route_a_stage3_blueprint`. La prueba positiva cubre recuperación durable de Stage 2, binding con decisión humana exacta, adaptación de contribución especialista y construcción nativa Stage 3, verificando que no se habilite financiación. La prueba negativa cubre deriva de identidad project/request. Estado: pruebas añadidas; ejecución CI pendiente.


## 24.69 — Route A Stage 3: registro durable y recuperación SCC

Se implementó `SQLiteBlueprintStore` para persistir el Blueprint de Stage 3 y su revisión en la misma base SQLite que el gobierno SCC. El registro es append-only; valida integridad y digest; conserva identidad de proyecto/solicitud; evita reuso conflictivo de IDs; y liga la revisión a un único Blueprint. El binding con la decisión SCC es inmutable y solo se puede añadir después de comprobar una decisión humana aprobada y la transición durable exacta.

`LifecycleGovernanceService` expone persistencia de Blueprint/revisión, binding de revisión a decisión y recuperación aprobada de Stage 3. La factory canónica Route A compone automáticamente los registros Stage 2 y Stage 3 sobre la misma base. Se agregaron pruebas de persistencia/reapertura, idempotencia, alteración, conflicto, revisión y binding. `funding_authorized` continúa en `false`. **CI de este incremento: pendiente.** PR #1 sigue Draft, sin merge y sin habilitación productiva.


## 24.70 — Construcción de Stage 4 desde Stage 3 aprobado

Se añadió `build_route_a_stage4_feasibility` a `LifecycleGovernanceService`. La entrada de Stage 4 debe ser `FeasibilityInput`; el servicio recupera Stage 3 desde SQLite y vuelve a verificar Blueprint, revisión, binding de decisión humana y transición SCC exacta. Los objetos Stage 3 externos se sustituyen por los recuperados. El constructor nativo de factibilidad mantiene la validación de aceptación explícita y digest. Se añadió una prueba que intenta introducir copias manipuladas del Blueprint y revisión, comprobando que el resultado conserva el digest aprobado.

Este incremento solo construye el dossier de factibilidad; no lo persiste ni lo acepta. No autoriza fondos, Snapshot ni ejecución. **CI pendiente para el HEAD de este incremento.** PR #1 permanece Draft y sin merge.


## 24.71 — Route A Stage 4: registro durable y aceptación SCC

Se añadió `SQLiteFeasibilityStore` para conservar el dossier de factibilidad Stage 4, la revisión y su vínculo inmutable con la decisión SCC en la misma base SQLite canónica. La persistencia verifica el digest nativo, stage=4, `human_decision_required=true` y `funding_authorized=false`; la revisión debe corresponder al dossier almacenado. Los registros y bindings son append-only y los replays solo se aceptan si son idénticos.

Se conectó el store a `build_route_a_lifecycle_service` y `LifecycleGovernanceService`. El servicio puede persistir dossier/revisión, comprobar la decisión humana y transición durable exactas antes de crear el binding, y recuperar el expediente aprobado tras reabrir SQLite. La prueba integrada amplía el recorrido Stage 3 → Stage 4 con persistencia, decisión SCC, transición, binding y readback posterior a reapertura. Se añadió `test_feasibility_store.py`.

**Límite y estado:** los cambios están incorporados en la rama; CI del HEAD completo todavía debe terminar. Esto no autoriza financiación, Stage 5, Snapshot, dispatch ni producción. PR #1 permanece Draft y sin merge.

## 24.72 — CI verde y brecha empresarial de prefactibilidad (2026-12-28)

El workflow de PR `52223688211`, ejecutado sobre el HEAD `9068877f674d31efe2b9582845049b6f7419d0aa`, finalizó SUCCESS con 4/4 jobs: SCC Container, SCC Governance, OPC Agents y CAYU App. Queda validado el incremento anterior, incluida la documentación del inventario de prefactibilidad. No se declara implementada la etapa empresarial 4: el código inspeccionado dispone de estudio preliminar Stage 1, preinversión Stage 2, Blueprint Stage 3 y factibilidad histórica Stage 4, pero no de un registro durable dedicado y demostrado para Route A A3 / prefactibilidad empresarial.

La siguiente implementación debe crear un contrato de dominio específico para esa puerta empresarial, sin renombrar los históricos. Debe declarar entradas exactas, criterios de viabilidad temprana y descarte, riesgos/condiciones, evidencias, revisión y decisión humana SCC; después integrar su persistencia en la base SQLite canónica y vincularla a la transición de gobierno exacta. No crear un segundo motor ni un ledger paralelo. El workflow de push `52223682514` seguía en ejecución en el último sondeo. PR #1 continúa Draft, sin merge ni ejecución productiva.

## 24.73 Route A A3 — integración con decisión humana SCC (2026-12-28)

La fábrica de Route A conecta el registro durable A3 al mismo SQLite canónico
de SCC. El servicio valida que la decisión sea real, APPROVED, emitida por un
principal HUMAN autenticado, y que coincidan proyecto, solicitud, fase A3,
digest del dossier y transición durable. Solo después persiste la vinculación
inmutable revisión-decisión. La recuperación tras reapertura vuelve a verificar
la decisión y la transición; no genera una segunda decisión ni transición.

A3 es ordinal 3 de Route A y etapa empresarial 4 (prefactibilidad). No se
renumera la factibilidad histórica Stage 4. Se añadieron tres pruebas de
integración. CI del HEAD exacto pendiente; no declarar aceptación operativa
hasta completar todos los trabajos.

24.74 Verificación de composición A3: se añadieron pruebas de la fábrica oficial Route A, de la conexión al SQLite canónico, del rechazo de SQLite en memoria y del rechazo de un registro A3 ubicado en otra base. CI del HEAD nuevo pendiente.


## 24.75 — Bloqueo de identidad de fase A3 / Blueprint (2026-12-28)

La revisión de la integración A3 encontró que el servicio usa `route="A",
stage=3` para vincular Prefactibilidad A3 al ledger SCC. El binding histórico
del Product Blueprint Stage 3 usa la misma identidad numérica. Como el
contrato empresarial mapea A3 a Prefactibilidad (etapa 4) y Blueprint a
Definición/Diseño (etapa 7), la pareja route/stage no identifica de forma
unívoca la fase de negocio.

El CI verde del HEAD anterior no detecta necesariamente esta colisión porque
las pruebas actuales de A3 y Blueprint no demuestran coexistencia en el mismo
proyecto/solicitud. En consecuencia, A3 no se declara libre de colisión ni
aceptado en gobernanza.

La corrección debe extender el ledger SQLite existente con identidad explícita
de fase, preservar los registros/digests legacy, versionar los nuevos digests,
separar la secuencia de precedencias por identidad y probar migración,
reapertura, coexistencia, binding cruzado e idempotencia. No se crea un ledger
paralelo. A4 Factibilidad empresarial queda bloqueada hasta completar esta
corrección y su CI exacta. PR #1 sigue abierta, Draft y sin fusionar.


## 24.76 — Calidad de especificación: supuestos y desconocidos explícitos (2026-12-28)

Se amplió `analyze_specification_bundle` para consumir dos campos ya presentes en el contrato de contribución especialista: `assumptions` y `unknowns`. Antes de este cambio, el análisis estructural detectaba duplicados potenciales y ciclos de dependencias, pero podía devolver `CONSISTENT` aunque las contribuciones declarasen supuestos no validados o incógnitas pendientes.

Ahora cada contribución que declare supuestos genera `ASSUMPTIONS_REQUIRE_VALIDATION`; cada contribución con incógnitas genera `UNRESOLVED_SPECIFICATION_UNKNOWNS`. Ambos hallazgos son `REVIEW`, mantienen IDs de requisitos asociados y llevan el estado global a `REVIEW_REQUIRED`, sin convertir automáticamente una incertidumbre en bloqueo ni inventar respuestas. Los mensajes registran cantidad e identidad de contribución, no copian datos potencialmente sensibles.

Se añadieron pruebas para ambos hallazgos, sus severidades y el caso limpio sin esos campos. Se conserva el contrato de bundle, el digest determinista y la frontera de autoridad: el análisis no resuelve supuestos, no decide SCC y no autoriza ejecución. Este incremento mejora el filtro previo a convergencia; no reemplaza revisión especialista ni SCC.

**Estado:** commits `8655b411a5bdfad652f8e1ad678f43f19fb651f4` (análisis) y `40a12e74500258ae0c76bfd89dbcbabbb7f5142b` (pruebas). La validación CI del HEAD exacto de la rama queda pendiente de ejecución/resultado. PR #1 permanece Draft, abierta y sin merge.


## 24.77 — Integración OPC Agents con Design Package SCC

Se incorporó un adaptador puro `packages/opc_agents/src/opc_agents/design_package_bridge.py` para transformar el bundle validado de especificaciones de especialistas y sus casos de verificación planificados en el contrato del artefacto existente `REQUIREMENTS_SPECIFICATION`.

El coordinador nativo CAYU integra el cuerpo de solicitud SCC en el mismo bundle publicado en ArtifactStore y protegido por digest/readback. El cuerpo es compatible con `POST /v1/design/artifacts`; SCC sigue obteniendo la identidad del autor del principal autenticado y exige `design:manage`. No se introduce una API paralela, store adicional ni escritura directa a SQLite desde OPC Agents.

El puente rechaza bundles inválidos, análisis divergentes o bloqueados, y casos de verificación que no cubren exactamente los criterios de aceptación. Los casos permanecen etiquetados como planificados y no ejecutados. No se crean revisiones, controles, baseline, Snapshot ni autorización. La fase 5 sigue necesitando completar los campos de definición que no estén sustentados por las contribuciones.

Código y pruebas añadidos; su ejecución/CI para el HEAD actual debe confirmarse por separado. Documento técnico: `docs/OPC_DESIGN_PACKAGE_BRIDGE.md`.


## 24.78 Idempotencia de persistencia OPC → Design Package — 2026-12-28

Se modificó el `DesignStandardStore` SQLite existente: `record_artifact()` ahora serializa la comprobación e inserción con `BEGIN IMMEDIATE`. Un reintento con el mismo proyecto, tipo y digest de contenido devuelve el mismo `artifact_id` si las referencias de evidencia también coinciden. Si las referencias difieren, se devuelve conflicto. Un contenido nuevo genera una versión append-only. Se añadió una prueba de replay, conflicto de evidencia y nueva versión.

**Límite:** esto solo hace idempotente la persistencia SCC. No conecta todavía el consumidor CAYU→SCC ni demuestra una escritura HTTP real. El endpoint sigue exigiendo un principal autenticado SCC con `design:manage`. La PR #1 continúa Draft; las pruebas de este incremento no se han ejecutado en este entorno.


## 24.79 Handoff autenticado OPC → Design Package SCC — 2026-12-28

Se extendió el `SCCDispatchClient` existente con `record_design_artifact()`, que reutiliza el transporte HTTP y emite el token HMAC de workload de un solo uso para el endpoint SCC existente `POST /v1/design/artifacts`. El permiso `design:manage` y el `owner_id` se resuelven en SCC; no se confía en identidad declarada por CAYU.

El coordinador OPC puede recibir un `scc_design_client` inyectado y enviar el payload tras verificar el readback del bundle CAYU. El recibo registra por separado `scc_design_artifact_persisted` y `scc_design_artifact_id`. La inyección del cliente desde el composition root y la prueba HTTP/readback real siguen pendientes. La prueba de coordinador añadida utiliza un cliente simulado y no equivale a aceptación E2E.

## 24.80 — Transporte OPC autenticado: prueba contractual y brecha de composición — 2026-12-28

Se añadieron dos pruebas del método `SCCDispatchClient.record_design_artifact()` en la suite existente de workload identity. La prueba positiva verifica la ruta exacta `POST /v1/design/artifacts`, Bearer, cabecera HMAC de workload, payload íntegro y ausencia de `owner_id`. La prueba negativa rechaza campos adicionales que no pertenecen al contrato. Commit: `0949714b57d07adef88df07c99c2b7db90c1a3e7`. Las pruebas están pendientes de ejecución CI.

La inspección del árbol canónico confirma que CAYU registra el task type de contribución y el worker especialista. Sin embargo, `execute_specification_plan()` no tiene una llamada localizada desde el composition root, router o servicio de aplicación. El coordinador existe como callable, no como flujo invocable integrado. Por tanto, la inyección opcional de `SCCDispatchClient.from_environment()` aún no puede declararse conectada. No se añadirá una ruta improvisada ni se reutilizará el endpoint de oportunidades: se debe definir el punto de entrada correcto del workflow OPC, con entrada ligada al proyecto/solicitud y al plan compilado, y conectarlo al coordinador existente.

**Estado:** transporte implementado y prueba contractual añadida; ejecución de pruebas pendiente; composition/invocación runtime pendiente; HTTP real, principal `design:manage` y readback SCC no demostrados. Sin aprobación, Snapshot ni autorización automática. PR #1 permanece Draft, abierta y sin merge.


## 24.81 — Reconciliación D3-D y conexión de Specification Engineering — 2026-12-28

Esta sección actualiza los estados históricos anteriores y debe leerse junto con `MASTER-PROJECT-HANDOFF.md`.

### D3-D: estado real

- La base SCC ya incluye `GovernanceDecisionService`, `GovernanceResourceStore`, `build_governance_decision_service()` y resolución de aprobación exacta por recurso/revisión/digest. Comparten el SQLiteStore canónico; no crear sustitutos.
- También existe `DevelopmentIdentityProvider`, pero está restringido a `SCC_ENVIRONMENT=development` y `SCC_DEV_IDP_ENABLED=true`; el ejemplo lo mantiene desactivado y no concede permisos de aprobación. No es identidad humana productiva.
- `WorkloadTokenVerifier` autentica servicios, no personas. No se asignará autoridad de aprobación humana a identidades de workload.
- La API aún no compone la factory de decisiones ni expone una ruta HTTP autenticada D3-D. El deployment debe suministrar resolver humano confiable y callback de autorización por acción/proyecto/recurso. No inventar issuer, claims, roles o permisos.
- Perfil de proyecto, bundle de preparación, procedencia completa y proveedor OPC read-only siguen pendientes. Ninguna decisión aprobatoria, preparación productiva o ejecución se activa.

### Specification Engineering A6/A7

El servicio compilador, Agent Director, task type y worker nativo ya existen. No se localizó un caller de aplicación propietario de la transición empresarial A6/A7 que invoque el servicio con contexto SCC autorizado. No introducir evento artificial en `build_app()`, ni lógica de ejecución en `LifecycleGovernanceService.advance()`. La integración debe usar el propietario real de transición y su contrato de entrada; la contribución resultante continúa DRAFT y pendiente de revisión SCC.

### Gate y evidencia

No se declara integración HTTP de aprobación ni invocación A6/A7 completadas. No se aprueba, crea Snapshot, autoriza, despacha ni ejecuta por efecto de estos cambios. La siguiente implementación solo procede cuando existan los contratos upstream descritos; debe reutilizar los componentes ya existentes y añadir pruebas negativas y positivas en el mismo SHA.


## 24.82 — Precisión del gate Route A A6/A7 y brecha del productor — 2026-12-28

La inspección de código confirma que el ledger Route A contiene A1–A12 y que `accept_design_phase()` acepta A1–A10 mediante evidencia `DesignStandardStore` READY, digest exacto y binding `recorded_by == decided_by`. A6 corresponde al índice 5 (`PRODUCT_DEFINITION`) y A7 al índice 6 (`UX_UI_ARCHITECTURE`). A11 usa el gate de autorización/Snapshot exacto; A12 mantiene aceptación separada.

`RouteAGovernanceService` ya envuelve las puertas de ledger. No se encontró su ruta HTTP en `api.py`; no agregar otra puerta. El faltante es el productor de evidencia/caller de aplicación: obtener ProjectContext y referencias de fuentes SCC autorizadas, compilar con Agent Director, ejecutar la tarea CAYU existente, publicar el artefacto DRAFT y persistir evidencia de fase validada sin que el agente se autoapruebe.

`DesignStandardStore.record_phase()` valida/persiste; no es productor ni orquestador. Hasta localizar el owner real del ciclo de solicitud/proyecto y su contrato de contexto, no introducir llamadas artificiales en `build_app()` o `LifecycleGovernanceService.advance()`. No aprobar, crear Snapshot, autorizar ni despachar.

 
## 24.83 — Separación de funciones en aceptación Route A (2026-12-28)

Se rectifica el criterio de actor del gate `SQLiteRouteALedger.accept_design_phase()`. La igualdad entre `recorded_by` y `decided_by` propuesta en una nota intermedia era contraria al principio de revisión independiente. El criterio implementado es ahora `recorded_by != decided_by`: quien registra la evidencia no puede ser quien acepta la fase en nombre de SCC.

El gate conserva las comprobaciones de evidencia READY, digest exacto, proyecto, ruta y ordinal canónico, además de las validaciones particulares A8–A10. Se incorporó una prueba negativa que rechaza la misma identidad para ambos roles. El servicio `RouteAGovernanceService` documenta correctamente cobertura A1–A10.

**Límite:** comparar identificadores no autentica a la persona decisora. La futura composición HTTP debe resolver el principal confiable y derivar `decided_by` del principal, no del body. No se añadió endpoint, permiso ni aprobación automática. La prueba queda pendiente de CI del HEAD final.


## 24.84 — Frontera workload de Specification Engineering y eliminación de persistencia paralela (2026-12-28)

### Hallazgo

El coordinador CAYU ya publicaba el bundle en el ArtifactStore existente y el cliente `SCCDispatchClient` enviaba un token HMAC de workload para escribir y leer el Design Package SCC. Sin embargo, la API de artefactos resolvía esas llamadas exclusivamente mediante `principal_resolver` y exigía `design:manage`. El deployment SCC compone automáticamente `workload_principal_resolver`, no un principal humano. Por tanto, el transporte del cliente y la frontera de autorización de la API no estaban alineados; los tests previos del cliente usaban transporte simulado y no demostraban la escritura HTTP real.

### Corrección implementada

- `POST /v1/design/artifacts`: si llega `X-SCC-Workload-Token`, usa `workload_principal_resolver`, comprueba el binding activo con Motor Registry y exige `design:submit`.
- El camino workload acepta exclusivamente `project_id`, `artifact_type`, `content` y `evidence_refs`; solo permite `REQUIREMENTS_SPECIFICATION`, fuerza `DRAFT` y deriva `owner_id` del principal autenticado.
- `GET /v1/design/artifacts/{artifact_id}`: permite readback workload con `design:read` y binding activo. Si no se presenta token workload, conserva el camino de lectura mediante principal humano confiable.
- Las operaciones de revisión, baseline, Snapshot, autorización, verificación y aceptación continúan bajo `principal_resolver`; el workload no recibe autoridad humana.
- Se añadieron pruebas de API para submit/readback, scopes separados, binding de motor, rechazo de campos adicionales, rechazo de elevación a APPROVED y rechazo de aceptación por workload.

### Reconciliación de persistencia

Se retiraron `SpecificationBundleStore` y su test aislado. Esa implementación creaba una tabla/almacén OPC adicional y probaba un bundle sintético independiente del coordinador CAYU. No era compatible con la decisión de no crear otro almacén. Se conservan como fuentes canónicas:
- CAYU TaskStore y ArtifactStore para tareas y artefactos operativos.
- SCC DesignStandardStore y SQLite canónica para el Design Package y su revisión.

### Validación pendiente

Se añadió una prueba de integración que compone un plan inmutable, ejecuta dos especialistas mediante el worker nativo separado, publica el artefacto en un proceso SCC HTTP independiente con workload HMAC, y exige readback desde SQLite SCC con digest, referencias, propietario y estado DRAFT coincidentes.

**Estado:** código, pruebas y documentación incorporados en PR #1; CI del HEAD resultante pendiente. Hasta que el job CAYU App y el workflow completo terminen SUCCESS, no declarar validada la frontera HTTP. Esta prueba no conecta todavía al caller empresarial propietario de A6/A7; el contexto del proyecto y las secciones deben seguir procediendo de una fuente SCC confiable. No se aprueba, crea Snapshot, autoriza, despacha ni habilita producción.



## 24.85 — Corrección de test heredado y estado CI — 2026-12-28

El workflow #52255011092 detectó una referencia residual después de retirar el almacén paralelo: `packages/opc_agents/tests/test_specification_engineering_e2e.py` todavía importaba `SpecificationBundleStore` y los adaptadores heredados `route_a_adapter/route_b_adapter/route_c_adapter`. Ese test simulaba aceptaciones y recibos en memoria; no ejecutaba SCC, CAYU ni el DesignStandardStore canónico. No era una E2E empresarial real y no debía conservarse como evidencia.

Se eliminó el test heredado. La cobertura vigente queda separada:
- Pruebas de adaptadores nativos A3/B4/C7 y análisis estructural en `packages/opc_agents/tests`.
- Prueba real de publicación/readback OPC → SCC HTTP/SQLite en `cayu-app/tests/test_specification_contribution_worker.py`.
- Aceptación y autorización siguen fuera de este flujo de contribución.

El fallo CI #52255011092 fue de colección de tests por import residual, no de la API workload ni del E2E nuevo. Se requiere workflow nuevo sobre el HEAD posterior a la eliminación. No declarar verde hasta completar los cuatro jobs.


## 24.86 — Contratos completos de agentes transversales y enrutamiento de eventos (2026-12-28)

### Auditoría de contratos

Se contrastaron los contratos existentes con los módulos reales:

- Ruta A: intake y catálogo de 12 fases en `packages/opc_agents/src/opc_agents/project_intake.py`.
- Ruta B: `scc.route_b.stage.v1` y `scc.route_b.review.v1`, siete etapas, en `packages/opc_agents/src/opc_agents/route_b.py`.
- Ruta C: `scc.route_c.integrated_stage.v1` y `scc.route_c.integrated_review.v1`, doce etapas y partición NEW/EXISTING/SHARED, en `packages/opc_agents/src/opc_agents/route_c.py`.
- Correspondencia entre las doce etapas empresariales, nueve lifecycle IDs y fases A/B/C: `docs/contracts/SCC-12-STAGE-LIFECYCLE-MAPPING.md`.
- Contratos de entrada/salida, eventos, destinatarios, autoridad, idempotencia y aceptación de los seis agentes: `docs/contracts/SCC-TRANSVERSAL-AGENT-EVENT-CONTRACTS.md`.

No se sustituyeron los contratos A/B/C ni se creó un motor de lifecycle paralelo.

### Corrección de integridad

La inspección del HEAD detectó que el event store ya intentaba leer `event.recipient_roles`, pero el dataclass y su builder no exponían/persistían consistentemente ese campo. Se completó el campo en el contrato `TransversalLifecycleEvent`, su validación, serialización y reconstrucción desde SQLite.

El registro de destinatarios ahora es explícito:

- `LIFECYCLE_PREPARATION_READY` → PROJECT_DIRECTOR, MEMORY_MANAGER, QCID.
- `COPILOT_QUERY_REQUESTED` → COPILOT.
- `OPC_AGENT_SELECTION_REQUESTED` → AGENT_SELECTOR.
- `OPC_PROMPT_COMPILATION_REQUESTED` → PROMPT_DIRECTOR.
- `PHASE_UPDATED` conserva los seis roles únicamente para compatibilidad histórica.

Un nuevo tipo de evento sin regla registrada debe proporcionar destinatarios explícitos; de lo contrario, se rechaza. Los destinatarios forman parte del digest semántico de idempotencia. Los sobres históricos sin el campo mantienen sus entregas existentes y no se reescriben.

### Pruebas incorporadas

- Enrutamiento exacto de preparación a tres consumidores.
- Enrutamiento de Copilot, Agent Selector y Prompt Director a un único propietario.
- Rechazo de rol desconocido, cambio de destinatarios con misma clave y tipo de evento no registrado sin destinatarios.
- Replay exacto de sobre histórico sin recipient_roles, preservando sus seis filas antiguas.

### Estado y límites

Los seis contratos están definidos. Los tres handlers SCC de lectura/recomendación y los adaptadores Copilot/OPC existen, pero la composición productiva completa no está cerrada. Los productores dedicados de consulta Copilot, selección OPC y compilación OPC siguen pendientes. El worker sigue siendo una primitiva supervisable; no se declara servicio residente ni E2E multiproceso aceptada.

El evento de preparación no crea Snapshot, autorización ni dispatch. El PR #1 permanece Draft y producción deshabilitada.

**CI:** workflow #52269988397, commit `37afc0d6368d0e4873b8ed78104c88b2a87fa85d`, consultado durante la ejecución: SCC Governance, OPC Agents y CAYU App estaban `in_progress`; SCC Container estaba `queued`. Este registro no afirma PASS. Debe volver a consultarse el resultado final del workflow.


## 24.87 — Vinculación de sesiones Copilot con solicitudes SCC (2026-12-28)

Se implementó la primera parte del productor transversal Copilot: asociación opcional y persistente entre sesión, proyecto y solicitud SCC. `CopilotMemoryStore` incorpora `request_id` mediante migración SQLite aditiva; las sesiones previas mantienen `NULL` y conservan compatibilidad. La API permite recibir `request_id` únicamente al crear sesión, y el almacén verifica la existencia única del intake, su ruta A/B/C, estado `ROUTE_SELECTED`, alcance proyecto/solicitud y digest SHA-256 antes de persistir la asociación.

Se añadieron pruebas para asociación válida y readback, solicitud inexistente, digest manipulado, requisito de proyecto y migración de esquema legado. También se agregó cobertura HTTP para el nuevo campo.

**Límite:** todavía no se publica `COPILOT_QUERY_REQUESTED`. Falta resolver la fase específica y la etapa empresarial desde el intake, asociar el turno con una identidad idempotente durable y encolar el evento después de persistir el mensaje. No se permite que el cliente proporcione ruta/fase/etapa ni se ejecuta el handler durante la petición HTTP. No se declara Copilot transversal completo ni E2E.

**Validación:** cambios publicados en la rama del PR #1; CI del nuevo HEAD pendiente. PR permanece Draft y producción deshabilitada.


## 24.88 — Idempotencia durable de turnos Copilot (2026-12-28)

Se corrigió primero la ubicación de las pruebas de asociación de solicitud: estaban fuera de la clase de tests y después de `unittest.main()`, por lo que no se recogían. Las pruebas ahora están dentro de `CopilotMemoryStoreTests`. Se implementó `copilot_turns` en SQLite para reclamar atómicamente cada turno con clave idempotente, persistir el mensaje de usuario y registrar el estado `RUNNING`/`COMPLETED` junto con la respuesta. El endpoint admite `idempotency_key`; replay completado devuelve la respuesta persistida sin segunda llamada al modelo, y colisiones de contenido o turnos aún procesándose se rechazan.

Pruebas añadidas: replay sin segunda inferencia, reutilización de clave con contenido distinto y rechazo de ejecución duplicada mientras el turno está `RUNNING`. Se restauró además la prueba de asociación válida de solicitud verificada, que no había quedado en el archivo tras la corrección de estructura.

**Límites:** clientes antiguos que no envíen clave mantienen el comportamiento legado; un turno abandonado en `RUNNING` queda bloqueado hasta política explícita de recuperación. No se publica todavía `COPILOT_QUERY_REQUESTED`: falta evidencia autoritativa de fase/etapa vigente y cerrar el contrato asíncrono para evitar que el worker ejecute una segunda inferencia. No se habilita worker ni producción.

**Validación:** código y pruebas publicados en `feature/opc-agent-catalog-v1`; CI del nuevo HEAD pendiente. PR #1 permanece abierto y Draft.


## 24.89 — Corrección de fallos detectados por CI en turnos Copilot (2026-12-28)

La ejecución CI `52272265221` detectó siete fallos en `scc_governance` (856 tests passed, 48 subtests passed). La causa directa fue un typo `return responsee` en `SCCCopilotSessionService.respond`, que producía `NameError` y respuestas HTTP 500. Se corrigió a `return response`. También se detectó que la prueba de solicitud inexistente se ejecutaba sobre una base sin tabla `scc_project_intakes`; la consulta ahora convierte específicamente el caso SQLite `no such table` en `NotFoundError` de solicitud no encontrada, sin ocultar otros errores operativos.

Commit correctivo: `1b5b16de2541a0c7f252409447cd606d5b22a3d0`. Esta corrección se basa en logs reales de CI, no en ejecución local. La validación del nuevo HEAD queda pendiente de una nueva ejecución CI. No se declara verde hasta que terminen los cuatro jobs.


## 24.90 — Inspección segura de turnos Copilot y cierre idempotente inmutable (2026-12-28)

Se añade lectura `get_turn` limitada al principal propietario para inspeccionar el estado durable de un turno sin reclamarlo ni reejecutarlo. Se endurece `complete_turn`: un segundo cierre de un turno COMPLETED solo se acepta si la respuesta coincide exactamente con la persistida; un resultado diferente genera conflicto. Se incorporan pruebas de aislamiento entre principales, inspección de RUNNING sin takeover y rechazo de cierre con respuesta divergente.

Contrato actualizado en `docs/contracts/SCC-TRANSVERSAL-AGENT-EVENT-CONTRACTS.md`, sección 11.1. La inspección no constituye recuperación automática. Los turnos RUNNING permanecen bloqueados para replay hasta que exista una política explícita y auditable que resuelva la incertidumbre de ejecución externa.

Commits de implementación: `602e806dc592e5d30924e765e35452f5664c436c`, `4568a95c75f70943449df490e3a32cb780fdc5d7`, `0e18a12b7d4d6a58cba3226164eea5ed355f4593`. Validación CI del nuevo HEAD pendiente.

## 24.91 — Auditoría de fuente autoritativa de progreso A/B/C para Copilot (2026-12-28)

Se inspeccionaron `governance_gate.py`, `lifecycle_service.py`, `project_intake.py`, `lifecycle_context.py` y los contratos de mapping/persistencia. Hallazgo: existe `lifecycle_transitions` append-only con transiciones aprobadas, pero no hay evidencia suficiente para convertir su `stage` directamente en `RoutePhaseId`. El intake acredita ruta y catálogo, no fase actual. `LifecycleGovernanceService` compone contratos históricos A1–A10, B1–B7 y C1–C12; por tanto, el ledger con cardinalidad 1–12 no prueba cobertura canónica completa de A1–A12. El resolvedor existente `resolve_preparation_route()` solo sirve para la etapa empresarial 8.

Se documentó el límite en `docs/ROUTE-PHASE-PERSISTENCE-DESIGN.md`, sección 11, y en `docs/contracts/SCC-TRANSVERSAL-AGENT-EVENT-CONTRACTS.md`, sección 11.2. No se implementó un resolvedor que invente la fase vigente. El productor `COPILOT_QUERY_REQUESTED` continúa bloqueado hasta definir y verificar la fuente de progreso de A/B/C, incluyendo dossier, review, decisión, transición, digests y replanificación.

Commits: `a863bb42d146af6be48af356f333f5a8727bb6b7`, `ad2d59e421cf5954eba3d8caaf79f8095497e463`. CI del nuevo HEAD pendiente.

## 24.92 — Auditoría de persistencia de evidencia por ruta A/B/C (2026-12-28)

Segunda inspección estática: `lifecycle_transitions` valida decisiones y secuencia de contratos históricos; Ruta A dispone de stores de dominio separados y bindings específicos para fases inspeccionadas; Ruta B tiene modelos/validadores de dossier y review en `route_b.py`, pero no se confirmó allí un store SQLite ni binding persistido review→decisión; Ruta C dispone de `SQLiteRouteCStore` con dossiers, reviews y bindings inmutables. No se debe implementar un resolvedor uniforme que presuponga persistencia simétrica.

Se documentó la evidencia y la secuencia corregida en `docs/ROUTE-PHASE-PERSISTENCE-DESIGN.md`, sección 12. Se mantiene la decisión de no crear una tabla paralela. Antes del runtime resolver hay que inventariar los adaptadores B y stores A en la composición del servidor, unificar la interfaz de lectura verificada y ampliar el ledger común solo si se demuestra que las referencias no se pueden resolver de forma compatible.

El resolvedor Copilot sigue bloqueado: no existe aún demostración de `current_route_phase_id` para A/B/C. No se ejecutaron pruebas runtime para este incremento.

## 24.93 — Persistencia durable y binding SCC de Route B (2026-12-28)

Se cerró el primer déficit de persistencia de Ruta B identificado en la auditoría 24.92. Nuevo `packages/opc_agents/src/opc_agents/route_b_store.py`: SQLiteRouteBStore sobre la base SCC canónica, con dossiers/reviews/bindings append-only, verificación de digest en escritura y lectura, y relación exacta review→decision SCC. `LifecycleGovernanceService.advance()` para B persiste evidencia y enlaza el digest de aprobación de la transición; `resolve_approved_route_b_stage()` recupera solo evidencia con decisión humana APPROVED y transición exacta. Se añadió `build_route_b_lifecycle_service()` y las fábricas de A/C componen el store B en la misma base.

Pruebas añadidas en `packages/opc_agents/tests/test_route_b.py`: reopen SQLite, inmutabilidad, revisión vinculada, binding exacto y flujo B1 completo hasta el resolvedor. CI del nuevo HEAD pendiente.

**Límite:** transiciones B históricas sin dossier/review persistido permanecen sin verificar; no se elevan retroactivamente. El resolvedor global de RoutePhaseId A/B/C, replanificación/retrabajo y la exposición del contexto al servidor/Copilot siguen pendientes. No se habilitó productor Copilot ni worker.

## 24.94 — Lectura inequívoca y endurecimiento de Route B (2026-12-28)

Se amplió `SQLiteRouteBStore` con lectura por scope exacto y enumeración de reviews verificadas. `get_dossier_by_scope()` falla ante varias versiones del mismo proyecto/solicitud/stage; no usa el último timestamp como sustituto de fase vigente. `resolve_approved_route_b_stage()` valida el binding a través de `authorize_transition()` de SCC, exige digest de aprobación coincidente y transición persistida exacta. Se verificó en prueba el uso por principal humano con permiso de transición sin requerir rol de auditoría.

Se añadieron pruebas de ambigüedad por versiones, lectura de reviews y principal de transición. Documentación actualizada en `docs/ROUTE-PHASE-PERSISTENCE-DESIGN.md` sección 14.2 y `docs/contracts/SCC-TRANSVERSAL-AGENT-EVENT-CONTRACTS.md` sección 11.4.

**CI:** el run `52274423211` no valida el HEAD actual porque corresponde a un commit anterior a estos cambios. No se declara verde. El resolvedor global A/B/C y la exposición Copilot siguen pendientes.


## 24.95 — Corrección de dos fallos de prueba Route B detectados por CI (2026-12-28)

El job `opc_agents` del run `52274564087` reportó 484 passed, 1 skipped y 2 failed. Los dos fallos estaban en fixtures/assertions añadidos para Route B: el test de conflicto de ID utilizaba un dossier alterado con digest inválido en lugar de otro dossier válido con contenido diferente; el test fail-closed usaba credenciales/decision_id que no correspondían al registro de decisión y fallaba antes de llegar al guard del store ausente. Se corrigieron ambas pruebas en `a4cf1632fd3c2a88a860fa17b30be939534131c2`. El nuevo SHA aún no tiene CI asociado; no se declara resuelto hasta que el job vuelva a pasar.

## 24.96 — Auditoría de cobertura de evidencia Route A y `advance()` (2026-12-28)

La factoría Route A compone cuatro stores de dominio en la base SQLite canónica: preinvestment, blueprint, feasibility y Route A prefeasibility. El servicio ofrece flujos explícitos de persistencia/binding/recuperación para A2, A3 y A4. No se encontró store de delivery ni esos métodos para los slots históricos A5-A10; A1 intake no sustituye evidencia dossier/review aceptada. La auditoría de `advance()` muestra persistencia y binding específicos solo para B. C mantiene su flujo propio mediante `SQLiteRouteCStore`; no se interpreta esto como ausencia de persistencia C.

No se añadió store nuevo. Próximo paso: completar inventario A1-A12 y revisar si existe persistencia de delivery reutilizable antes de implementar. Resolver fase solo con evidencia verificable; bloquear publicación de progreso Copilot si hay evidencia ausente o ambigua. `COPILOT_QUERY_REQUESTED` sigue bloqueado.

## 24.97 — Corrección del catálogo contractual Route A a doce fases (2026-12-28)

LifecycleGovernanceService ahora exige doce slots A1-A12. A1-A10 conservan validadores dossier/review. A11 y A12 son slots especializados que solo se pueden completar mediante las puertas SCC existentes de autorización exacta del Snapshot y verificación/aceptación independiente. El avance genérico los rechaza. Se añadieron pruebas de cardinalidad y no-bypass. También se corrigió la expectativa del test multiproceso: la fila SQLite deliberadamente manipulada debe permanecer alterada y única tras rechazarse el replay.

## 24.98 — Scope exacto de evidencia de fases Route A (2026-12-28)

Se cerró una brecha de integridad entre el ledger canónico de Ruta A y DesignStandardStore: el primero distingue project_id + request_id + phase_id, pero design_phase_evidence conserva una fila por project_id + route + phase. Sin un request_id dentro del payload verificado, podía intentarse reutilizar evidencia de una solicitud distinta del mismo proyecto.

Cambios incorporados:

- DesignStandardStore.record_phase() exige request_id en toda evidencia Route A.
- SQLiteRouteALedger.accept_design_phase() exige coincidencia exacta entre el request del ledger y el request persistido en el payload.
- El ledger recalcula SHA-256 sobre el JSON canónico leído; no confía solamente en el digest declarado en la fila.
- A12 persiste también el request exacto junto con Snapshot y aceptación.
- Se añadieron regresiones para replay entre requests y manipulación del payload sin actualización del digest.

No se creó tabla ni almacén adicional. La restricción existente de una evidencia por proyecto/ruta/fase se conserva; no se declara soporte de múltiples versiones simultáneas en esa clave.

Código y pruebas publicados en 3d779901a6c7fe1c32643478a05e9113705717ed. Workflow 52277997503 en cola al registrar este incremento; pendiente de resultado sobre ese SHA. No se declara CI aprobado ni E2E. El resolvedor global de progreso A/B/C sigue bloqueado hasta completar la interfaz de lectura verificable y sus pruebas.


## 24.99 — Corrección de fallos CI del binding request-scoped Route A (2026-12-28)

El primer CI del incremento request-scoped detectó un error de alcance de importación en SQLiteRouteALedger.accept_design_phase(): un import json local provocaba UnboundLocalError al calcular el digest canónico. Se trasladó json al ámbito del módulo. También se corrigió el fixture de recuperación A12, que aún no incluía request_id en la evidencia de fase A12 ni en el A11 simulado.

El run 52277997503 registró 19 fallos en scc_governance (848 passed, 48 subtests passed), todos asociados a esos dos puntos. No se declara éxito del incremento por esa ejecución.

Correcciones publicadas en 8b3bb15c0a478400e2581edafd7a88f464038d68 y ad71e0fbe852920337069d1e53f60485747a1d57. Nuevo run PR 52278280304 sobre el HEAD ad71e0fbe852920337069d1e53f60485747a1d57: en curso; opc_agents SUCCESS, los otros tres jobs todavía ejecutándose. Pendiente cierre 4/4.


## 24.100 — Corrección de regresiones y validación parcial del binding Route A (2026-12-28)

El run 52278457144 encontró un único fallo después de corregir el orden de lectura/digest: la prueba de secuencia A2 utilizaba un digest incorrecto y por ello alcanzaba antes el control de integridad que el control de predecesora. El fixture ahora usa el digest real de la evidencia, conservando la intención de probar que A2 no puede adelantarse a A1.

En el run 52278637108 sobre HEAD c5b3f907eba083464c0d91254a93f428703c81a9:
- SCC Governance: SUCCESS — 867 pruebas y 48 subpruebas.
- OPC Agents: SUCCESS — 489 pruebas, 1 omitida; 18 pruebas de adaptadores.
- SCC Container: SUCCESS.
- CAYU App: seguía IN_PROGRESS en la última consulta.

No se declara 4/4 ni E2E. La evidencia Route A histórica sin request_id no se completa por inferencia; queda sin verificar. El resolvedor global A/B/C y su integración con el contexto Copilot continúan pendientes.


## 24.101 — Auditoría de contratos transversales y continuidad Route A (2026-12-28)

HEAD de auditoría: e56539772e6ee67c0fa367c3270493d61a3e40cb. La documentación de contratos cubre los seis agentes (Copilot, Project Director, Memory Manager, QCID, Agent Selector y Prompt Director) y el séptimo elemento de enrutamiento evento→destinatarios. Los seis adaptadores existen en código y el event store persiste destinatarios, digest semántico e idempotencia. Sin embargo, el composition root de server.py crea el coordinador con un mapa de handlers vacío y no inicia TransversalAgentWorker. Los productores dedicados COPILOT_QUERY_REQUESTED, OPC_AGENT_SELECTION_REQUESTED y OPC_PROMPT_COMPILATION_REQUESTED siguen pendientes. Por tanto, los siete contratos están incorporados, pero no plenamente integrados en runtime. No afirmar operación transversal completa ni habilitar handlers ficticios.

Se completó la auditoría de evidencia A1-A12 solicitada en páginas 98-99 del expediente 74. DesignStandardStore cubre evidencia canónica A1-A10; A8-A10 tienen controles específicos y A11/A12 utilizan gates SCC dedicados. Hay stores de dominio para intake, preinversión, prefactibilidad, blueprint y factibilidad; B y C tienen stores durables y bindings propios. La brecha restante es la correlación verificable entre esas fuentes, reviews/bindings, decisiones SCC y el ledger canónico, no la ausencia general de almacenamiento. En particular, A5 todavía no coteja decision_ref con la decisión SCC persistida exacta; A1-A7 no tienen correlación uniforme en accept_design_phase. No crear otro store o ledger.

Documentación ampliada:
- docs/contracts/SCC-TRANSVERSAL-AGENT-EVENT-CONTRACTS.md, sección 12.
- docs/ROUTE-PHASE-PERSISTENCE-DESIGN.md, sección 14.9.
- MASTER-PROJECT-HANDOFF.md, auditoría de continuidad.

Validación: el HEAD e56539772e6ee67c0fa367c3270493d61a3e40cb terminó workflow 52279008987 con 4/4 jobs SUCCESS. Los documentos de esta auditoría se publicaron después; el nuevo HEAD fba7e1009a7c69d269d1002f9d53e685e5a85565 tiene workflow 52279676887 en ejecución. No transferir el PASS del HEAD anterior al nuevo SHA.

Siguiente incremento técnico: correlación read-only de evidencia existente, empezando A1-A5 y especialmente la decisión SCC de A5; después A6-A10; luego resolvedor de progreso A/B/C con replanificación y reapertura. Mantener current_route_phase_id no resuelto si falta evidencia exacta y COPILOT_QUERY_REQUESTED bloqueado.


## 24.102 — Corrección fail-closed del coordinador transversal (2026-12-28)

Se retiró la construcción de `TransversalAgentCoordinator(transversal_store, {})`. El servidor ya no acepta silenciosamente un registro vacío: la composición transversal exige exactamente seis handlers callable y rechaza roles ausentes, desconocidos o no ejecutables. Si se conecta la preparación de ciclo de vida sin handlers completos, la aplicación falla al arrancar.

La corrección evita que eventos de preparación se persistan como si existiera coordinación efectiva cuando no hay consumidores. Pruebas nuevas cubren composición vacía, incompleta y estructura completa.

Esto aún no equivale a runtime operativo: falta el composition root que construya los handlers reales de SCC, Copilot y OPC; el Dockerfile SCC no instala OPC; y el worker debe correr como proceso independiente. No se habilita producción ni se afirma E2E.


## 24.103 — Runtime transversal: composition root y worker independiente (2026-12-28)

Se implementó el composition root canónico `opc_agents.transversal_runtime:build_transversal_coordinator`: registra exactamente los seis handlers con servicios propietarios SCC/OPC. Los stores SCC reutilizan el SQLite canónico. OPC utiliza `AgentDirector` y `ContextOverlay`; Prompt Director llama `AgentDirector.compile_prompt` con tarea, contexto y refs explícitas. Copilot usa `SCCCopilot` y el gateway configurado, cuya disponibilidad/model identity se verifica al componer.

Se añadió `scc-transversal-worker` como entrypoint independiente. El worker carga el factory de composición, comprueba los seis handlers y que el coordinator use la misma ruta SQLite canónica. No recupera automáticamente entregas RUNNING; exige cutoff explícito para evitar reclamar trabajo que aún pudiera estar activo. La imagen SCC instala también OPC y define el factory canónico.

La integración conserva límites de autoridad: handlers de lectura/recomendación, manifiestos y asignaciones pendientes de aprobación, sin autorización ni dispatch a CAYU. El proceso HTTP y el worker son procesos separados.

**Criterios todavía abiertos:** confirmar CI del SHA actual; ejecutar el worker separado con modelo configurado; validar entrega persistida y resultado, recuperación después de reinicio y concurrencia multi-proceso; verificar productores de eventos para Copilot/Agent Selector/Prompt Director. Hasta completar esas pruebas, el runtime está compuesto en código, pero no se declara E2E aceptado ni productivo.


## 24.104 — Perfil Compose aislado del worker transversal (2026-12-28)

Se incorporó `scc-transversal-worker` como servicio Compose opcional bajo el perfil `transversal-worker`. Comparte imagen, volumen y ruta SQLite canónica con la API SCC, pero se ejecuta como proceso independiente. Tiene worker ID explícito, factory de composición de seis agentes y dependencia de healthcheck SCC. No forma parte del arranque normal.

El perfil requiere gateway de modelo configurado en `.env`; no introduce modelo falso ni fallback. Su activación es explícita y no debe hacerse en producción hasta completar productores de eventos y E2E. En particular, `LIFECYCLE_PREPARATION_READY` solo se produce si se inyecta el adaptador de preparación confiable; `COPILOT_QUERY_REQUESTED` sigue bloqueado por falta de resolvedor autoritativo de fase/etapa. Agent Selector y Prompt Director ya se ejecutan dentro de la preparación OPC y no deben repetirse por eventos redundantes.

La adición no crea otro store: reutiliza `scc_data` y `SCC_DATABASE_PATH=/var/lib/scc/scc.sqlite3`.


## 24.105 — Impact Analysis, dependencias y regresión — 2026-12-28

Se amplió el análisis de impacto para que la comparación AS-IS/TO-BE sea explícita y no dependa de inferencias del agente. Los componentes afectados incluyen versión, dependencias e interfaces existentes; el TO-BE incluye dependencias propuestas, interfaces, migración y rollback. Los activos existentes de B/C se resuelven contra el baseline aprobado.

Las dependencias TO-BE no resueltas bloquean. Una eliminación de dependencia requiere migración declarada. Cada componente o interfaz existente afectado debe quedar cubierto por evidencia de regresión PASS; una prueba que solo cubra parte de los objetivos no satisface el gate. El nuevo indicador opcional conserva la estabilidad del digest v1 cuando no se utiliza.

**Límite:** la compatibilidad hacia atrás sigue UNKNOWN cuando falta el contrato TO-BE verificable. Falta el adaptador autenticado para construir el baseline desde SCC y falta ejecutar los casos desde un runner confiable. No se declara convergencia ni E2E.

## 24.106 — Identidad semántica de fases: estado y reconciliación — 2026-12-28

La migración `phase_id/sequence_id` ya existe parcialmente en `phase_identity.py` y `governance_gate.py`, con backfill legacy, digests versionados y aislamiento de secuencias. Sus pruebas existentes cubren migración, readback, replay y concurrencia.

La implementación todavía no está aceptada: algunos métodos infieren identidad histórica cuando no se proporcionan los campos explícitos, y la tabla canónica de `phase_identity.py` no coincide con la matriz A1–A12 del expediente 75. El gate de decisión SCC aparece en A6 en el ledger, mientras el expediente 75 lo define en A5. Se debe corregir la matriz y sus consumidores antes de conectar la generación automática A6/A7.

No se crea un segundo ledger ni se reinterpreta un contrato histórico por coincidencia de ordinal. El ledger canónico sigue siendo la única secuencia A1–A12; los contratos históricos aportan evidencia mediante bindings explícitos.
