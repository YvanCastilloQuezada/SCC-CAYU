from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scc_core.errors import ConflictError, ValidationError
from scc_core.models import new_id
from scc_core.planning import PlannedTask
from scc_core.project_director import ProjectDirectorStore
from scc_core.project_schedule import ProjectScheduleStore
from scc_core.project_director_contracts import ScheduleEntry
from scc_core.store import SQLiteStore


class ProjectScheduleStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "scc.sqlite3"
        self.store = SQLiteStore(self.db)
        self.project = self.store.create_project("Schedule test")
        self.task = self.store.create_task(self.project.project_id, "Implement")
        self.director = ProjectDirectorStore(self.db)
        objective = self.director.create_objective(self.project.project_id, "Deliver")
        draft = self.director.create_plan_revision(
            objective.objective_id, [PlannedTask(self.task.task_id)]
        )
        self.plan = self.director.publish_plan_revision(draft.plan_id)
        self.schedules = ProjectScheduleStore(self.db)
        self.entry = ScheduleEntry(
            self.task.task_id, "2026-12-25T09:00:00-05:00",
            "2026-12-25T11:00:00-05:00", 120, False, "America/Lima"
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_create_publish_and_read_latest_schedule(self):
        draft = self.schedules.create_revision(
            project_id=self.project.project_id, plan_id=self.plan.plan_id,
            entries=[self.entry],
        )
        self.assertEqual(draft.status, "DRAFT")
        published = self.schedules.publish(draft.schedule_id)
        self.assertEqual(published.status, "PUBLISHED")
        latest = self.schedules.latest_published(self.project.project_id, self.plan.plan_id)
        self.assertEqual(latest.schedule_id, draft.schedule_id)
        self.assertEqual(latest.entries[0].planned_start_at, self.entry.planned_start_at)

    def test_schedule_rejects_wrong_project_or_task(self):
        with self.assertRaises(ValidationError):
            self.schedules.create_revision(
                project_id="prj-wrong", plan_id=self.plan.plan_id, entries=[self.entry]
            )
        other = ScheduleEntry(
            "tsk-not-in-plan", self.entry.planned_start_at,
            self.entry.planned_finish_at, 120
        )
        with self.assertRaises(ValidationError):
            self.schedules.create_revision(
                project_id=self.project.project_id, plan_id=self.plan.plan_id,
                entries=[other]
            )

    def test_schedule_revision_is_append_only_and_replanning_links_revision(self):
        first = self.schedules.create_revision(
            project_id=self.project.project_id, plan_id=self.plan.plan_id,
            entries=[self.entry],
        )
        self.schedules.publish(first.schedule_id)
        second = self.schedules.create_revision(
            project_id=self.project.project_id, plan_id=self.plan.plan_id,
            entries=[self.entry], supersedes_schedule_id=first.schedule_id,
        )
        self.assertEqual(second.revision, 2)
        self.assertEqual(second.supersedes_schedule_id, first.schedule_id)
        with self.schedules._connect() as conn:
            with self.assertRaises(Exception):
                conn.execute(
                    "UPDATE project_schedule_revisions SET status='SUPERSEDED' WHERE schedule_id=?",
                    (first.schedule_id,),
                )

    def test_schedule_rejects_timezone_free_timestamps(self):
        invalid = ScheduleEntry(
            self.task.task_id, "2026-12-25T09:00:00",
            "2026-12-25T11:00:00", 120
        )
        with self.assertRaises(ValidationError):
            self.schedules.create_revision(
                project_id=self.project.project_id, plan_id=self.plan.plan_id,
                entries=[invalid]
            )


if __name__ == "__main__":
    unittest.main()
