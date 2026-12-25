# SCC-CAYU

**SCC es la autoridad de gobierno. CAYU 0.28.0 es el único motor operativo. SCC-CAYU Cockpit es la interfaz unificada.**

Este repositorio contiene la línea de integración SCC-CAYU, la aplicación CAYU 0.28.0, contratos, despliegue, configuración y evidencia técnica. SCC y Cockpit pueden residir en sus repositorios correspondientes; su ausencia en este árbol no implica que no formen parte del sistema.

## Fuente única de continuidad

`00-SCC-CAYU-REFINAL.md` es el documento rector para arquitectura, decisiones, estado, evidencias y continuidad. Los demás documentos se consultan solo cuando contienen contratos, estándares o procedimientos técnicos especializados; no deben duplicar el historial.

## Lectura obligatoria

1. [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md) — documento rector vivo: arquitectura, organización, ciclo de vida, rutas, estado y plan.
2. [ARCHITECTURE.md](ARCHITECTURE.md) — arquitectura maestra y límites entre gobierno, ejecución, capacidades y evidencia.
3. [GOVERNANCE.md](GOVERNANCE.md) — reglas de autoridad, seguridad y evidencia.
4. [ROADMAP.md](ROADMAP.md) — evolución y calificación sin reconstruir capacidades ya integradas.
5. Sección 22 de [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md) — estándar normativo de diseño para las rutas A, B y C; once artefactos, estudios de prefactibilidad/factibilidad, revisión formal y línea base de ejecución.

## Responsabilidades

- **SCC:** gobierno, identidad, políticas, autorización, proyectos, decisiones, auditoría y aceptación.
- **CAYU 0.28.0:** único motor de tareas, sesiones, workers, agentes, herramientas, proveedores, ejecución y recuperación.
- **OpenCode:** capacidad subordinada de ingeniería.
- **IK_llama.cpp y otros proveedores:** capacidades de inferencia conectadas a CAYU.
- **SCC-CAYU Cockpit:** interfaz de supervisión y operación, sin autoridad propia.

## Ciclo de vida

El ciclo general tiene nueve etapas. Memory Manager, Copilot, Project Director, Agent Selector, Prompt Director y QCID son capacidades transversales integradas conforme a la matriz consolidada del propietario. No se deben reimplementar como motores paralelos.

## CAYU 0.28.0

CAYU 0.28.0 es la única versión operativa. Los cambios sobre la aplicación generada deben respetar las interfaces públicas de upstream y conservar evidencia de validación.

## Validación

Una prueba verde solo acredita lo que realmente ejercita. Distinguir:
- pruebas unitarias;
- contratos HTTP con servicios simulados;
- pruebas multiproceso;
- E2E correlacionado de autorización, despacho, worker y recibo;
- aceptación operativa/productiva.

No declarar inferencia local por una prueba HTTP simulada ni E2E completo por pruebas de identidad aisladas.

## Desarrollo local

Consultar los scripts y runbooks vigentes del repositorio antes de ejecutar bootstrap, validación o despliegue. No exponer el servidor de desarrollo a redes no confiables. Los secretos se inyectan por entorno y nunca se versionan.

## Política de cambios

No crear un segundo motor, task engine, scheduler, worker pool, model router, memory store, registry o dispatcher. Absorber cambios únicos y retirar duplicados solo después de comprobar dependencias y referencias. No fusionar PRs ni activar producción sin los controles de aceptación aplicables.
