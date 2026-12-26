"""Three coordinated Project Director engines composed over canonical SCC stores.

The engines are orchestration/read-model boundaries, not duplicate databases or
execution runtimes. Planning owns plan/schedule projections; supervision owns
monitoring projections; intelligence owns deterministic recommendations.
All mutations and operational execution remain behind existing SCC/CAYU flows.
"""
from __future__ import annotations

from typing import Any

from .errors import ConflictError

from .project_control_views import ProjectControlViewService
from .project_director import ProjectDirectorStore
from .project_director_records import ProjectDirectorRecordStore
from .project_director_managers import (
    ArchitectureGovernanceIntegrationManager, KnowledgeLessonManager,
    ProjectPortfolioManager, ScenarioSimulator, TechnicalDebtManager,
)
from .project_monitoring import ProjectMonitoringService
from .project_recommendations import ProjectRecommendationEngine
from .project_schedule import ProjectScheduleStore
from .specialist_assignments import SpecialistAssignmentStore
from .store import SQLiteStore


class PlanningSchedulingEngine:
    """Read-only planning/scheduling composition over versioned SCC plans."""

    def __init__(self, *, director: ProjectDirectorStore,
                 schedules: ProjectScheduleStore,
                 views: ProjectControlViewService):
        self.director, self.schedules, self.views = director, schedules, views

    def inspect(self, plan_id: str) -> dict[str, Any]:
        plan = self.director.get_plan_revision(plan_id)
        planned = self.director.get_plan_tasks(plan_id)
        schedule = self.schedules.latest_published(plan.project_id, plan_id)
        network = self.views.dependency_network(plan_id)
        return {
            "engine": "PLANNING_SCHEDULING",
            "project_id": plan.project_id, "objective_id": plan.objective_id,
            "plan_id": plan.plan_id, "plan_revision": plan.revision,
            "plan_status": plan.status,
            "task_count": len(planned),
            "ordered_task_ids": list(plan.ordered_task_ids),
            "execution_waves": [list(wave) for wave in plan.waves],
            "dependency_count": plan.dependency_count,
            "schedule": ({
                "schedule_id": schedule.schedule_id,
                "revision": schedule.revision, "status": schedule.status,
                "entries": [
                    {"task_id": entry.task_id,
                     "planned_start_at": entry.planned_start_at,
                     "planned_finish_at": entry.planned_finish_at,
                     "planned_duration_minutes": entry.planned_duration_minutes}
                    for entry in schedule.entries
                ],
            } if schedule else None),
            "dependency_network": network,
            "read_only": True,
            "limitations": [
                "This engine inspects existing plan/schedule revisions; it does not create or publish them.",
                "Durations and dates are planning inputs, not authenticated execution actuals.",
            ],
        }


class SupervisionControlEngine:
    """Read-only execution/control projection over canonical SCC and CAYU evidence."""

    def __init__(self, *, monitoring: ProjectMonitoringService,
                 views: ProjectControlViewService):
        self.monitoring, self.views = monitoring, views

    def inspect(self, plan_id: str) -> dict[str, Any]:
        snapshot = self.monitoring.plan_snapshot(plan_id)
        board = self.views.kanban(plan_id)
        return {
            "engine": "SUPERVISION_CONTROL",
            "project_id": snapshot["project_id"], "plan_id": plan_id,
            "plan_revision": snapshot["plan_revision"],
            "snapshot": snapshot, "kanban": board,
            "read_only": True,
            "limitations": [
                "Task state and operations are SCC records; CAYU observations are not executor identity proof.",
                "Actual start/finish remain unavailable without authenticated execution-time evidence.",
                "This engine cannot accept deliverables, reassign specialists, dispatch work or advance gates.",
            ],
        }


class IntelligenceOptimizationEngine:
    """Read-only deterministic intelligence over recommendations and resource views."""

    def __init__(self, *, recommendations: ProjectRecommendationEngine,
                 views: ProjectControlViewService):
        self.recommendations, self.views = recommendations, views

    def inspect(self, plan_id: str, *, token_warning_threshold: int = 100_000) -> dict[str, Any]:
        analysis = self.recommendations.analyze(
            plan_id, token_warning_threshold=token_warning_threshold
        )
        resources = self.views.resource_capacity(analysis["project_id"], plan_id)
        risks = self.views.risk_register(analysis["project_id"], plan_id)
        return {
            "engine": "INTELLIGENCE_OPTIMIZATION",
            "project_id": analysis["project_id"], "plan_id": plan_id,
            "plan_revision": analysis["plan_revision"],
            "analysis": analysis, "resource_capacity": resources,
            "risk_register": risks,
            "read_only": True,
            "limitations": [
                "Recommendations are heuristic proposals requiring specialist/QCID review and SCC authorization.",
                "No model, resource allocation, plan, assignment, task or lifecycle gate is changed.",
            ],
        }


class ProjectDirectorEngines:
    """Single composition root exposing the three engines on canonical SCC data."""

    def __init__(self, database: str, store: SQLiteStore | None = None):
        self.store = store or SQLiteStore(database)
        self.director = ProjectDirectorStore(database)
        self.schedules = ProjectScheduleStore(database)
        self.records = ProjectDirectorRecordStore(database)
        self.assignments = SpecialistAssignmentStore(database)
        self.views = ProjectControlViewService(
            database, director=self.director, store=self.store,
            schedules=self.schedules, records=self.records,
        )
        self.monitoring = ProjectMonitoringService(
            director=self.director, store=self.store,
            assignments=self.assignments, schedules=self.schedules,
            records=self.records,
        )
        self.recommendations = ProjectRecommendationEngine(
            director=self.director, store=self.store,
            assignments=self.assignments, schedules=self.schedules,
            records=self.records,
        )
        self.portfolio = ProjectPortfolioManager(store=self.store, records=self.records)
        self.architecture_governance = ArchitectureGovernanceIntegrationManager(self.records)
        self.technical_debt = TechnicalDebtManager(self.records)
        self.knowledge_lessons = KnowledgeLessonManager(self.records)
        self.scenario_simulator = ScenarioSimulator(director=self.director)
        self.planning = PlanningSchedulingEngine(
            director=self.director, schedules=self.schedules, views=self.views
        )
        self.supervision = SupervisionControlEngine(
            monitoring=self.monitoring, views=self.views
        )
        self.intelligence = IntelligenceOptimizationEngine(
            recommendations=self.recommendations, views=self.views
        )

    def inspect_plan(self, plan_id: str, *, token_warning_threshold: int = 100_000) -> dict[str, Any]:
        plan = self.director.get_plan_revision(plan_id)
        plan_digest = self.director.plan_revision_digest(plan_id)
        result = {
            "contract": "scc.project_director.three_engines.v1",
            "project_id": plan.project_id, "plan_id": plan_id,
            "plan_revision": plan.revision,
            "plan_revision_digest_sha256": plan_digest,
            "engines": {
                "planning_scheduling": self.planning.inspect(plan_id),
                "supervision_control": self.supervision.inspect(plan_id),
                "intelligence_optimization": self.intelligence.inspect(
                    plan_id, token_warning_threshold=token_warning_threshold
                ),
            },
            "authority": {
                "governance": "SCC",
                "operational_runtime": "CAYU 0.28.0",
                "specialist_selection": "Agent Director/Selector",
                "quality_verification": "QCID",
            },
            "read_only": True,
        }
        # Draft revisions may still be edited. Re-read the canonical digest
        # after all three projections and fail closed if the plan changed mid-read.
        final_digest = self.director.plan_revision_digest(plan_id)
        if final_digest != plan_digest:
            raise ConflictError(
                "Plan revision changed while the three Project Director engines were reading it"
            )
        for engine_result in result["engines"].values():
            engine_result["plan_revision_digest_sha256"] = plan_digest
        result["consistency"] = {
            "plan_digest_verified_before_and_after": True,
            "plan_revision_digest_sha256": plan_digest,
        }
        return result
