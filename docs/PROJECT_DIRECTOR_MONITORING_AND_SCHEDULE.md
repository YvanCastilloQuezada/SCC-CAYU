# Supervisión y cronograma del Project Director

Fecha: 2026-12-25  
Estado: primera proyección de supervisión de solo lectura añadida; asignaciones de especialistas y fechas de cronograma siguen sin modelo autoritativo.

## Responsabilidad

Project Director dirige el proyecto, descompone objetivos en tareas, ordena dependencias, supervisa el estado y propone replanificaciones. No ejecuta especialistas ni sustituye la autoridad SCC. Agent Director/Selector propone especialistas; Prompt Director prepara encargos; CAYU ejecuta tareas autorizadas; QCID verifica evidencia y calidad; SCC conserva los gates.

## Base existente reutilizada

- `ProjectDirectorStore`: objetivos y revisiones inmutables de planes.
- `DependencyPlanner`: validación de DAG y cálculo de olas de ejecución.
- `SQLiteStore`: estado canónico de tareas y operaciones.
- `cayu_event_projection`: observaciones CAYU correlacionadas por proyecto y tarea.

## Nuevo contrato

Módulo: `packages/scc_governance/src/scc_core/project_monitoring.py`

`ProjectMonitoringService.plan_snapshot(plan_id)` compone una vista de solo lectura con:
- plan/revisión y tareas en orden persistido;
- dependencias y estado actual de cada dependencia;
- estado de tarea y última operación SCC;
- cantidad de observaciones CAYU proyectadas;
- estado de supervisión derivado sin mutar tareas ni planes.

Estados de supervisión: estado terminal de tarea, BLOCKED, estado de operación en curso/espera, READY o WAITING_DEPENDENCY.

## Límites deliberados

La auditoría del esquema actual confirmó que `plan_tasks` solo enlaza plan, task y prioridad. No persiste `agent_id`, versión de especialista, manifiesto/Prompt Director, fechas planificadas ni fechas reales. Por tanto:
- `agent_assignment_status=UNMODELED` se devuelve explícitamente;
- `schedule_status=NOT_SCHEDULED` se devuelve explícitamente;
- no se inventan fechas, duración ni identidad de agente a partir de operaciones;
- las observaciones CAYU no prueban por sí solas quién ejecutó la tarea ni que el entregable haya sido aceptado;
- no se despacha, reasigna, reprograma ni avanza ningún gate.

El Copilot project-bound expone el contrato de solo lectura `scc.project_plan_monitoring`; valida que el plan pertenezca al proyecto de la sesión. Esta proyección es una base verificable para el cockpit, no un Gantt completo. La siguiente evolución requiere contratos SCC gobernados para asignación exacta de especialista/versión/digest y programación con zona horaria, hitos y revisiones; luego deberá enlazarse con autorización y despacho existentes.

## Pruebas añadidas

`packages/scc_governance/tests/test_project_monitoring.py`

- disponibilidad por dependencias;
- estado no mutante;
- exposición explícita de asignación no modelada y cronograma no programado;
- rechazo de plan inexistente.
- exposición al Copilot con ámbito de proyecto y rechazo de un plan de otro proyecto (`test_qcid_copilot_integration.py`).

Comando:
```bash
cd packages/scc_governance
python -m pytest -q tests/test_project_monitoring.py tests/test_scc_project_director.py
```

Las pruebas están añadidas, no ejecutadas en este cambio. No se declara PASS, E2E, CI, Actions ni despliegue.
