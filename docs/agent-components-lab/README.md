# AGENT-COMPONENTS-LAB

**Repositorio de gobierno documental:** [SCC-CAYU](https://github.com/YvanCastilloQuezada/SCC-CAYU)  
**Directorio canónico local:** `/home/arki/AGENT-COMPONENTS-LAB/`  
**Inventario base:** 23 productos distintos identificados; el registro histórico conserva un producto 24 pendiente de identificar.

## Propósito

Centralizar el inventario, la localización, la evaluación técnica y la evidencia de componentes externos que podrían aportar capacidades al ecosistema. Este laboratorio no es un segundo runtime ni concede autoridad operativa a los productos inventariados.

## Arquitectura de autoridad

- **SCC:** gobierno, identidad, políticas, autorizaciones y auditoría.
- **CAYU 0.28.0:** motor operativo, agentes, tareas, sesiones, workers, memoria y ejecución.
- **OpenCode:** mecanismos técnicos de extensión cuando sean necesarios.
- **AGENT-COMPONENTS-LAB:** registro, procedencia, entornos aislados, evaluación y evidencia de componentes externos.

## Estado inicial

El registro histórico documenta instalaciones y avances, pero no demuestra que los 23 productos estén todos operativos ni integrados. El inventario detallado conserva esa distinción. La ubicación local se considera confirmada únicamente cuando existe una ruta concreta respaldada por el registro o por un escaneo ejecutado en el equipo.

## Agente de ingeniería de prompts

El laboratorio incorpora `agents/prompt-engineering-agent/` como agente especializado para generar y mantener prompts de evaluación individuales. Hay 23 prompts iniciales en estado `DRAFT`: cada uno exige validar identidad y procedencia antes de concluir capacidades. El agente diseña prompts; no evalúa ni autoriza integración. No está registrado como agente de producción en CAYU.

## Pipeline de tres agentes

El laboratorio separa tres responsabilidades para evitar autoevaluación: `prompt-engineering-agent` diseña prompts; `component-evaluation-agent` realiza la inspección y produce los ocho artefactos; `evaluation-evidence-reviewer` audita de forma independiente las afirmaciones y evidencias. La cola inicial contiene 23 componentes, pero permanece bloqueada hasta confirmar identidad y procedencia local. El modo predeterminado es inspección estática de solo lectura. Las pruebas funcionales requieren autorización independiente. Una revisión aprobada no equivale a aprobación de integración.

Perfiles: `agents/prompt-engineering-agent/`, `agents/component-evaluation-agent/`, `agents/evaluation-evidence-reviewer/`.

## Pipeline de tres agentes

El laboratorio separa tres responsabilidades para evitar autoevaluación: `prompt-engineering-agent` diseña prompts; `component-evaluation-agent` realiza la inspección y produce los ocho artefactos; `evaluation-evidence-reviewer` audita de forma independiente las afirmaciones y evidencias. La cola inicial contiene 23 componentes, pero permanece bloqueada hasta confirmar identidad y procedencia local. El modo predeterminado es inspección estática de solo lectura. Las pruebas funcionales requieren autorización independiente. Una revisión aprobada no equivale a aprobación de integración.

Perfiles: `agents/prompt-engineering-agent/`, `agents/component-evaluation-agent/`, `agents/evaluation-evidence-reviewer/`.

## Documentos

- [Inventario maestro](INVENTORY.md)
- [Manifiesto estructurado](inventory.json)
- [Metodología y estados de evidencia](METHODOLOGY.md)
- [Prompt maestro de evaluación](MASTER-EVALUATION-PROMPT.md)
- [Descubrimiento local](LOCAL-DISCOVERY.md)

## Reglas de seguridad y conservación

1. No mover, borrar, reinstalar ni sobrescribir componentes durante el inventario.
2. No duplicar repositorios si ya existe una copia canónica.
3. Registrar URL remota, commit, rama, estado de cambios y ruta local cuando puedan verificarse.
4. No ejecutar servicios, agentes, scripts de instalación ni pruebas funcionales durante la fase de descubrimiento estático.
5. No almacenar tokens, claves, credenciales, archivos `.env` ni secretos en Git.
6. La instalación, operación, integración y validación son estados diferentes.
7. No incorporar un producto a SCC o CAYU por el mero hecho de estar instalado.
8. Todo producto externo debe ser subordinado a los contratos y permisos gobernados por SCC.

## Procedencia

La línea base procede de `docs/INSTALLATION-REGISTER-24-PRODUCTS.md` en la raíz documental del repositorio SCC-CAYU, con fecha de corte 2026-12-21. Este espacio organiza y amplía el registro; no reemplaza los logs locales ni afirma haber escaneado el equipo.
