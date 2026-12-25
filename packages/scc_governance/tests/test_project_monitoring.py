from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scc_core.planning import PlannedTask
from scc_core.project_director import ProjectDirectorStore
from scc_core.project_monitoring import ProjectMonitoringService\nfrom scc_core.project_schedule import ProjectScheduleStore\nfrom scc_core.project_director_contracts import ScheduleEntry
from scc_core.store import SQLiteStore


class ProjectMonitoringTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "scc.sqlite3"
        self.store = SQLiteStore(self.database)
        self.project = self.store.create_project("Monitoring test")
        self.first = self.store.create_task(self.project.project_id, "Discovery")
        self.second = self.store.create_task(self.project.project_id, "Architecture")
        self.director = ProjectDirectorStore(self.database)
        objective = self.director.create_objective(self.project.project_id, "Plan project")
        draft = self.director.create_plan_revision(objective.objective_id, [
            PlannedTask(self.first.task_id, priority=90),
            PlannedTask(self.second.task_id, depends_on=(self.first.task_id,), priority=80),
        ])
        self.plan = self.director.publish_plan_revision(draft.plan_id)
        self.monitor = ProjectMonitoringService(director=self.director, store=self.store)

    def tearDown(self):
        self.temp.cleanup()

    def test_snapshot_reports_dependency_readiness_without_mutation(self):
        snapshot = self.monitor.plan_snapshot(self.plan.plan_id)
        self.assertEqual(snapshot["summary"]["task_count"], 2)
        self.assertEqual(snapshot["items"][0]["supervision_status"], "READY")
        self.assertEqual(snapshot["items"][1]["supervision_status"], "WAITING_DEPENDENCY")
        self.assertEqual(snapshot["items"][0]["agent_assignment_status"], "UNASSIGNED")
        self.assertEqual(snapshot["items"][0]["schedule_status"], "NOT_SCHEDULED")
        self.assertEqual(self.store.get_task(self.first.task_id).status.value, "BACKLOG")

    def test_snapshot_rejects_unknown_plan(self):
        from scc_core.errors import NotFoundError
        with self.assertRaises(NotFoundError):
            self.monitor.plan_snapshot("pln_missing")


if __name__ == "__main__":
    unittest.main()


    def test_snapshot_reads_published_schedule_without_inventing_actuals(self):
        schedules = ProjectScheduleStore(self.database)
        schedule = schedules.create_revision(
            project_id=self.project.project_id,
            plan_id=self.plan.plan_id,
            entries=(
                ScheduleEntry(
                    self.first.task_id, "2026-12-25T09:00:00-05:00",
                    "2026-12-25T10:00:00-05:00", 60, False, "America/Lima"
                ),
                ScheduleEntry(
                    self.second.task_id, "2026-12-25T10:00:00-05:00",
                    "2026-12-25T12:00:00-05:00", 120, False, "America/Lima"
                ),
            ),
        )
        schedules.publish(schedule.schedule_id)
        monitor = ProjectMonitoringService(
            director=self.director, store=self.store, schedules=schedules
        )
        snapshot = monitor.plan_snapshot(self.plan.plan_id)
        self.assertEqual(snapshot["schedule"]["schedule_id"], schedule.schedule_id)
        self.assertEqual(snapshot["summary"]["scheduled_tasks"], 2)
        self.assertEqual(snapshot["items"][0]["planned_start"], "2026-12-25T09:00:00-05:00")
        self.assertIsNone(snapshot["items"][0]["actual_start"])
        self.assertIsNone(snapshot["items"][0]["actual_finish"])
