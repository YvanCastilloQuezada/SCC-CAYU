# SCC-CAYU

**Documento rector:** [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md) — edición 1.2.0. Leerlo antes de intervenir el repositorio.

**Arquitectura vigente:** SCC gobierna; CAYU 0.28.0 es el único motor operativo; OpenCode ejecuta trabajo técnico delimitado; SCC-CAYU Cockpit unifica la supervisión sin fusionar autoridades.

## Propósito

SCC-CAYU es la infraestructura gobernada para operar una fábrica profesional de software y evolucionar hacia productos verticales. No es un proyecto para reconstruir desde cero lo que ya existe. La prioridad es integrar las capacidades existentes, alinear contratos y documentación, verificar las conexiones reales y cerrar brechas demostradas.

## Decisiones no negociables

- SCC es la autoridad de gobierno, identidad, políticas, autorización, decisiones y aceptación.
- CAYU 0.28.0 es el único motor de tareas, sesiones, workers, workflows y ejecución.
- OpenCode es entorno técnico subordinado; no concede autorizaciones ni acepta su propio trabajo.
- Una operación consume una autorización SCC única, vinculada al Snapshot/digest exacto.
- CAYU 0.27.0 permanece en cuarentena y no vuelve a la línea activa.
- No crear motores, workers, dispatchers, registries, memorias, stores ni ciclos paralelos.
- No fusionar PRs ni habilitar producción sin autorización explícita.

## Marcos de trabajo integrados

- Ciclo general: nueve etapas, desde recepción y continuidad hasta replanificación.
- Ruta A: diez etapas para producto nuevo, iniciando obligatoriamente con estudios preliminares.
- Ruta B: siete etapas para intervenir software existente, con B1 de solo lectura y B6 validando todos los cambios de B5.
- AI Software Factory: 14 etapas y 12 gates, mapeados sobre el ciclo y la ruta aplicable; no constituyen un segundo workflow.

Las capacidades transversales Memory Manager, Copilot, Project Director, Agent Selector, Prompt Director y QCID se consideran integradas según la matriz consolidada del propietario. No se reabren como tareas de implementación.

## Estado de integración

El trabajo de integración gobernada está desarrollado en varias capas y ramas/PR. La existencia de código o pruebas unitarias no se confunde con aceptación E2E ni con disponibilidad productiva. El PR #32 contiene la línea de integración cross-process; la E2E completa debe demostrar ejecución del worker nativo, recibo durable, correlación y recuperación en procesos separados. El servicio SCC con runtime `_UnavailableRuntime` no es un runtime productivo.

## Inicio rápido

Los procedimientos de bootstrap, validación y operación de CAYU se describen en `scripts/`, `deploy/` y en la guía técnica de operación. Antes de ejecutar:
1. leer el documento 00;
2. comprobar rama, commit y estado local;
3. confirmar que se está usando CAYU 0.28.0;
4. configurar proveedor/modelo y secretos sin incluirlos en Git;
5. ejecutar los checks definidos y conservar resultados.

El scaffold neutral no realiza inferencia real. `cayu serve --dev` es solo para desarrollo local y no debe exponerse a la red.

## Documentos de primera lectura

- [Arquitectura](ARCHITECTURE.md)
- [Gobierno](GOVERNANCE.md)
- [Roadmap](ROADMAP.md)
- [Contrato de integración SCC–CAYU](docs/SCC-CAYU-INTEGRATION-CONTRACT.md) — documento de origen, subordinado y con notas de estado actual.
- [Ruta de aceptación E2E](docs/00-RUTA-COMPLETA-E2E-SCC-CAYU.md) — expediente técnico de verificación.
- [Mapeo de interfaces CAYU 0.28.0](docs/CAYU-0.28.0-SCC-INTERFACE-MAPPING.md) — inspección del upstream; no define por sí solo el estado de la integración desplegada.
- [Registro de componentes](docs/INSTALLATION-REGISTER-24-PRODUCTS.md).

## Estructura

- `cayu-app/`: aplicación generada con CAYU 0.28.0.
- `packages/`: contratos y componentes SCC/OPC asociados.
- `scripts/`, `deploy/`, `compose.yaml`: bootstrap y despliegue.
- `docs/`: expedientes técnicos especializados e históricos subordinados al documento 00.

La raíz contiene los documentos rectores y de primera lectura. La documentación técnica especializada puede organizarse por tema, pero no puede contradecir el documento 00.
