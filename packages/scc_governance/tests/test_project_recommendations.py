from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scc_core.planning import PlannedTask
from scc_core.project_director import ProjectDirectorStore
from scc_core.project_recommendations import ProjectRecommendationEngine
from scc_core.project_optimization_contract import ProjectOptimizationContract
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

    def test_integration_debt_and_learning_are_connected_to_canonical_records(self):
        task = self.store.create_task(self.project.project_id, "Deliver integration checkpoint")
        objective = self.director.create_objective(self.project.project_id, "Delivery")
        plan = self.director.create_plan_revision(
            objective.objective_id, (PlannedTask(task.task_id),)
        )
        from scc_core.project_director_records import ProjectDirectorRecordStore
        records = ProjectDirectorRecordStore(self.database)
        records.append(
            project_id=self.project.project_id, plan_id=plan.plan_id,
            record_type="INTEGRATION_CHECKPOINT",
            payload={"required_test_refs": ["test:contract"], "evidence_status": "MISSING",
                     "accepted_by_scc": False},
        )
        records.append(
            project_id=self.project.project_id, plan_id=plan.plan_id,
            record_type="TECHNICAL_DEBT",
            payload={"title": "Remove legacy adapter", "impact": 5, "remediation_cost": 2},
        )
        records.append(
            project_id=self.project.project_id, plan_id=plan.plan_id,
            record_type="LESSON",
            payload={"root_cause": "missing integration contract",
                     "recommended_prevention": "add contract test", "reusable": True},
        )
        result = ProjectRecommendationEngine(
            director=self.director, store=self.store,
            schedules=ProjectScheduleStore(self.database), records=records,
        ).analyze(plan.plan_id)
        codes = {item["code"] for item in result["recommendations"]}
        self.assertIn("INTEGRATION_EVIDENCE_GAP", codes)
        self.assertIn("TECHNICAL_DEBT_PRIORITIZATION", codes)
        self.assertIn("PERFORMANCE_LEARNING", codes)
        self.assertTrue(result["coverage"]["integration_management"])
        self.assertTrue(result["coverage"]["technical_debt_management"])
        self.assertTrue(result["coverage"]["performance_learning"])

    def test_recommendations_do_not_mutate_tasks_or_plan(self):
        task = self.store.create_task(self.project.project_id, "Implement API")
        objective = self.director.create_objective(self.project.project_id, "Delivery")
        plan = self.director.create_plan_revision(objective.objective_id, (PlannedTask(task.task_id),))
        before = self.store.get_task(task.task_id)
        self._engine().analyze(plan.plan_id)
        after = self.store.get_task(task.task_id)
        self.assertEqual(before.status, after.status)
        self.assertEqual(self.director.get_plan_revision(plan.plan_id).status, "DRAFT")

    def test_recommendation_contains_nine_step_decision_intelligence_contract(self):
        first = self.store.create_task(self.project.project_id, "Prepare API")
        second = self.store.create_task(self.project.project_id, "Prepare database")
        objective = self.director.create_objective(self.project.project_id, "Decision intelligence")
        plan = self.director.create_plan_revision(
            objective.objective_id, (PlannedTask(first.task_id), PlannedTask(second.task_id))
        )
        result = self._engine().analyze(plan.plan_id)
        recommendation = next(
            item for item in result["recommendations"] if item["code"] == "INDEPENDENT_TASKS"
        )
        self.assertTrue(recommendation["problem_detected"])
        self.assertTrue(recommendation["evidence"]["references"])
        self.assertIn("project_impact", recommendation)
        self.assertGreaterEqual(len(recommendation["alternatives"]), 2)
        self.assertEqual(
            recommendation["comparison"]["dimensions"], ["time", "cost", "quality", "risk"]
        )
        self.assertTrue(recommendation["primary_recommendation"])
        self.assertGreaterEqual(recommendation["confidence"], 0)
        self.assertIn("assumptions", recommendation)
        self.assertTrue(recommendation["authorization"]["required"])
        self.assertEqual(
            recommendation["post_decision_result"]["status"], "AWAITING_SCC_DECISION"
        )
        optimization_contract = ProjectOptimizationContract.from_recommendation(recommendation)
        optimization_contract.validate()
        self.assertEqual(optimization_contract.recommendation_id, recommendation["recommendation_id"])

    def test_token_telemetry_is_processed_and_event_cursor_terminates(self):
        task = self.store.create_task(self.project.project_id, "Run model evaluation")
        objective = self.director.create_objective(self.project.project_id, "Token audit")
        plan = self.director.create_plan_revision(objective.objective_id, (PlannedTask(task.task_id),))
        self.store.project_cayu_event(
            runtime_execution_id="runtime-token-1", session_id="session-token-1",
            sequence=1, event_id="event-token-1", project_id=self.project.project_id,
            task_id=task.task_id,
            event={"id": "event-token-1", "session_id": "session-token-1",
                   "type": "model.completed", "payload": {"total_tokens": 1200}},
        )
        result = self._engine().analyze(plan.plan_id, token_warning_threshold=1000)
        recommendation = next(
            item for item in result["recommendations"] if item["code"] == "TOKEN_CONSUMPTION_HIGH"
        )
        self.assertIn("event-token-1", recommendation["evidence_refs"])

    def test_decision_outcome_is_persisted_and_returned_on_next_analysis(self):
        task_a = self.store.create_task(self.project.project_id, "Prepare API")
        task_b = self.store.create_task(self.project.project_id, "Prepare database")
        objective = self.director.create_objective(self.project.project_id, "Decision result")
        plan = self.director.create_plan_revision(objective.objective_id, (
            PlannedTask(task_a.task_id), PlannedTask(task_b.task_id),
        ))
        from scc_core.project_director_records import ProjectDirectorRecordStore
        records = ProjectDirectorRecordStore(self.database)
        engine = ProjectRecommendationEngine(
            director=self.director, store=self.store, records=records,
        )
        proposed = engine.analyze(plan.plan_id)
        rec = next(item for item in proposed["recommendations"] if item["code"] == "INDEPENDENT_TASKS")
        self.assertEqual(rec["post_decision_result"]["status"], "AWAITING_SCC_DECISION")
        engine.record_decision_outcome(
            plan_id=plan.plan_id, recommendation_id=rec["recommendation_id"],
            decision_id="decision-001", outcome="APPROVED",
            observed_outcome="Parallel execution reduced the planned duration.",
            evidence_refs=("artifact:post-decision-report",),
        )
        after = engine.analyze(plan.plan_id)
        observed = next(item for item in after["recommendations"] if item["code"] == "INDEPENDENT_TASKS")
        self.assertEqual(observed["post_decision_result"]["status"], "APPROVED")
        self.assertEqual(observed["post_decision_result"]["decision_id"], "decision-001")
        self.assertEqual(observed["post_decision_result"]["evidence_refs"], ["artifact:post-decision-report"])
        with self.assertRaises(ValueError):
            engine.record_decision_outcome(
                plan_id=plan.plan_id, recommendation_id=rec["recommendation_id"],
                decision_id="decision-002", outcome="APPROVED",
                observed_outcome="Duplicate", evidence_refs=("artifact:duplicate",),
            )


if __name__ == "__main__":
    unittest.main()
