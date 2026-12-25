"""Read-only Project Director monitoring projection over canonical SCC records.

This projection deliberately does not invent agent assignments or schedule dates.
Those become visible only when authoritative assignment and schedule records exist.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .errors import NotFoundError, ValidationError
from .models import OperationStatus, TaskStatus
from .planning import DependencyPlanner
from .project_director import ProjectDirectorStore
from .store import SQLiteStore
from .specialist_assignments import SpecialistAssignmentStore
from .project_schedule import ProjectScheduleStore
from .project_director_records import ProjectDirectorRecordStore


class ProjectMonitoringService:
    """Build a plan/task/operation/evidence snapshot without mutating authority."""

    def __init__(self, *, director: ProjectDirectorStore, store: SQLiteStore,
                 assignments: SpecialistAssignmentStore | None = None,
                 schedules: ProjectScheduleStore | None = None,
                 records: ProjectDirectorRecordStore | None = None):
        self.director = director
        self.store = store
        self.assignments = assignments
        self.schedules = schedules
        self.records = records

    def plan_snapshot(self, plan_id: str) -> dict[str, Any]:
        plan = self.director.get_plan_revision(plan_id)
        planned = self.director.get_plan_tasks(plan_id)
        tasks = {task.task_id: task for task in self.store.list_tasks(
            project_id=plan.project_id, limit=500
        )}
        if set(plan.ordered_task_ids) - tasks.keys():
            raise NotFoundError("Plan references tasks missing from the canonical SCC task store")

        items = []
        for planned_task in planned:
            task = tasks[planned_task.task_id]
            operations = self.store.list_operations(
                project_id=plan.project_id, task_id=task.task_id, limit=100
            )
            latest = operations[0] if operations else None
            observations = self.director.list_execution_observations(
                plan.project_id, task.task_id, limit=500
            )
            ready = not planned_task.depends_on
            dependency_states = [tasks[item].status.value for item in planned_task.depends_on]
            ready = all(state == TaskStatus.DONE.value for state in dependency_states)
            if task.status in {TaskStatus.DONE, TaskStatus.FAILED, TaskStatus.CANCELLED}:
                supervision = task.status.value
            elif task.status == TaskStatus.BLOCKED:
                supervision = "BLOCKED"
            elif latest and latest.status in {
                OperationStatus.RUNNING, OperationStatus.QUEUED,
                OperationStatus.WAITING_APPROVAL, OperationStatus.WAITING_INPUT,
            }:
                supervision = latest.status.value
            elif ready:
                supervision = "READY" if task.status in {
                    TaskStatus.BACKLOG, TaskStatus.READY, TaskStatus.ASSIGNED
                } else task.status.value
            else:
                supervision = "WAITING_DEPENDENCY"

            assignment = None
            if self.assignments is not None:
                try:
                    assignment = self.assignments.get_for_task(
                        plan.project_id, plan.plan_id, task.task_id
                    )
                except NotFoundError:
                    assignment = None

            items.append({
                "task_id": task.task_id,
                "title": task.title,
                "description": task.description,
                "task_status": task.status.value,
                "supervision_status": supervision,
                "priority": planned_task.priority,
                "depends_on": list(planned_task.depends_on),
                "dependency_states": dependency_states,
                "latest_operation": asdict(latest) if latest else None,
                "execution_observation_count": len(observations),
                "agent_assignment_status": "AUTHORIZED_ASSIGNED" if assignment else "UNASSIGNED",
                "agent_id": assignment.specialist_agent_id if assignment else None,
                "assignment_id": assignment.assignment_id if assignment else None,
                "authorization_id": assignment.authorization_id if assignment else None,
                "catalog_version": assignment.catalog_version if assignment else None,
                "prompt_manifest_id": assignment.prompt_manifest_id if assignment else None,
                "prompt_manifest_digest_sha256": assignment.prompt_manifest_digest_sha256 if assignment else None,
                "planned_start": None,
                "planned_finish": None,
                "actual_start": None,
                "actual_finish": None,
                "schedule_status": "SCHEDULED" if scheduled else "NOT_SCHEDULED",
                "verification_status": "NOT_ESTABLISHED",
            })

        return {
            "contract": "scc.project_director.monitoring_snapshot.v1",
            "project_id": plan.project_id,
            "objective_id": plan.objective_id,
            "plan_id": plan.plan_id,
            "plan_revision": plan.revision,
            "plan_status": plan.status,
            "published_at": plan.published_at,
            "items": items,
            "summary": {
                "task_count": len(items),
                "ready": sum(x["supervision_status"] == "READY" for x in items),
                "running": sum(x["supervision_status"] in {"RUNNING", "IN_PROGRESS"} for x in items),
                "blocked": sum(x["supervision_status"] == "BLOCKED" for x in items),
                "waiting_dependency": sum(x["supervision_status"] == "WAITING_DEPENDENCY" for x in items),
                "done": sum(x["supervision_status"] == "DONE" for x in items),
                "assigned_tasks": sum(
                    x["agent_assignment_status"] == "AUTHORIZED_ASSIGNED" for x in items
                ),
                "unassigned_tasks": sum(
                    x["agent_assignment_status"] == "UNASSIGNED" for x in items
                ),
                "scheduled_tasks": sum(x["schedule_status"] == "SCHEDULED" for x in items),\n                "risks": sum(x["record_type"] == "RISK" for x in records),\n                "recommendations": sum(x["record_type"] == "RECOMMENDATION" for x in records),\n                "architecture_decisions": sum(x["record_type"] == "ARCHITECTURE_DECISION" for x in records),\n                "integration_checkpoints": sum(x["record_type"] == "INTEGRATION_CHECKPOINT" for x in records),\n                "technical_debt_items": sum(x["record_type"] == "TECHNICAL_DEBT" for x in records),\n                "lessons": sum(x["record_type"] == "LESSON" for x in records),\n                "unscheduled_tasks": sum(x["schedule_status"] == "NOT_SCHEDULED" for x in items),
            },
            "limitations": [
                "Specialist assignments are visible only when the optional SCC assignment store is connected; absence is reported as UNASSIGNED.",
                "Actual start/finish timestamps remain unavailable until verified execution-time evidence is implemented; planned dates are read from the latest published schedule revision.",
                "Execution observations are evidence, not proof of agent identity or deliverable acceptance.",
                "This endpoint is read-only and does not dispatch, reassign, reschedule or advance lifecycle gates.",
            ],
        }
