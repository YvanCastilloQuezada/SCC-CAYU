"""Read-only Project Director monitoring over canonical SCC records."""
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .errors import NotFoundError
from .models import OperationStatus, TaskStatus
from .project_director import ProjectDirectorStore
from .project_director_records import ProjectDirectorRecordStore
from .project_schedule import ProjectScheduleStore
from .specialist_assignments import SpecialistAssignmentStore
from .store import SQLiteStore


class ProjectMonitoringService:
    """Read-only plan/task/assignment/schedule/record projection."""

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

    def plan_snapshot(self, plan_id: str) -> dict[str, Any]:
        plan = self.director.get_plan_revision(plan_id)
        planned = self.director.get_plan_tasks(plan_id)
        # Resolve exact plan task IDs; project-wide pagination must not omit tasks.
        tasks = {}
        for task_id in plan.ordered_task_ids:
            task = self.store.get_task(task_id)
            if task.project_id != plan.project_id:
                raise NotFoundError("Plan task is outside the canonical SCC project scope")
            tasks[task_id] = task

        schedule = (
            self.schedules.latest_published(plan.project_id, plan.plan_id)
            if self.schedules else None
        )
        schedule_by_task = {
            entry.task_id: entry for entry in schedule.entries
        } if schedule else {}
        records_list = []
        if self.records:
            cursor_created_at = cursor_record_id = None
            while True:
                page = self.records.list_records(
                    project_id=plan.project_id, plan_id=plan.plan_id,
                    limit=500, after_created_at=cursor_created_at,
                    after_record_id=cursor_record_id,
                )
                records_list.extend(page)
                if len(page) < 500:
                    break
                cursor_created_at = page[-1]["created_at"]
                cursor_record_id = page[-1]["record_id"]
        records = tuple(records_list)
        items = []
        for planned_task in planned:
            task = tasks[planned_task.task_id]
            operations = self.store.list_operations(
                project_id=plan.project_id, task_id=task.task_id, limit=100
            )
            latest = operations[0] if operations else None
            observation_count = 0
            cursor_projected_at = cursor_session_id = None
            cursor_sequence = cursor_runtime_execution_id = None
            while True:
                observation_page = self.director.list_execution_observations(
                    plan.project_id, task.task_id, limit=500,
                    after_projected_at=cursor_projected_at,
                    after_session_id=cursor_session_id,
                    after_sequence=cursor_sequence,
                    after_runtime_execution_id=cursor_runtime_execution_id,
                )
                observation_count += len(observation_page)
                if len(observation_page) < 500:
                    break
                last_observation = observation_page[-1]
                cursor_projected_at = last_observation["projected_at"]
                cursor_session_id = last_observation["session_id"]
                cursor_sequence = last_observation["sequence"]
                cursor_runtime_execution_id = last_observation["runtime_execution_id"]
            dependency_states = [
                tasks[item].status.value for item in planned_task.depends_on
            ]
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
                    pass
            scheduled = schedule_by_task.get(task.task_id)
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
                "execution_observation_count": observation_count,
                "agent_assignment_status": "AUTHORIZED_ASSIGNED" if assignment else "UNASSIGNED",
                "agent_id": assignment.specialist_agent_id if assignment else None,
                "assignment_id": assignment.assignment_id if assignment else None,
                "authorization_id": assignment.authorization_id if assignment else None,
                "catalog_version": assignment.catalog_version if assignment else None,
                "prompt_manifest_id": assignment.prompt_manifest_id if assignment else None,
                "prompt_manifest_digest_sha256": (
                    assignment.prompt_manifest_digest_sha256 if assignment else None
                ),
                "planned_start": scheduled.planned_start_at if scheduled else None,
                "planned_finish": scheduled.planned_finish_at if scheduled else None,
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
            "plan_revision_digest_sha256": self.director.plan_revision_digest(plan_id),
            "plan_status": plan.status,
            "published_at": plan.published_at,
            "schedule": ({
                "schedule_id": schedule.schedule_id,
                "revision": schedule.revision,
                "status": schedule.status,
                "published_at": schedule.published_at,
            } if schedule else None),
            "items": items,
            "director_records": list(records),
            "evidence_completeness": {
                "director_records_complete": True,
                "execution_observations_complete": True,
                "record_count": len(records),
                "observation_count": sum(item["execution_observation_count"] for item in items),
                "pagination": "ALL_PAGES_READ",
            },
            "summary": {
                "task_count": len(items),
                "ready": sum(x["supervision_status"] == "READY" for x in items),
                "running": sum(
                    x["supervision_status"] in {"RUNNING", "IN_PROGRESS"} for x in items
                ),
                "blocked": sum(x["supervision_status"] == "BLOCKED" for x in items),
                "waiting_dependency": sum(
                    x["supervision_status"] == "WAITING_DEPENDENCY" for x in items
                ),
                "done": sum(x["supervision_status"] == "DONE" for x in items),
                "assigned_tasks": sum(
                    x["agent_assignment_status"] == "AUTHORIZED_ASSIGNED" for x in items
                ),
                "unassigned_tasks": sum(
                    x["agent_assignment_status"] == "UNASSIGNED" for x in items
                ),
                "scheduled_tasks": sum(
                    x["schedule_status"] == "SCHEDULED" for x in items
                ),
                "unscheduled_tasks": sum(
                    x["schedule_status"] == "NOT_SCHEDULED" for x in items
                ),
                "risks": sum(x["record_type"] == "RISK" for x in records),
                "recommendations": sum(
                    x["record_type"] == "RECOMMENDATION" for x in records
                ),
                "architecture_decisions": sum(
                    x["record_type"] == "ARCHITECTURE_DECISION" for x in records
                ),
                "integration_checkpoints": sum(
                    x["record_type"] == "INTEGRATION_CHECKPOINT" for x in records
                ),
                "technical_debt_items": sum(
                    x["record_type"] == "TECHNICAL_DEBT" for x in records
                ),
                "lessons": sum(x["record_type"] == "LESSON" for x in records),
            },
            "limitations": [
                "Actual start/finish timestamps remain unavailable until authenticated execution-time evidence is implemented.",
                "Execution observations are evidence, not proof of agent identity or deliverable acceptance.",
                "This endpoint is read-only and does not dispatch, reassign, reschedule or advance lifecycle gates.",
            ],
        }
