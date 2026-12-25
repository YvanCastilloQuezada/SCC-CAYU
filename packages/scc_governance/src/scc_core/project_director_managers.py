"""Hardened Project Director portfolio and scenario services over canonical SCC data.

All managers reuse canonical SCC stores. Read models and simulations are non-authoritative;
record registration is append-only and never grants execution or acceptance authority.
"""
from __future__ import annotations

import math
from typing import Any

from .errors import ConflictError, ValidationError
from .project_director import ProjectDirectorStore
from .project_director_records import ProjectDirectorRecordStore
from .store import SQLiteStore


def _required_id(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} must be a non-empty string")
    return value.strip()


def _record_input(project_id: str, payload: dict[str, Any],
                  evidence_refs: tuple[str, ...], plan_id: str | None) -> tuple[str, dict[str, Any], tuple[str, ...], str | None]:
    project_id = _required_id(project_id, "project_id")
    if plan_id is not None:
        plan_id = _required_id(plan_id, "plan_id")
    if not isinstance(payload, dict) or not payload:
        raise ValidationError("payload must be a non-empty object")
    if not isinstance(evidence_refs, tuple):
        raise ValidationError("evidence_refs must be a tuple")
    if any(not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
        raise ValidationError("evidence_refs must contain non-empty strings")
    normalized_refs = tuple(ref.strip() for ref in evidence_refs)
    if len(set(normalized_refs)) != len(normalized_refs):
        raise ValidationError("evidence_refs must not contain duplicates")
    return project_id, payload, normalized_refs, plan_id


def _finite_number(value: Any, field: str, *, minimum: float = 0.0,
                   maximum: float | None = None, exclusive_minimum: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValidationError(f"{field} must be a finite number")
    if (value <= minimum if exclusive_minimum else value < minimum):
        raise ValidationError(f"{field} is below its allowed minimum")
    if maximum is not None and value > maximum:
        raise ValidationError(f"{field} exceeds its allowed maximum")
    return float(value)


class ProjectPortfolioManager:
    """Read-only, bounded portfolio view over the canonical SCC project registry."""

    def __init__(self, *, store: SQLiteStore, records: ProjectDirectorRecordStore):
        self.store = store
        self.records = records

    def overview(self, *, limit: int = 500, offset: int = 0) -> dict[str, Any]:
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValidationError("limit must be between 1 and 500")
        if type(offset) is not int or offset < 0:
            raise ValidationError("offset must be a non-negative integer")
        projects = self.store.list_projects(limit=limit + (1 if limit < 500 else 0), offset=offset)
        has_more = len(projects) > limit
        projects = projects[:limit]
        items = []
        for project in projects:
            tasks = self.store.list_tasks(project_id=project.project_id, limit=500, offset=0)
            task_count_truncated = len(tasks) == 500
            records = self.records.list_records(
                project_id=project.project_id, record_type="PORTFOLIO", limit=2
            )
            # Records are append-only versions; the first row is the newest snapshot.
            portfolio = records[0] if records else None
            payload = portfolio["payload"] if portfolio else {}
            if not isinstance(payload, dict):
                raise ValidationError("persisted portfolio metadata must be an object")
            dependency_ids = payload.get("dependency_project_ids", [])
            if not isinstance(dependency_ids, list) or any(
                not isinstance(value, str) or not value.strip() for value in dependency_ids
            ):
                raise ValidationError("portfolio dependency_project_ids must be non-empty IDs")
            if len(set(dependency_ids)) != len(dependency_ids):
                raise ValidationError("portfolio dependency_project_ids contains duplicates")
            if project.project_id in dependency_ids:
                raise ValidationError("portfolio project cannot depend on itself")
            priority = payload.get("priority")
            if priority is not None and (type(priority) is not int or not 0 <= priority <= 100):
                raise ValidationError("portfolio priority must be an integer from 0 to 100")
            risk_level = payload.get("risk_level")
            if risk_level is not None and (
                not isinstance(risk_level, str)
                or risk_level not in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
            ):
                raise ValidationError("portfolio risk_level is invalid")
            strategic_value = payload.get("strategic_value")
            if strategic_value is not None:
                strategic_value = _finite_number(
                    strategic_value, "strategic_value", minimum=0, maximum=5
                )
            items.append({
                "project_id": project.project_id, "name": project.name,
                "status": project.status, "priority": priority,
                "strategic_value": strategic_value, "risk_level": risk_level,
                "dependency_project_ids": dependency_ids,
                "task_count": len(tasks), "task_count_truncated": task_count_truncated,
                "open_task_count": sum(task.status.value not in {"DONE", "CANCELLED"} for task in tasks),
                "portfolio_metadata_status": "DECLARED" if portfolio else "NOT_DECLARED",
            })
        return {
            "contract": "scc.project_director.portfolio_overview.v1",
            "source": "canonical_scc_projects", "project_count": len(items),
            "projects": items, "offset": offset, "limit": limit,
            "truncated": has_more or (limit == 500 and len(projects) == 500),
            "read_only": True,
            "limitations": [
                "Portfolio metadata is optional and comes from SCC Project Director records.",
                "Task counts are capped at 500 per project and explicitly marked when capped.",
                "No budget, staffing availability or strategic value is inferred when not declared.",
            ],
        }


class ScenarioSimulator:
    """Deterministic what-if estimates using complete explicit task durations."""

    def __init__(self, *, director: ProjectDirectorStore):
        self.director = director

    def simulate(
        self, plan_id: str, *, task_durations_minutes: dict[str, int],
        cost_per_minute: float = 0.0, duration_multiplier: float = 1.0,
        risk_buffer_percent: float = 0.0,
    ) -> dict[str, Any]:
        plan_id = _required_id(plan_id, "plan_id")
        plan = self.director.get_plan_revision(plan_id)
        if plan.status != "PUBLISHED":
            raise ValidationError("scenario simulation requires a published plan revision")
        planned = self.director.get_plan_tasks(plan_id)
        task_ids = tuple(plan.ordered_task_ids)
        if not isinstance(task_durations_minutes, dict) or set(task_durations_minutes) != set(task_ids):
            raise ValidationError("task durations must cover exactly the plan task IDs")
        if len(task_ids) != len(set(task_ids)) or len(planned) != len(task_ids):
            raise ConflictError("persisted plan task identity is inconsistent")
        if any(type(value) is not int or value < 1 for value in task_durations_minutes.values()):
            raise ValidationError("task durations must be positive integers")
        cost_rate = _finite_number(cost_per_minute, "cost_per_minute")
        multiplier = _finite_number(
            duration_multiplier, "duration_multiplier", minimum=0, exclusive_minimum=True
        )
        buffer = _finite_number(risk_buffer_percent, "risk_buffer_percent", maximum=500)
        planned_ids = [item.task_id for item in planned]
        if set(planned_ids) != set(task_ids) or len(planned_ids) != len(set(planned_ids)):
            raise ConflictError("persisted plan task list does not match its ordered task IDs")
        finish: dict[str, float] = {}
        for item in planned:
            dependencies = tuple(item.depends_on)
            if len(dependencies) != len(set(dependencies)):
                raise ConflictError("persisted plan contains duplicate task dependencies")
            if set(dependencies) - set(task_ids):
                raise ConflictError("plan dependency references a task outside the plan")
            unresolved = [dependency for dependency in dependencies if dependency not in finish]
            if unresolved:
                raise ConflictError("plan tasks are not in valid topological dependency order")
            start = max((finish[dependency] for dependency in dependencies), default=0.0)
            finish[item.task_id] = start + task_durations_minutes[item.task_id] * multiplier
        base_duration = max(finish.values(), default=0.0)
        buffered_duration = base_duration * (1.0 + buffer / 100.0)
        total_effort = sum(task_durations_minutes.values()) * multiplier
        values = (base_duration, buffered_duration, total_effort, total_effort * cost_rate)
        if any(not math.isfinite(value) for value in values):
            raise ValidationError("scenario result exceeds finite numeric range")
        return {
            "contract": "scc.project_director.scenario_simulation.v1",
            "project_id": plan.project_id, "plan_id": plan_id,
            "plan_revision": plan.revision,
            "scenario": {"duration_multiplier": multiplier,
                         "risk_buffer_percent": buffer, "cost_per_minute": cost_rate},
            "estimate": {"critical_path_duration_minutes": round(base_duration, 2),
                         "buffered_duration_minutes": round(buffered_duration, 2),
                         "total_effort_minutes": round(total_effort, 2),
                         "estimated_cost": round(total_effort * cost_rate, 2)},
            "task_finish_offsets_minutes": {key: round(value, 2) for key, value in finish.items()},
            "assumptions": [
                "Durations are supplied estimates, not observed actuals.",
                "Tasks on the same dependency wave are assumed parallel.",
                "No resource contention, calendar, external dependency or quality probability is modeled.",
                "This simulation does not modify the plan, schedule, budget or execution state.",
            ],
            "read_only": True,
        }


class ArchitectureGovernanceIntegrationManager:
    """Validated append-only facade for architecture decisions and integration checkpoints."""

    def __init__(self, records: ProjectDirectorRecordStore):
        self.records = records

    def register_decision(self, *, project_id: str, payload: dict[str, Any],
                          evidence_refs: tuple[str, ...] = (), plan_id: str | None = None):
        project_id, payload, evidence_refs, plan_id = _record_input(
            project_id, payload, evidence_refs, plan_id
        )
        if not isinstance(payload.get("decision"), str) or not payload["decision"].strip():
            raise ValidationError("architecture decision requires a non-empty decision")
        if not isinstance(payload.get("title"), str) or not payload["title"].strip():
            raise ValidationError("architecture decision requires a non-empty title")
        return self.records.append(project_id=project_id, plan_id=plan_id,
            record_type="ARCHITECTURE_DECISION", payload=payload, evidence_refs=evidence_refs)

    def register_checkpoint(self, *, project_id: str, payload: dict[str, Any],
                            evidence_refs: tuple[str, ...] = (), plan_id: str | None = None):
        project_id, payload, evidence_refs, plan_id = _record_input(
            project_id, payload, evidence_refs, plan_id
        )
        refs = payload.get("component_refs")
        if not isinstance(refs, list) or not refs or any(
            not isinstance(ref, str) or not ref.strip() for ref in refs
        ) or len(set(refs)) != len(refs):
            raise ValidationError("integration checkpoint requires unique component_refs")
        evidence_status = payload.get("evidence_status")
        if not isinstance(evidence_status, str) or evidence_status not in {"MISSING", "PARTIAL", "VERIFIED"}:
            raise ValidationError("integration checkpoint evidence_status is invalid")
        return self.records.append(project_id=project_id, plan_id=plan_id,
            record_type="INTEGRATION_CHECKPOINT", payload=payload, evidence_refs=evidence_refs)


class TechnicalDebtManager:
    """Validated append-only debt intake and complete keyset priority projection."""

    def __init__(self, records: ProjectDirectorRecordStore):
        self.records = records

    def register(self, *, project_id: str, payload: dict[str, Any],
                 evidence_refs: tuple[str, ...] = (), plan_id: str | None = None):
        project_id, payload, evidence_refs, plan_id = _record_input(
            project_id, payload, evidence_refs, plan_id
        )
        if not isinstance(payload.get("title"), str) or not payload["title"].strip():
            raise ValidationError("technical debt requires a non-empty title")
        impact = payload.get("impact")
        remediation_cost = payload.get("remediation_cost")
        if type(impact) is not int or not 1 <= impact <= 5:
            raise ValidationError("technical debt impact must be an integer from 1 to 5")
        _finite_number(remediation_cost, "remediation_cost", minimum=0, exclusive_minimum=True)
        debt_status = payload.get("status", "OPEN")
        if not isinstance(debt_status, str) or debt_status not in {"OPEN", "IN_PROGRESS", "RESOLVED", "ACCEPTED"}:
            raise ValidationError("technical debt status is invalid")
        return self.records.append(project_id=project_id, plan_id=plan_id,
            record_type="TECHNICAL_DEBT", payload=payload, evidence_refs=evidence_refs)

    def list_open(self, *, project_id: str, plan_id: str | None = None):
        project_id = _required_id(project_id, "project_id")
        if plan_id is not None:
            plan_id = _required_id(plan_id, "plan_id")
        rows, cursor = [], None
        while True:
            kwargs = {"project_id": project_id, "plan_id": plan_id, "record_type": "TECHNICAL_DEBT", "limit": 500}
            if cursor:
                kwargs.update(after_created_at=cursor[0], after_record_id=cursor[1])
            page = self.records.list_records(**kwargs)
            rows.extend(row for row in page if row["status"] == "OPEN")
            if len(page) < 500:
                break
            cursor = (page[-1]["created_at"], page[-1]["record_id"])
        return tuple(rows)


class KnowledgeLessonManager:
    """Validated evidence-linked lessons; does not replace Memory Manager."""

    def __init__(self, records: ProjectDirectorRecordStore):
        self.records = records

    def register(self, *, project_id: str, payload: dict[str, Any],
                 evidence_refs: tuple[str, ...] = (), plan_id: str | None = None):
        project_id, payload, evidence_refs, plan_id = _record_input(
            project_id, payload, evidence_refs, plan_id
        )
        if not isinstance(payload.get("root_cause"), str) or not payload["root_cause"].strip():
            raise ValidationError("lesson requires a non-empty root_cause")
        if type(payload.get("reusable")) is not bool:
            raise ValidationError("lesson reusable must be an explicit boolean")
        if not evidence_refs:
            raise ValidationError("lesson requires evidence references")
        return self.records.append(project_id=project_id, plan_id=plan_id,
            record_type="LESSON", payload=payload, evidence_refs=evidence_refs)

    def reusable_lessons(self, *, project_id: str):
        project_id = _required_id(project_id, "project_id")
        reusable, cursor = [], None
        while True:
            kwargs = {"project_id": project_id, "record_type": "LESSON", "limit": 500}
            if cursor:
                kwargs.update(after_created_at=cursor[0], after_record_id=cursor[1])
            page = self.records.list_records(**kwargs)
            reusable.extend(row for row in page if row["payload"].get("reusable") is True)
            if len(page) < 500:
                break
            cursor = (page[-1]["created_at"], page[-1]["record_id"])
        return tuple(reusable)
