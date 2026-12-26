from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scc_core.planning import PlannedTask
from scc_core.project_director import ProjectDirectorStore
from scc_core.project_director_engines import ProjectDirectorEngines
from scc_core.store import SQLiteStore


class ProjectDirectorEnginesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "scc.sqlite3"
        self.store = SQLiteStore(self.database)
        self.project = self.store.create_project("Three engines")
        self.first = self.store.create_task(self.project.project_id, "Discovery")
        self.second = self.store.create_task(self.project.project_id, "Implementation")
        director = ProjectDirectorStore(self.database)
        objective = director.create_objective(self.project.project_id, "Deliver")
        draft = director.create_plan_revision(objective.objective_id, (
            PlannedTask(self.first.task_id),
            PlannedTask(self.second.task_id, (self.first.task_id,)),
        ))
        self.plan = director.publish_plan_revision(draft.plan_id)

    def tearDown(self):
        self.temp.cleanup()

    def test_three_engines_are_composed_over_one_canonical_plan(self):
        result = ProjectDirectorEngines(
            str(self.database), store=self.store
        ).inspect_plan(self.plan.plan_id)
        self.assertEqual(result["contract"], "scc.project_director.three_engines.v1")
        self.assertEqual(result["project_id"], self.project.project_id)
        self.assertTrue(result["consistency"]["plan_digest_verified_before_and_after"])
        digest = result["plan_revision_digest_sha256"]
        self.assertEqual(len(digest), 64)
        self.assertTrue(all(
            engine["plan_revision_digest_sha256"] == digest
            for engine in result["engines"].values()
        ))
        self.assertEqual(
            set(result["engines"]),
            {"planning_scheduling", "supervision_control", "intelligence_optimization"},
        )
        self.assertEqual(
            result["engines"]["planning_scheduling"]["task_count"], 2
        )
        supervision = result["engines"]["supervision_control"]
        self.assertEqual(supervision["snapshot"]["summary"]["task_count"], 2)
        self.assertTrue(supervision["snapshot"]["evidence_completeness"]["director_records_complete"])
        self.assertTrue(supervision["snapshot"]["evidence_completeness"]["execution_observations_complete"])
        self.assertEqual(
            result["engines"]["intelligence_optimization"]["analysis"]["plan_id"],
            self.plan.plan_id,
        )
        self.assertTrue(all(item["read_only"] for item in result["engines"].values()))
        self.assertEqual(self.store.get_task(self.first.task_id).status.value, "BACKLOG")


if __name__ == "__main__":
    unittest.main()
