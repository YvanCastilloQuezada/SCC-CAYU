from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scc_core.errors import ConflictError, ValidationError
from scc_core.planning import PlannedTask
from scc_core.project_control_views import ProjectControlViewService
from scc_core.project_director import ProjectDirectorStore
from scc_core.project_director_contracts import ScheduleEntry
from scc_core.project_director_records import ProjectDirectorRecordStore
from scc_core.project_schedule import ProjectScheduleStore
from scc_core.store import SQLiteStore


class ProjectControlViewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "scc.sqlite3"
        self.store = SQLiteStore(self.database)
        self.project = self.store.create_project("Control views")
        self.a = self.store.create_task(self.project.project_id, "Discovery")
        self.b = self.store.create_task(self.project.project_id, "Architecture")
        self.c = self.store.create_task(self.project.project_id, "Implementation")
        self.director = ProjectDirectorStore(self.database)
        objective = self.director.create_objective(self.project.project_id, "Delivery")
        draft = self.director.create_plan_revision(objective.objective_id, (
            PlannedTask(self.a.task_id),
            PlannedTask(self.b.task_id, (self.a.task_id,)),
            PlannedTask(self.c.task_id, (self.b.task_id,)),
        ))
        self.plan_id = draft.plan_id
        self.views = ProjectControlViewService(self.database)

    def tearDown(self):
        self.temp.cleanup()

    def test_wbs_persists_hierarchy_and_rejects_cycles(self):
        with self.assertRaises(ValidationError):
            self.views.define_wbs(self.plan_id, (
                {"task_id": self.a.task_id, "wbs_code": "1", "parent_task_id": self.b.task_id},
                {"task_id": self.b.task_id, "wbs_code": "1.1", "parent_task_id": self.a.task_id},
                {"task_id": self.c.task_id, "wbs_code": "2"},
            ))
        result = self.views.define_wbs(self.plan_id, (
            {"task_id": self.b.task_id, "wbs_code": "1.1", "parent_task_id": self.a.task_id},
            {"task_id": self.a.task_id, "wbs_code": "1"},
            {"task_id": self.c.task_id, "wbs_code": "1.2", "parent_task_id": self.a.task_id, "work_package": True},
        ))
        self.assertTrue(result["hierarchy_defined"])
        self.assertEqual(result["items"][0]["task_id"], self.a.task_id)
        self.assertEqual(len(result["items"][0]["children"]), 2)
        self.director.publish_plan_revision(self.plan_id)
        with self.assertRaises(ConflictError):
            self.views.define_wbs(self.plan_id, (
                {"task_id": self.a.task_id, "wbs_code": "1"},
                {"task_id": self.b.task_id, "wbs_code": "2"},
                {"task_id": self.c.task_id, "wbs_code": "3"},
            ))

    def test_kanban_and_dependency_network_are_read_models(self):
        self.director.publish_plan_revision(self.plan_id)
        board = self.views.kanban(self.plan_id)
        self.assertEqual(board["counts"]["BACKLOG"], 3)
        network = self.views.dependency_network(self.plan_id)
        self.assertEqual(len(network["edges"]), 2)
        self.assertEqual(network["critical_path_status"], "DURATION_DATA_INCOMPLETE")

    def test_capacity_risk_and_executive_dashboard(self):
        records = ProjectDirectorRecordStore(self.database)
        records.append(project_id=self.project.project_id, plan_id=self.plan_id,
                       record_type="RESOURCE_DEMAND",
                       payload={"resource_id": "gpu", "task_id": self.a.task_id,
                                "units": 8, "unit_name": "GB",
                                "window_start_at": "2026-12-25T09:00:00-05:00",
                                "window_finish_at": "2026-12-25T10:00:00-05:00"})
        records.append(project_id=self.project.project_id, plan_id=self.plan_id,
                       record_type="RESOURCE_CAPACITY",
                       payload={"resource_id": "gpu", "available_units": 6,
                                "unit_name": "GB"})
        records.append(project_id=self.project.project_id, plan_id=self.plan_id,
                       record_type="RISK",
                       payload={"title": "GPU capacity", "probability": 5,
                                "impact": 4, "mitigation": "Reserve capacity"})
        self.director.publish_plan_revision(self.plan_id)
        capacity = self.views.resource_capacity(self.project.project_id, self.plan_id)
        self.assertEqual(capacity["resources"][0]["status"], "OVER_CAPACITY")
        self.assertEqual(capacity["resources"][0]["peak_concurrent_demand_units"], 8)
        risks = self.views.risk_register(self.project.project_id, self.plan_id)
        self.assertEqual(risks["summary"]["critical"], 1)
        dashboard = self.views.executive_dashboard(self.project.project_id)
        self.assertEqual(dashboard["indicators"]["plans"], 1)
        self.assertEqual(dashboard["indicators"]["tasks"], 3)
        self.assertEqual(dashboard["indicators"]["open_risks"], 1)

    def test_resource_capacity_normalizes_timezone_offsets_before_overlap(self):
        records = ProjectDirectorRecordStore(self.database)
        records.append(
            project_id=self.project.project_id, plan_id=self.plan_id,
            record_type="RESOURCE_CAPACITY",
            payload={"resource_id": "gpu", "available_units": 10, "unit_name": "GB"},
        )
        records.append(
            project_id=self.project.project_id, plan_id=self.plan_id,
            record_type="RESOURCE_DEMAND",
            payload={"resource_id": "gpu", "task_id": self.a.task_id,
                     "units": 6, "unit_name": "GB",
                     "window_start_at": "2026-12-25T10:00:00+00:00",
                     "window_finish_at": "2026-12-25T11:00:00+00:00"},
        )
        records.append(
            project_id=self.project.project_id, plan_id=self.plan_id,
            record_type="RESOURCE_DEMAND",
            payload={"resource_id": "gpu", "task_id": self.b.task_id,
                     "units": 6, "unit_name": "GB",
                     "window_start_at": "2026-12-25T06:30:00-05:00",
                     "window_finish_at": "2026-12-25T07:30:00-05:00"},
        )
        result = self.views.resource_capacity(self.project.project_id, self.plan_id)
        resource = result["resources"][0]
        self.assertEqual(resource["peak_concurrent_demand_units"], 6)
        self.assertEqual(resource["status"], "WITHIN_CAPACITY")

    def test_resource_capacity_rejects_unit_mismatch_and_uses_latest_capacity(self):
        records = ProjectDirectorRecordStore(self.database)
        records.append(
            project_id=self.project.project_id, plan_id=self.plan_id,
            record_type="RESOURCE_CAPACITY",
            payload={"resource_id": "gpu", "available_units": 4, "unit_name": "GB"},
        )
        records.append(
            project_id=self.project.project_id, plan_id=self.plan_id,
            record_type="RESOURCE_CAPACITY",
            payload={"resource_id": "gpu", "available_units": 12, "unit_name": "GB"},
        )
        records.append(
            project_id=self.project.project_id, plan_id=self.plan_id,
            record_type="RESOURCE_DEMAND",
            payload={"resource_id": "gpu", "task_id": self.a.task_id,
                     "units": 8, "unit_name": "MB"},
        )
        result = self.views.resource_capacity(self.project.project_id, self.plan_id)
        self.assertEqual(result["resources"][0]["available_units"], 12)
        self.assertEqual(result["resources"][0]["status"], "UNIT_MISMATCH")
        self.assertEqual(result["resources"][0]["unit_status"], "MISMATCH")

    def test_dependency_network_calculates_critical_path_from_published_schedule(self):
        self.director.publish_plan_revision(self.plan_id)
        schedules = ProjectScheduleStore(self.database)
        revision = schedules.create_revision(
            project_id=self.project.project_id, plan_id=self.plan_id,
            entries=(
                ScheduleEntry(self.a.task_id, "2026-12-25T09:00:00-05:00",
                              "2026-12-25T10:00:00-05:00", 60),
                ScheduleEntry(self.b.task_id, "2026-12-25T10:00:00-05:00",
                              "2026-12-25T11:00:00-05:00", 60),
                ScheduleEntry(self.c.task_id, "2026-12-25T11:00:00-05:00",
                              "2026-12-25T12:00:00-05:00", 60),
            ),
        )
        schedules.publish(revision.schedule_id)
        network = self.views.dependency_network(self.plan_id)
        self.assertEqual(network["critical_path_status"], "CALCULATED")
        self.assertEqual(len(network["critical_path"]["critical_task_ids"]), 3)


if __name__ == "__main__":
    unittest.main()
