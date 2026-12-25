"""Basic deterministic Project Director recommendation engine.

The engine detects planning/control signals from canonical SCC data and emits
proposals with evidence and confidence. It does not mutate plans, assignments,
task states, approvals, or CAYU execution.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Any

from .errors import NotFoundError
from .models import TaskStatus
from .project_director import ProjectDirectorStore
from .project_director_records import ProjectDirectorRecordStore
from .project_schedule import ProjectScheduleStore
from .specialist_assignments import SpecialistAssignmentStore
from .store import SQLiteStore


_STOP = {
    "the", "and", "for", "with", "from", "into", "task", "work", "project",
    "de", "la", "el", "los", "las", "para", "con", "del", "una", "uno",
    "por", "que", "y", "en", "al", "se", "un",
}


def _tokens(value: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9]{3,}", value.lower()) if word not in _STOP}


def _similarity(left: str, right: str) -> float:
    a, b = _tokens(left), _tokens(right)
    return len(a & b) / len(a | b) if a and b else 0.0


class ProjectRecommendationEngine:
    """Read-only, explainable rules over one published or draft plan revision."""

    def __init__(
        self, *, director: ProjectDirectorStore, store: SQLiteStore,
        assignments: SpecialistAssignmentStore | None = None,
        schedules: ProjectScheduleStore | None = None,
        records: ProjectDirectorRecordStore | None = None,
    ):
        self.director = director
        self.store = store
        self.assignments = assignments
        self.schedules = schedules
        self.records = records

    def record_decision_outcome(
        self, *, plan_id: str, recommendation_id: str, decision_id: str,
        outcome: str, observed_outcome: str, evidence_refs: tuple[str, ...],
    ) -> dict[str, Any]:
        """Persist an SCC decision outcome in the canonical recommendation ledger."""
        if self.records is None:
            raise ValueError("decision outcome persistence requires ProjectDirectorRecordStore")
        plan = self.director.get_plan_revision(plan_id)
        prefix = f"rec:{plan_id}:"
        if not isinstance(recommendation_id, str) or not recommendation_id.startswith(prefix) or not recommendation_id[len(prefix):]:
            raise ValueError("recommendation_id does not belong to the supplied plan")
        if not isinstance(decision_id, str) or not decision_id.strip():
            raise ValueError("decision_id must be a non-empty string")
        if not isinstance(outcome, str) or outcome not in {"APPROVED", "REJECTED"}:
            raise ValueError("outcome must be APPROVED or REJECTED")
        if not isinstance(observed_outcome, str) or not observed_outcome.strip():
            raise ValueError("observed_outcome must be a non-empty result description")
        if not isinstance(evidence_refs, tuple) or not evidence_refs:
            raise ValueError("post-decision outcome requires evidence references")
        known_recommendations = self.analyze(plan_id)["recommendations"]
        if not any(item["recommendation_id"] == recommendation_id for item in known_recommendations):
            raise ValueError("recommendation_id is not present in the current plan analysis")
        existing = []
        cursor_created_at = cursor_record_id = None
        while True:
            page = self.records.list_records(
                project_id=plan.project_id, plan_id=plan_id,
                record_type="RECOMMENDATION", limit=500,
                after_created_at=cursor_created_at, after_record_id=cursor_record_id,
            )
            existing.extend(page)
            if len(page) < 500:
                break
            cursor_created_at, cursor_record_id = page[-1]["created_at"], page[-1]["record_id"]
        if any(item.get("payload", {}).get("recommendation_id") == recommendation_id for item in existing):
            raise ValueError("recommendation already has a recorded decision outcome")
        # Record lifecycle status is distinct from the SCC decision vocabulary.
        record_status = "ACCEPTED" if outcome == "APPROVED" else "RESOLVED"
        return self.records.append(
            project_id=plan.project_id, plan_id=plan_id, record_type="RECOMMENDATION",
            status=record_status,
            payload={"recommendation_id": recommendation_id, "decision_id": decision_id,
                     "decision_outcome": outcome,
                     "problem": "Decision outcome for Project Director recommendation",
                     "proposed_action": "SCC decision recorded; outcome observed and evidenced",
                     "confidence": 1.0, "observed_outcome": observed_outcome.strip()},
            evidence_refs=evidence_refs,
        )

    def analyze(self, plan_id: str, *, token_warning_threshold: int = 100_000) -> dict[str, Any]:
        if type(token_warning_threshold) is not int or token_warning_threshold < 1:
            raise ValueError("token_warning_threshold must be a positive integer")
        plan = self.director.get_plan_revision(plan_id)
        planned = self.director.get_plan_tasks(plan_id)
        # Resolve the exact task set from the immutable plan instead of a capped
        # project-wide page. A valid plan may contain more than 500 project tasks.
        tasks = {}
        for task_id in plan.ordered_task_ids:
            task = self.store.get_task(task_id)
            if task.project_id != plan.project_id:
                raise NotFoundError("plan task is outside the canonical SCC project scope")
            tasks[task_id] = task
        successors: dict[str, list[str]] = defaultdict(list)
        for item in planned:
            for dependency in item.depends_on:
                successors[dependency].append(item.task_id)
        assignments = (
            self.assignments.list_for_plan(plan.project_id, plan_id)
            if self.assignments else ()
        )
        assignment_by_task = {item.task_id: item for item in assignments}
        schedule = self.schedules.latest_published(plan.project_id, plan_id) if self.schedules else None
        schedule_by_task = {entry.task_id: entry for entry in schedule.entries} if schedule else {}
        records_list = []
        if self.records:
            cursor_created_at = cursor_record_id = None
            while True:
                page = self.records.list_records(
                    project_id=plan.project_id, plan_id=plan_id,
                    limit=500, after_created_at=cursor_created_at,
                    after_record_id=cursor_record_id,
                )
                records_list.extend(page)
                if len(page) < 500:
                    break
                cursor_created_at = page[-1]["created_at"]
                cursor_record_id = page[-1]["record_id"]
        records = tuple(records_list)
        recommendations: list[dict[str, Any]] = []
        decisions_by_recommendation: dict[str, dict[str, Any]] = {}
        for record in records:
            payload = record.get("payload", {})
            recommendation_id = payload.get("recommendation_id") if isinstance(payload, dict) else None
            if record.get("record_type") == "RECOMMENDATION" and isinstance(recommendation_id, str):
                decisions_by_recommendation[recommendation_id] = record

        def add(code: str, severity: str, title: str, problem: str, action: str,
                evidence: list[str], confidence: float, assumptions: list[str] | None = None,
                *, impact: dict[str, Any] | None = None,
                alternatives: list[dict[str, Any]] | None = None,
                comparison_basis: str | None = None):
            refs = list(dict.fromkeys(str(ref) for ref in evidence if isinstance(ref, str) and ref.strip()))
            if not refs:
                raise ValueError(f"recommendation {code} requires traceable evidence")
            alternatives = alternatives or [
                {"option_id": "A1", "description": action, "is_recommended": True,
                 "time_impact_minutes": None, "cost_impact": None,
                 "quality_impact": "PENDING_VALIDATION", "risk_level": severity},
                {"option_id": "A2", "description": "Mantener la situación actual y aceptar el impacto detectado.",
                 "is_recommended": False, "time_impact_minutes": None, "cost_impact": None,
                 "quality_impact": "NO_IMPROVEMENT_ASSUMED", "risk_level": severity}
            ]
            recommendation_id = f"rec:{plan_id}:{code}"
            decision_record = decisions_by_recommendation.get(recommendation_id)
            post_decision = {"status": "AWAITING_SCC_DECISION", "decision_id": None,
                             "observed_outcome": None, "evidence_refs": []}
            if decision_record:
                decision_payload = decision_record.get("payload", {})
                post_decision = {"status": decision_record.get("status"),
                                 "decision_id": decision_payload.get("decision_id"),
                                 "observed_outcome": decision_payload.get("observed_outcome"),
                                 "evidence_refs": decision_record.get("evidence_refs", [])}
            recommendations.append({
                "recommendation_id": recommendation_id,
                "code": code, "severity": severity, "title": title,
                "problem_detected": problem,
                "evidence": {"references": refs, "verification_status": "SOURCE_REFERENCED",
                             "limitations": ["La referencia identifica la fuente; no implica verificación QCID automática."]},
                "project_impact": impact or {
                    "schedule": "POTENTIAL", "cost": "NOT_QUANTIFIED",
                    "quality": "REQUIRES_ASSESSMENT", "risk": severity,
                },
                "alternatives": alternatives,
                "comparison": {
                    "dimensions": ["time", "cost", "quality", "risk"],
                    "basis": comparison_basis or "No hay estimaciones comparables verificadas en las fuentes actuales.",
                    "quantified": False,
                },
                "primary_recommendation": action,
                "proposed_action": action,
                "confidence": round(max(0.0, min(1.0, confidence)), 2),
                "assumptions": assumptions or [],
                "authorization": {"required": True, "authority": "SCC",
                                  "status": "PENDING", "authorization_id": None},
                "post_decision_result": {"status": "AWAITING_SCC_DECISION",
                                         "decision_id": None, "observed_outcome": None,
                                         "evidence_refs": []},
                "evidence_refs": refs,
                "requires_scc_authorization": True,
                "status": "PROPOSED",
            })

        # 1. Bottlenecks: one predecessor gates six or more downstream tasks.
        for task_id, downstream in successors.items():
            if len(downstream) >= 6:
                add("DEPENDENCY_BOTTLENECK", "HIGH",
                    "Reducir el cuello de botella de dependencias",
                    f"La tarea {task_id} bloquea {len(downstream)} tareas posteriores.",
                    "Dividir el entregable bloqueante, identificar resultados parciales "
                    "y evaluar dependencias que puedan desacoplarse sin romper criterios de aceptación.",
                    [f"task:{task_id}"] + [f"task:{item}" for item in sorted(downstream)],
                    0.96)

        # 2. Independent work that could be parallelized.
        independent = [
            item.task_id for item in planned
            if not item.depends_on and not successors.get(item.task_id)
            and tasks[item.task_id].status not in {TaskStatus.DONE, TaskStatus.CANCELLED}
        ]
        if len(independent) >= 2:
            add("INDEPENDENT_TASKS", "MEDIUM",
                "Evaluar ejecución paralela de tareas independientes",
                f"Se detectaron {len(independent)} tareas sin dependencias entrantes ni salientes.",
                "Revisar capacidad y especialistas; agruparlas en una ola paralela cuando "
                "no compartan recursos exclusivos ni criterios de integración incompatibles.",
                [f"task:{item}" for item in sorted(independent)], 0.88,
                ["La independencia se deriva del grafo de dependencias declarado; "
                 "no prueba ausencia de conflictos de recursos o integración."])

        # 3. Specialist saturation from authorized assignments and active task state.
        by_agent: dict[str, list[str]] = defaultdict(list)
        for assignment in assignments:
            task = tasks.get(assignment.task_id)
            if task and task.status in {
                TaskStatus.ASSIGNED, TaskStatus.IN_PROGRESS, TaskStatus.BLOCKED,
                TaskStatus.WAITING_APPROVAL, TaskStatus.WAITING_INPUT,
            }:
                by_agent[assignment.specialist_agent_id].append(assignment.task_id)
        for agent_id, task_ids in by_agent.items():
            if len(task_ids) >= 3:
                add("SPECIALIST_SATURATION", "HIGH",
                    "Revisar saturación del especialista",
                    f"{agent_id} tiene {len(task_ids)} tareas activas o bloqueadas asignadas.",
                    "Revisar carga, prioridad y fechas; proponer redistribución a otro especialista "
                    "competente mediante Agent Director y nueva autorización SCC.",
                    [f"assignment:{assignment_by_task[item].assignment_id}" for item in task_ids],
                    0.9, ["La carga se aproxima por número de tareas; no hay telemetría "
                          "de horas disponibles ni esfuerzo restante."])

        # 4. Equivalent work, conservative lexical similarity.
        task_ids = list(plan.ordered_task_ids)
        for index, first_id in enumerate(task_ids):
            first = tasks[first_id]
            first_text = f"{first.title} {first.description}"
            for second_id in task_ids[index + 1:]:
                second = tasks[second_id]
                score = _similarity(first_text, f"{second.title} {second.description}")
                if score >= 0.78:
                    add("POSSIBLE_DUPLICATE_WORK", "MEDIUM",
                        "Verificar posible trabajo equivalente",
                        f"Las tareas {first_id} y {second_id} presentan similitud textual {score:.2f}.",
                        "Comparar alcance, entregables y criterios de aceptación; consolidar o "
                        "diferenciar explícitamente antes de asignar más trabajo.",
                        [f"task:{first_id}", f"task:{second_id}"], min(0.9, score),
                        ["La similitud textual es una señal, no una prueba de duplicidad funcional."])

        # 5. Tests scheduled at the end of the project.
        test_tasks = [
            item.task_id for item in planned
            if re.search(r"\b(test|testing|qa|quality assurance|prueba|pruebas|validaci[oó]n)\b",
                         f"{tasks[item.task_id].title} {tasks[item.task_id].description}", re.I)
        ]
        implementation_tasks = [
            item.task_id for item in planned
            if re.search(r"\b(implement|development|develop|build|integraci[oó]n|desarrollo)\b",
                         f"{tasks[item.task_id].title} {tasks[item.task_id].description}", re.I)
        ]
        if test_tasks and implementation_tasks and schedule_by_task:
            latest_impl = max((schedule_by_task[x].planned_finish_at for x in implementation_tasks
                               if x in schedule_by_task), default=None)
            earliest_test = min((schedule_by_task[x].planned_start_at for x in test_tasks
                                 if x in schedule_by_task), default=None)
            if latest_impl and earliest_test and earliest_test >= latest_impl:
                add("TESTING_AT_PROJECT_END", "HIGH",
                    "Adelantar pruebas y verificación continua",
                    "Las pruebas programadas comienzan después de finalizar la implementación.",
                    "Introducir pruebas unitarias, integración y validación por incremento; "
                    "mantener una etapa final de regresión, no concentrar toda la verificación al cierre.",
                    [f"task:{x}" for x in test_tasks + implementation_tasks], 0.9)

        # 6. Excessive token consumption, only when usage is explicitly present in event payloads.
        token_total = 0
        token_evidence: list[str] = []
        token_observable = False
        for task_id in plan.ordered_task_ids:
            cursor_projected_at = cursor_session_id = None
            cursor_sequence = cursor_runtime_execution_id = None
            while True:
                event_page = self.director.list_execution_observations(
                    plan.project_id, task_id, limit=500,
                    after_projected_at=cursor_projected_at,
                    after_session_id=cursor_session_id,
                    after_sequence=cursor_sequence,
                    after_runtime_execution_id=cursor_runtime_execution_id,
                )
                for event in event_page:
                    envelope = event.get("event", event) if isinstance(event, dict) else {}
                    payload = envelope.get("payload", envelope) if isinstance(envelope, dict) else {}
                    usage = payload.get("usage", {}) if isinstance(payload, dict) else {}
                    value = payload.get("total_tokens", payload.get("tokens"))
                    if value is None and isinstance(usage, dict):
                        value = usage.get("total_tokens")
                    if type(value) is int and value >= 0:
                        token_observable = True
                        token_total += value
                        token_evidence.append(str(event.get("event_id", event.get("id", "cayu-event"))))
                if len(event_page) < 500:
                    break
                last_event = event_page[-1]
                cursor_projected_at = last_event["projected_at"]
                cursor_session_id = last_event["session_id"]
                cursor_sequence = last_event["sequence"]
                cursor_runtime_execution_id = last_event["runtime_execution_id"]
        if token_observable and token_total > token_warning_threshold:
            add("TOKEN_CONSUMPTION_HIGH", "HIGH",
                "Optimizar consumo de tokens",
                f"El consumo observado suma {token_total} tokens, por encima del umbral {token_warning_threshold}.",
                "Analizar prompts repetidos, contexto redundante, tamaño de salida y selección de modelo; "
                "aplicar límites por tarea y reutilización de contexto validado.",
                token_evidence[:50], 0.95)

        # 7. Completed deliverables without traceable evidence.
        evidence_tasks = {
            str(record.get("payload", {}).get("task_id"))
            for record in records
            if isinstance(record.get("payload"), dict)
            and record.get("evidence_refs")
            and record["payload"].get("task_id")
        }
        for task_id in plan.ordered_task_ids:
            task = tasks[task_id]
            if task.status not in {TaskStatus.DONE, TaskStatus.IN_REVIEW}:
                continue
            observations = self.director.list_execution_observations(plan.project_id, task_id, limit=500)
            artifact_observations = []
            for observation in observations:
                envelope = observation.get("event", observation)
                payload = envelope.get("payload", envelope) if isinstance(envelope, dict) else {}
                if isinstance(payload, dict) and any(
                    payload.get(key) for key in ("artifact_id", "artifact_ref", "evidence_ref", "evidence_refs", "sha256")
                ):
                    artifact_observations.append(observation)
            if not artifact_observations and task_id not in evidence_tasks:
                add("DELIVERABLE_WITHOUT_EVIDENCE", "HIGH",
                    "Exigir evidencia para entregables",
                    f"La tarea completada {task_id} no tiene observaciones CAYU ni referencias de evidencia registradas en el plan.",
                    "Solicitar artefacto verificable, digest, pruebas y referencia de evidencia; "
                    "mantener la aceptación bajo decisión SCC/QCID.",
                    [f"task:{task_id}"], 0.94,
                    ["La ausencia de registros en las fuentes consultadas no demuestra que no exista evidencia fuera de SCC."])

        # 8. Uncertain external dependencies.
        external_pattern = re.compile(
            r"\b(external|third.party|vendor|provider|supplier|api externa|servicio externo|proveedor|tercero|dependencia externa)\b",
            re.I,
        )
        risks = [item for item in records if item.get("record_type") == "RISK"]
        for item in planned:
            task = tasks[item.task_id]
            text = f"{task.title} {task.description}"
            if external_pattern.search(text) and not any(
                item["record_type"] == "RISK" and
                any(word in str(item["payload"]).lower() for word in ("external", "vendor", "proveedor", "tercero"))
                for item in risks
            ):
                add("EXTERNAL_DEPENDENCY_UNCERTAIN", "MEDIUM",
                    "Validar dependencia externa",
                    f"La tarea {item.task_id} menciona una dependencia externa sin riesgo correlacionado.",
                    "Confirmar responsable externo, disponibilidad, SLA, fecha comprometida, alternativa "
                    "y plan de contingencia; registrar el riesgo y evidencia de confirmación.",
                    [f"task:{item.task_id}"], 0.76,
                    ["La detección depende de términos explícitos en título y descripción."])

        # 9. Integration management: checkpoints with missing tests/evidence or acceptance.
        checkpoints = [item for item in records if item.get("record_type") == "INTEGRATION_CHECKPOINT"]
        for checkpoint in checkpoints:
            payload = checkpoint.get("payload", {})
            required_tests = payload.get("required_test_refs", [])
            evidence_refs = checkpoint.get("evidence_refs", [])
            evidence_status = payload.get("evidence_status", "MISSING")
            accepted = payload.get("accepted_by_scc") is True or checkpoint.get("status") == "ACCEPTED"
            if not accepted and (not required_tests or not evidence_refs or evidence_status != "VERIFIED"):
                add("INTEGRATION_EVIDENCE_GAP", "HIGH",
                    "Cerrar brecha de evidencia de integración",
                    f"El checkpoint {checkpoint['record_id']} no tiene pruebas/evidencia verificadas y aceptación SCC completas.",
                    "Completar pruebas contractuales y E2E aplicables, adjuntar evidencias trazables y solicitar verificación QCID y decisión SCC.",
                    [f"checkpoint:{checkpoint['record_id']}"] + [str(x) for x in required_tests],
                    0.93, ["La aceptación se reconoce solo cuando el registro declara aceptación SCC explícita."])

        # 10. Technical debt: prioritize persisted open items; do not create a second debt ledger.
        debt_items = [item for item in records if item.get("record_type") == "TECHNICAL_DEBT"
                      and item.get("status") == "OPEN"]
        debt_ranked = []
        for debt in debt_items:
            payload = debt.get("payload", {})
            impact, cost = payload.get("impact"), payload.get("remediation_cost")
            score = (impact * 100 // cost) if type(impact) is int and 1 <= impact <= 5 and type(cost) is int and cost > 0 else None
            debt_ranked.append((score, debt))
        debt_ranked.sort(key=lambda pair: (pair[0] is None, -(pair[0] or 0), pair[1]["record_id"]))
        if debt_ranked:
            unscored = sum(score is None for score, _ in debt_ranked)
            add("TECHNICAL_DEBT_PRIORITIZATION", "MEDIUM",
                "Priorizar deuda técnica por impacto y costo",
                f"Hay {len(debt_ranked)} elementos de deuda abiertos; {unscored} carecen de datos válidos para puntuación.",
                "Ordenar remediación por impacto/costo, dependencias y riesgo; completar estimaciones faltantes y vincular cada cierre con evidencia QCID.",
                [f"debt:{item['record_id']}" for _, item in debt_ranked[:30]],
                0.9 if not unscored else 0.72)

        # 11. Resource optimization: flag explicit capacity pressure, without guessing GPU availability.
        resource_demands = [item for item in records if item.get("record_type") == "RESOURCE_DEMAND"]
        resource_capacities = [item for item in records if item.get("record_type") == "RESOURCE_CAPACITY"]
        capacity_by_resource = {}
        for item in resource_capacities:
            resource_id = item.get("payload", {}).get("resource_id")
            if isinstance(resource_id, str) and resource_id and resource_id not in capacity_by_resource:
                capacity_by_resource[resource_id] = item
        overloaded = []
        for item in resource_demands:
            payload = item.get("payload", {})
            resource_id = payload.get("resource_id")
            capacity_record = capacity_by_resource.get(resource_id)
            amount = payload.get("units")
            available = capacity_record.get("payload", {}).get("available_units") if capacity_record else None
            demand_unit = payload.get("unit_name")
            capacity_unit = capacity_record.get("payload", {}).get("unit_name") if capacity_record else None
            units_compatible = (
                isinstance(demand_unit, str) and demand_unit.strip()
                and isinstance(capacity_unit, str) and capacity_unit.strip()
                and demand_unit.strip() == capacity_unit.strip()
            )
            if (units_compatible
                and isinstance(amount, (int, float)) and not isinstance(amount, bool)
                and isinstance(available, (int, float)) and not isinstance(available, bool)
                and amount > available):
                overloaded.append((item, capacity_record))
        if overloaded:
            add("RESOURCE_CAPACITY_PRESSURE", "HIGH",
                "Optimizar asignación de recursos",
                f"Se detectaron {len(overloaded)} demandas individuales superiores a la capacidad declarada.",
                "Revisar ventanas concurrentes, unidades y alternativas de ejecución; reducir concurrencia o reprogramar mediante una nueva revisión aprobada por SCC.",
                [f"resource-demand:{item['record_id']}" for item, _ in overloaded]
                + [f"resource-capacity:{cap['record_id']}" for _, cap in overloaded],
                0.88, ["La detección compara demandas individuales; el cálculo concurrente detallado está en ProjectControlViewService."])

        # 12. Model optimization: only use explicit model/token/latency/GPU telemetry.
        model_metrics: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
        model_event_refs: dict[str, list[str]] = defaultdict(list)
        for task_id in plan.ordered_task_ids:
            cursor_projected_at = cursor_session_id = None
            cursor_sequence = cursor_runtime_execution_id = None
            while True:
                event_page = self.director.list_execution_observations(
                    plan.project_id, task_id, limit=500,
                    after_projected_at=cursor_projected_at,
                    after_session_id=cursor_session_id,
                    after_sequence=cursor_sequence,
                    after_runtime_execution_id=cursor_runtime_execution_id,
                )
                for event in event_page:
                    envelope = event.get("event", event)
                    payload = envelope.get("payload", envelope) if isinstance(envelope, dict) else {}
                    if not isinstance(payload, dict):
                        continue
                    model_id = payload.get("model_id") or payload.get("model")
                    if not isinstance(model_id, str) or not model_id.strip():
                        continue
                    usage = payload.get("usage", {}) if isinstance(payload.get("usage"), dict) else {}
                    metrics = model_metrics[model_id]
                    for key in ("total_tokens", "prompt_tokens", "completion_tokens", "latency_ms", "gpu_memory_mb"):
                        value = payload.get(key, usage.get(key))
                        if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0:
                            if key == "gpu_memory_mb":
                                metrics[key] = max(metrics[key], float(value))
                            else:
                                metrics[key] += float(value)
                    model_event_refs[model_id].append(str(event.get("event_id", "cayu-event")))
                if len(event_page) < 500:
                    break
                last_event = event_page[-1]
                cursor_projected_at = last_event["projected_at"]
                cursor_session_id = last_event["session_id"]
                cursor_sequence = last_event["sequence"]
                cursor_runtime_execution_id = last_event["runtime_execution_id"]
        if model_metrics:
            summary = "; ".join(
                f"{model}: {int(values.get('total_tokens', values.get('prompt_tokens', 0) + values.get('completion_tokens', 0)))} tokens"
                for model, values in sorted(model_metrics.items())
            )
            add("MODEL_RESOURCE_OPTIMIZATION", "MEDIUM",
                "Evaluar eficiencia de modelos y recursos",
                f"Se dispone de telemetría explícita para {len(model_metrics)} modelos ({summary}).",
                "Comparar calidad verificada por tarea, latencia, tokens y memoria GPU; proponer modelo/contexto alternativo solo con benchmark equivalente y evidencia de calidad.",
                [ref for refs in model_event_refs.values() for ref in refs][:50],
                0.8, ["No se recomienda sustituir modelos sin benchmark de calidad, compatibilidad y coste."])

        # 13. Performance learning: surface persisted lessons and repeated root causes.
        lessons = [item for item in records if item.get("record_type") == "LESSON"]
        root_causes = Counter(
            str(item.get("payload", {}).get("root_cause", "")).strip().lower()
            for item in lessons if str(item.get("payload", {}).get("root_cause", "")).strip()
        )
        repeated_causes = {cause: count for cause, count in root_causes.items() if count >= 2}
        if lessons:
            add("PERFORMANCE_LEARNING", "LOW",
                "Incorporar lecciones al siguiente ciclo",
                f"Hay {len(lessons)} lecciones registradas; {len(repeated_causes)} causas raíz aparecen más de una vez.",
                "Reutilizar lecciones marcadas como reutilizables en planificación y Prompt Director; convertir causas recurrentes en acciones preventivas, criterios QCID o riesgos explícitos.",
                [f"lesson:{item['record_id']}" for item in lessons[:30]],
                0.85, ["El aprendizaje se basa en lecciones registradas; no implica entrenamiento automático de modelos."])

        recommendations.sort(key=lambda item: (
            {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}.get(item["severity"], 4),
            item["code"], item["recommendation_id"],
        ))
        return {
            "contract": "scc.project_director.recommendations.v1",
            "project_id": plan.project_id, "plan_id": plan_id,
            "plan_revision": plan.revision,
            "analysis_mode": "DETERMINISTIC_HEURISTICS",
            "recommendation_count": len(recommendations),
            "recommendations": recommendations,
            "coverage": {
                "independent_tasks": True, "dependency_bottlenecks": True,
                "specialist_saturation": self.assignments is not None,
                "equivalent_work": True, "testing_timing": bool(schedule_by_task),
                "token_consumption": token_observable,
                "deliverable_evidence": True, "external_dependencies": True,
                "integration_management": bool(checkpoints),
                "technical_debt_management": bool(debt_items),
                "model_optimization": bool(model_metrics),
                "resource_optimization": bool(resource_demands or resource_capacities),
                "performance_learning": bool(lessons),
            },
            "limitations": [
                "Recommendations are proposals, not decisions or execution instructions.",
                "Specialist load is approximated by active assignment count, not measured effort.",
                "Equivalent work and external dependencies are keyword/heuristic signals requiring specialist review.",
                "Token/model analysis is omitted when explicit usage telemetry is unavailable.",
                "GPU memory is aggregated as peak observed memory, not summed across events.",
                "Resource pressure recommendations compare only matching declared units.",
                "Model optimization requires comparable quality benchmarks; no model is switched automatically.",
                "Performance learning surfaces recorded lessons; it does not fine-tune models.",
                "No task, assignment, schedule, lifecycle gate or authorization is changed.",
            ],
        }
