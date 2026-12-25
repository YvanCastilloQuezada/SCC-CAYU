from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scc_core.planning import PlannedTask
from scc_core.project_director import ProjectDirectorStore
from scc_core.project_recommendations import ProjectRecommendationEngine
from scc_core.project_schedule import ProjectScheduleStore
from scc_core.store import SQLiteStore


class ProjectRecommendationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "scc.sqlite3"
        self.store = SQLiteStore(self.database)
        self.project = self.store.create_project("Recommendation rules")
        self.director = ProjectDirectorStore(self.database)

    def tearDown(self):
        self.temp.cleanup()

    def _engine(self):
        return ProjectRecommendationEngine(
            director=self.director, store=self.store,
            schedules=ProjectScheduleStore(self.database),
        )

    def test_detects_bottleneck_independent_work_duplicate_and_external_dependency(self):
        root = self.store.create_task(
            self.project.project_id, "External identity provider integration",
            "Integrate third party provider and validate availability.",
        )
        independent_a = self.store.create_task(self.project.project_id, "Prepare deployment checklist")
        independent_b = self.store.create_task(self.project.project_id, "Prepare monitoring checklist")
        duplicate_a = self.store.create_task(
            self.project.project_id, "Create API authentication integration tests",
            "Build integration tests for API authentication and authorization.",
        )
        duplicate_b = self.store.create_task(
            self.project.project_id, "Create API authentication integration test suite",
            "Build integration test suite for API authentication and authorization.",
        )
        downstream = [
            self.store.create_task(self.project.project_id, f"Downstream work package {index}")
            for index in range(6)
        ]
        objective = self.director.create_objective(self.project.project_id, "Delivery")
        plan = self.director.create_plan_revision(objective.objective_id, (
            PlannedTask(root.task_id),
            PlannedTask(independent_a.task_id),
            PlannedTask(independent_b.task_id),
            PlannedTask(duplicate_a.task_id),
            PlannedTask(duplicate_b.task_id),
            *(PlannedTask(task.task_id, (root.task_id,)) for task in downstream),
        ))
        result = self._engine().analyze(plan.plan_id)
        codes = {item["code"] for item in result["recommendations"]}
        self.assertIn("DEPENDENCY_BOTTLENECK", codes)
        self.assertIn("INDEPENDENT_TASKS", codes)
        self.assertIn("POSSIBLE_DUPLICATE_WORK", codes)
        self.assertIn("EXTERNAL_DEPENDENCY_UNCERTAIN", codes)
        self.assertEqual(result["analysis_mode"], "DETERMINISTIC_HEURISTICS")
        self.assertTrue(all(item["requires_scc_authorization"] for item in result["recommendations"]))

    def test_recommendations_do_not_mutate_tasks_or_plan(self):
        task = self.store.create_task(self.project.project_id, "Implement API")
        objective = self.director.create_objective(self.project.project_id, "Delivery")
        plan = self.director.create_plan_revision(objective.objective_id, (PlannedTask(task.task_id),))
        before = self.store.get_task(task.task_id)
        self._engine().analyze(plan.plan_id)
        after = self.store.get_task(task.task_id)
        self.assertEqual(before.status, after.status)
        self.assertEqual(self.director.get_plan_revision(plan.plan_id).status, "DRAFT")


if __name__ == "__main__":
    unittest.main()
