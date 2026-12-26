# Gobierno SCC-CAYU

**Documento normativo principal:** [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md), edición 1.6.0.

## Principios

1. **SCC gobierna; CAYU 0.28.0 ejecuta.** No duplicar capacidades runtime nativas.
2. **Una autorización por operación.** El despacho consume la decisión ya aprobada para el Snapshot y digest exactos; no genera otra autorización independiente.
3. **Identidad autenticada.** La identidad del worker se deriva de credenciales verificadas; nunca se confía en un identificador aportado por el body.
4. **Mínimo privilegio.** Cada principal, agente, herramienta y componente recibe solo los permisos y recursos necesarios.
5. **Evidencia sobre afirmaciones.** Distinguir implementación, pruebas unitarias, integración, E2E, operación y producción.
6. **Fallo cerrado.** Identidad, autorización, alcance, digest, lease o fencing inválidos bloquean el efecto gobernado.
7. **Idempotencia y recuperación.** Reintentos y acknowledgements perdidos se reconcilian; no generan una segunda operación.
8. **Separación de presupuestos.** Presupuesto de ejecución y presupuesto financiero de proyecto son dominios distintos.
9. **Aceptación independiente.** QCID y el verificador no certifican su propio trabajo; se registra cualquier excepción.
10. **Evidencia durable y correlacionada.** Conservar referencias a Snapshot, digest, autorización, intent, ejecutor, tarea, ejecución, recibo y artefactos.
11. **Autonomía con límites.** CAYU mantiene su ciclo operativo; SCC conserva decisiones aunque CAYU no esté disponible.
12. **Sin reimplementación paralela.** No crear task engine, worker, registry, memory store, dispatcher o workflow alternativo.

## Ingreso, evaluación y decisiones separadas

1. Copilot recibe la solicitud; SCC registra el expediente sin aprobarlo.
2. Memory Manager recupera contexto y procedencia.
3. Project Director coordina clasificación preliminar, Discovery, prefactibilidad y factibilidad.
4. SCC adopta una decisión explícita de inversión/intervención antes de la definición formal.
5. La autorización de ejecución es posterior y se vincula al Snapshot/digest exactos.

El registro administrativo no equivale a aprobación. La decisión de inversión no equivale a autorización de ejecución. La terminación de una tarea CAYU no equivale a aceptación. Los criterios están en el documento rector, sección 7.

## Autoridad y rutas

SCC controla decisiones de negocio, políticas, aprobación y aceptación. El ciclo de nueve etapas es el marco general; Ruta A gobierna productos nuevos y Ruta B intervenciones sobre activos existentes. AI Software Factory aplica sus 14 etapas y 12 gates dentro de esas rutas.

Las capacidades Memory Manager, Copilot, Project Director, Agent Selector, Prompt Director y QCID se consideran integradas conforme a la matriz consolidada del propietario. Se verifica su comportamiento mediante pruebas concretas; no se reabren como iniciativas pendientes.

## Cambios y efectos externos

Ningún PR se fusiona ni se habilita producción por inferencia del asistente. Los efectos externos requieren autorización SCC correspondiente. Las decisiones, evidencias y aceptación deben quedar registradas y ser recuperables.
