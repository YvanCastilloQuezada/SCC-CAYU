from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scc_core.planning import PlannedTask
from scc_core.project_director import ProjectDirectorStore
from scc_core.project_director_engines import ProjectDirectorEngines
from scc_core.store import SQLiteStore
from scc_core.errors import ValidationError


class ProjectDirectorManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "scc.sqlite3"
        self.store = SQLiteStore(self.database)
        self.project = self.store.create_project("Portfolio project")
        self.first = self.store.create_task(self.project.project_id, "Discovery")
        self.second = self.store.create_task(self.project.project_id, "Build")
        self.director = ProjectDirectorStore(self.database)
        objective = self.director.create_objective(self.project.project_id, "Deliver")
        draft = self.director.create_plan_revision(objective.objective_id, (
            PlannedTask(self.first.task_id),
            PlannedTask(self.second.task_id, (self.first.task_id,)),
        ))
        self.plan = self.director.publish_plan_revision(draft.plan_id)
        self.engines = ProjectDirectorEngines(str(self.database), store=self.store)

    def tearDown(self):
        self.temp.cleanup()

    def test_portfolio_uses_canonical_project_registry_and_metadata_records(self):
        self.engines.records.append(
            project_id=self.project.project_id, record_type="PORTFOLIO",
            payload={"priority": 2, "strategic_value": 5, "risk_level": "MEDIUM"},
        )
        result = self.engines.portfolio.overview()
        self.assertEqual(result["source"], "canonical_scc_projects")
        self.assertEqual(result["project_count"], 1)
        self.assertEqual(result["projects"][0]["priority"], 2)
        self.assertEqual(result["projects"][0]["task_count"], 2)
        self.assertTrue(result["read_only"])

    def test_architecture_debt_and_knowledge_managers_use_canonical_records(self):
        decision = self.engines.architecture_governance.register_decision(
            project_id=self.project.project_id,
            payload={"title": "API boundary", "decision": "Keep SCC API as authority"},
            evidence_refs=("decision:evidence",),
        )
        checkpoint = self.engines.architecture_governance.register_checkpoint(
            project_id=self.project.project_id,
            plan_id=self.plan.plan_id,
            payload={"component_refs": ["scc", "cayu"], "evidence_status": "MISSING"},
        )
        debt = self.engines.technical_debt.register(
            project_id=self.project.project_id,
            payload={"title": "Remove legacy adapter", "impact": 4, "remediation_cost": 2},
        )
        lesson = self.engines.knowledge_lessons.register(
            project_id=self.project.project_id,
            payload={"root_cause": "missing contract test", "reusable": True},
            evidence_refs=("lesson:evidence",),
        )
        self.assertEqual(decision["record_type"], "ARCHITECTURE_DECISION")
        self.assertEqual(checkpoint["record_type"], "INTEGRATION_CHECKPOINT")
        self.assertEqual(self.engines.technical_debt.list_open(
            project_id=self.project.project_id
        )[0]["record_id"], debt["record_id"])
        self.assertEqual(self.engines.knowledge_lessons.reusable_lessons(
            project_id=self.project.project_id
        )[0]["record_id"], lesson["record_id"])

    def test_execution_observation_keyset_cursor_reads_each_existing_event_once(self):
        for sequence in range(1, 4):
            event_id = f"event-{sequence}"
            self.store.project_cayu_event(
                runtime_execution_id="runtime-1",
                session_id="session-1",
                sequence=sequence,
                event_id=event_id,
                project_id=self.project.project_id,
                task_id=self.first.task_id,
                event={"id": event_id, "session_id": "session-1", "type": "progress"},
            )
        first_page = self.director.list_execution_observations(
            self.project.project_id, self.first.task_id, limit=2,
        )
        self.assertEqual(len(first_page), 2)
        last = first_page[-1]
        second_page = self.director.list_execution_observations(
            self.project.project_id, self.first.task_id, limit=2,
            after_projected_at=last["projected_at"],
            after_session_id=last["session_id"],
            after_sequence=last["sequence"],
            after_runtime_execution_id=last["runtime_execution_id"],
        )
        ids = [item["event_id"] for item in first_page + second_page]
        self.assertEqual(ids, ["event-1", "event-2", "event-3"])
        self.assertEqual(len(ids), len(set(ids)))

    def test_scenario_simulator_calculates_dependency_path_without_mutation(self):
        result = self.engines.scenario_simulator.simulate(
            self.plan.plan_id,
            task_durations_minutes={
                self.first.task_id: 30,
                self.second.task_id: 45,
            },
            duration_multiplier=1.2,
            risk_buffer_percent=10,
            cost_per_minute=2,
        )
        self.assertEqual(result["estimate"]["critical_path_duration_minutes"], 90.0)
        self.assertEqual(result["estimate"]["buffered_duration_minutes"], 99.0)
        self.assertEqual(result["estimate"]["estimated_cost"], 180.0)
        self.assertTrue(result["read_only"])
        self.assertEqual(self.store.get_task(self.first.task_id).status.value, "BACKLOG")

    def test_scenario_rejects_non_finite_and_boolean_numeric_inputs(self):
        for value in (float("nan"), float("inf"), True):
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    self.engines.scenario_simulator.simulate(
                        self.plan.plan_id,
                        task_durations_minutes={self.first.task_id: 30, self.second.task_id: 45},
                        duration_multiplier=value,
                    )

    def test_scenario_rejects_incomplete_durations_and_unpublished_plan(self):
        with self.assertRaises(ValidationError):
            self.engines.scenario_simulator.simulate(
                self.plan.plan_id, task_durations_minutes={self.first.task_id: 30},
            )
        objective = self.director.create_objective(self.project.project_id, "Draft scenario")
        draft = self.director.create_plan_revision(
            objective.objective_id, (PlannedTask(self.first.task_id),)
        )
        with self.assertRaises(ValidationError):
            self.engines.scenario_simulator.simulate(
                draft.plan_id, task_durations_minutes={self.first.task_id: 10},
            )

    def test_managers_reject_malformed_domain_records_before_persistence(self):
        with self.assertRaises(ValidationError):
            self.engines.architecture_governance.register_decision(
                project_id=self.project.project_id, payload={"title": "Missing decision"},
            )
        with self.assertRaises(ValidationError):
            self.engines.architecture_governance.register_checkpoint(
                project_id=self.project.project_id,
                payload={"component_refs": ["scc", "scc"], "evidence_status": "VERIFIED"},
            )
        with self.assertRaises(ValidationError):
            self.engines.technical_debt.register(
                project_id=self.project.project_id,
                payload={"title": "Bad debt", "impact": True, "remediation_cost": 2},
            )
        with self.assertRaises(ValidationError):
            self.engines.knowledge_lessons.register(
                project_id=self.project.project_id,
                payload={"root_cause": "No evidence", "reusable": True},
            )


if __name__ == "__main__":
    unittest.main()
