"""Basic Project Director portfolio and scenario services over canonical SCC data.

These are read-only projections/simulations. They do not create a second project
catalog, modify plans, allocate resources, or grant execution authority.
"""
from __future__ import annotations

from typing import Any

from .errors import ValidationError
from .project_director import ProjectDirectorStore
from .project_director_records import ProjectDirectorRecordStore
from .store import SQLiteStore


class ProjectPortfolioManager:
    """Read-only portfolio view over the canonical SCC project registry."""

    def __init__(self, *, store: SQLiteStore, records: ProjectDirectorRecordStore):
        self.store = store
        self.records = records

    def overview(self, *, limit: int = 500) -> dict[str, Any]:
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValidationError("limit must be between 1 and 500")
        projects = self.store.list_projects(limit=limit, offset=0)
        items = []
        for project in projects:
            tasks = self.store.list_tasks(project_id=project.project_id, limit=500, offset=0)
            records = self.records.list_records(
                project_id=project.project_id, record_type="PORTFOLIO", limit=10
            )
            portfolio = records[0] if records else None
            payload = portfolio["payload"] if portfolio else {}
            items.append({
                "project_id": project.project_id,
                "name": project.name,
                "status": project.status,
                "priority": payload.get("priority"),
                "strategic_value": payload.get("strategic_value"),
                "risk_level": payload.get("risk_level"),
                "dependency_project_ids": payload.get("dependency_project_ids", []),
                "task_count": len(tasks),
                "task_count_truncated": len(tasks) == 500,
                "open_task_count": sum(task.status.value not in {"DONE", "CANCELLED"} for task in tasks),
                "portfolio_metadata_status": "DECLARED" if portfolio else "NOT_DECLARED",
            })
        return {
            "contract": "scc.project_director.portfolio_overview.v1",
            "source": "canonical_scc_projects",
            "project_count": len(items),
            "projects": items,
            "truncated": len(projects) == limit,
            "read_only": True,
            "limitations": [
                "Portfolio metadata is optional and comes from SCC Project Director records.",
                "The view is limited to the first requested page of at most 500 projects.",
                "No budget, staffing availability or strategic value is inferred when not declared.",
            ],
        }


class ScenarioSimulator:
    """Deterministic what-if estimates using explicit task durations and cost rates."""

    def __init__(self, *, director: ProjectDirectorStore):
        self.director = director

    def simulate(
        self, plan_id: str, *, task_durations_minutes: dict[str, int],
        cost_per_minute: float = 0.0, duration_multiplier: float = 1.0,
        risk_buffer_percent: float = 0.0,
    ) -> dict[str, Any]:
        plan = self.director.get_plan_revision(plan_id)
        planned = self.director.get_plan_tasks(plan_id)
        task_ids = set(plan.ordered_task_ids)
        if not isinstance(task_durations_minutes, dict) or set(task_durations_minutes) != task_ids:
            raise ValidationError("task durations must cover exactly the plan task IDs")
        if any(type(value) is not int or value < 1 for value in task_durations_minutes.values()):
            raise ValidationError("task durations must be positive integers")
        if not isinstance(cost_per_minute, (int, float)) or isinstance(cost_per_minute, bool) or cost_per_minute < 0:
            raise ValidationError("cost_per_minute must be non-negative")
        if not isinstance(duration_multiplier, (int, float)) or isinstance(duration_multiplier, bool) or duration_multiplier <= 0:
            raise ValidationError("duration_multiplier must be positive")
        if not isinstance(risk_buffer_percent, (int, float)) or isinstance(risk_buffer_percent, bool) or not 0 <= risk_buffer_percent <= 500:
            raise ValidationError("risk_buffer_percent must be between 0 and 500")

        finish: dict[str, float] = {}
        for item in planned:
            if set(item.depends_on) - task_ids:
                raise ValidationError("plan dependency references a task outside the plan")
            start = max((finish[dependency] for dependency in item.depends_on), default=0.0)
            finish[item.task_id] = start + task_durations_minutes[item.task_id] * float(duration_multiplier)
        base_duration = max(finish.values(), default=0.0)
        buffered_duration = base_duration * (1.0 + float(risk_buffer_percent) / 100.0)
        total_effort = sum(task_durations_minutes.values()) * float(duration_multiplier)
        return {
            "contract": "scc.project_director.scenario_simulation.v1",
            "project_id": plan.project_id,
            "plan_id": plan_id,
            "plan_revision": plan.revision,
            "scenario": {
                "duration_multiplier": float(duration_multiplier),
                "risk_buffer_percent": float(risk_buffer_percent),
                "cost_per_minute": float(cost_per_minute),
            },
            "estimate": {
                "critical_path_duration_minutes": round(base_duration, 2),
                "buffered_duration_minutes": round(buffered_duration, 2),
                "total_effort_minutes": round(total_effort, 2),
                "estimated_cost": round(total_effort * float(cost_per_minute), 2),
            },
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
    """Basic registry/query facade for architecture decisions and integration checkpoints."""

    def __init__(self, records: ProjectDirectorRecordStore):
        self.records = records

    def register_decision(self, *, project_id: str, payload: dict[str, Any],
                          evidence_refs: tuple[str, ...] = (), plan_id: str | None = None):
        return self.records.append(
            project_id=project_id, plan_id=plan_id, record_type="ARCHITECTURE_DECISION",
            payload=payload, evidence_refs=evidence_refs,
        )

    def register_checkpoint(self, *, project_id: str, payload: dict[str, Any],
                            evidence_refs: tuple[str, ...] = (), plan_id: str | None = None):
        return self.records.append(
            project_id=project_id, plan_id=plan_id, record_type="INTEGRATION_CHECKPOINT",
            payload=payload, evidence_refs=evidence_refs,
        )


class TechnicalDebtManager:
    """Basic append-only technical debt intake and priority projection."""

    def __init__(self, records: ProjectDirectorRecordStore):
        self.records = records

    def register(self, *, project_id: str, payload: dict[str, Any],
                 evidence_refs: tuple[str, ...] = (), plan_id: str | None = None):
        return self.records.append(
            project_id=project_id, plan_id=plan_id, record_type="TECHNICAL_DEBT",
            payload=payload, evidence_refs=evidence_refs,
        )

    def list_open(self, *, project_id: str, plan_id: str | None = None):
        rows = []
        created_at = record_id = None
        while True:
            page = self.records.list_records(
                project_id=project_id, plan_id=plan_id, record_type="TECHNICAL_DEBT",
                limit=500, after_created_at=created_at, after_record_id=record_id,
            )
            rows.extend(row for row in page if row["status"] == "OPEN")
            if len(page) < 500:
                break
            created_at, record_id = page[-1]["created_at"], page[-1]["record_id"]
        return tuple(rows)


class KnowledgeLessonManager:
    """Basic project lesson registry; reusable lessons remain evidence-linked records."""

    def __init__(self, records: ProjectDirectorRecordStore):
        self.records = records

    def register(self, *, project_id: str, payload: dict[str, Any],
                 evidence_refs: tuple[str, ...] = (), plan_id: str | None = None):
        return self.records.append(
            project_id=project_id, plan_id=plan_id, record_type="LESSON",
            payload=payload, evidence_refs=evidence_refs,
        )

    def reusable_lessons(self, *, project_id: str):
        reusable = []
        created_at = record_id = None
        while True:
            page = self.records.list_records(
                project_id=project_id, record_type="LESSON", limit=500,
                after_created_at=created_at, after_record_id=record_id,
            )
            reusable.extend(row for row in page if row["payload"].get("reusable") is True)
            if len(page) < 500:
                break
            created_at, record_id = page[-1]["created_at"], page[-1]["record_id"]
        return tuple(reusable)
