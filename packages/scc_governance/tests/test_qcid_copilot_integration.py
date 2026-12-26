from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from scc_core.copilot import CopilotToolCall, ModelTurn, SCCCopilot
from scc_core.quality_director import QualityDirectorStore
from scc_core.project_director import ProjectDirectorStore
from scc_core.store import SQLiteStore


class FakeModel:
    def __init__(self):
        self.turns = [
            ModelTurn(tool_calls=(CopilotToolCall(
                "qcid-1", "scc.qcid_assess_gate",
                {"project_id": "p-placeholder", "gate": "RELEASE"},
            ),)),
            ModelTurn(content="La evidencia de calidad requiere revisión."),
        ]

    def complete(self, *, messages, tools):
        return self.turns.pop(0)


class QCIDCopilotIntegrationTests(unittest.TestCase):
    def test_unbound_copilot_cannot_read_project_qcid_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "scc.sqlite3"
            core = SQLiteStore(database)
            service = Mock()
            service.store = core
            copilot = SCCCopilot(
                service=service, model=FakeModel(),
                quality_director_store=QualityDirectorStore(database),
            )
            names = {item["name"] for item in copilot._tool_specs()}
            self.assertNotIn("scc.qcid_assess_gate", names)
            result = copilot._run_tool(
                CopilotToolCall(
                    "unbound-qcid", "scc.qcid_assess_gate",
                    {"project_id": "any-project", "gate": "RELEASE"},
                )
            )
            self.assertEqual(result["error"], "project_scope_required")

    def test_project_scoped_copilot_rejects_cross_project_qcid_request(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "scc.sqlite3"
            core = SQLiteStore(database)
            project_a = core.create_project("Project A")
            project_b = core.create_project("Project B")
            service = Mock()
            service.store = core
            copilot = SCCCopilot(
                service=service, model=FakeModel(),
                quality_director_store=QualityDirectorStore(database),
            )
            result = copilot._run_tool(
                CopilotToolCall(
                    "cross-project-qcid", "scc.qcid_assess_gate",
                    {"project_id": project_b.project_id, "gate": "RELEASE"},
                ),
                project_id=project_a.project_id,
            )
            self.assertEqual(result["error"], "project_scope_mismatch")

    def test_project_scoped_copilot_can_read_qcid_gate_without_authority(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "scc.sqlite3"
            core = SQLiteStore(database)
            project = core.create_project("QCID Copilot integration")
            quality = QualityDirectorStore(database)
            quality.record_assessment(
                project_id=project.project_id,
                lifecycle_stage="TESTING",
                artifact_ref="commit:123",
                evidence={"tests": {"passed": 3}},
                assessor_id="builder",
            )
            service = Mock()
            service.store = core
            model = FakeModel()
            model.turns[0] = ModelTurn(tool_calls=(CopilotToolCall(
                "qcid-1", "scc.qcid_assess_gate",
                {"project_id": project.project_id, "gate": "RELEASE"},
            ),))
            copilot = SCCCopilot(
                service=service, model=model,
                quality_director_store=quality,
            )
            specs = {item["name"] for item in copilot._tool_specs(project.project_id)}
            self.assertIn("scc.qcid_assess_gate", specs)
            response = copilot.respond(
                "Consulta la recomendación QCID", project_id=project.project_id
            )
            self.assertEqual(response.tool_results[0]["result"]["status"], "REVIEW_REQUIRED")
            self.assertIn("revisión", response.content)

    def test_project_scoped_copilot_reads_qcid_by_canonical_lifecycle_stage_id(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "scc.sqlite3"
            core = SQLiteStore(database)
            project = core.create_project("Canonical lifecycle QCID")
            quality = QualityDirectorStore(database)
            assessment = quality.record_assessment(
                project_id=project.project_id,
                lifecycle_stage="legacy-label",
                lifecycle_stage_id="DEFINICION",
                artifact_ref="commit:canonical",
                evidence={"checks": ["unit", "integration"]},
                assessor_id="builder",
            )
            quality.record_independent_verification(
                assessment_id=assessment.assessment_id,
                verifier_id="reviewer",
                artifact_digest=assessment.artifact_digest,
                result="PASS",
                rationale="Verified canonical stage evidence",
            )
            service = Mock()
            service.store = core
            model = FakeModel()
            model.turns[0] = ModelTurn(tool_calls=(CopilotToolCall(
                "qcid-canonical", "scc.qcid_assess_gate",
                {"project_id": project.project_id, "gate": "DEFINICION"},
            ),))
            copilot = SCCCopilot(
                service=service, model=model,
                quality_director_store=quality,
            )
            response = copilot.respond(
                "Consulta QCID en la etapa de definición",
                project_id=project.project_id,
            )
            self.assertEqual(
                response.tool_results[0]["result"]["status"], "QUALITY_EVIDENCE_PASS"
            )
            self.assertEqual(
                response.tool_results[0]["result"]["gate"], "DEFINICION"
            )


    def test_project_scoped_copilot_reads_execution_evidence_without_creating_qcid_assessment(self):
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "scc.sqlite3"
            core = SQLiteStore(database)
            project = core.create_project("Copilot execution evidence")
            task = core.create_task(project.project_id, "Runtime task")
            event = {
                "id": "copilot-event-1", "session_id": "copilot-session-1",
                "type": "task.completed", "payload": {"status": "completed"},
            }
            core.project_cayu_event(
                runtime_execution_id="copilot-runtime-1",
                session_id="copilot-session-1", sequence=1,
                event_id="copilot-event-1", project_id=project.project_id,
                task_id=task.task_id, event=event,
            )
            service = Mock()
            service.store = core
            quality = QualityDirectorStore(database)
            copilot = SCCCopilot(
                service=service, model=FakeModel(),
                director_store=ProjectDirectorStore(database),
                quality_director_store=quality,
            )
            names = {item["name"] for item in copilot._tool_specs(project.project_id)}
            self.assertIn("scc.list_execution_observations", names)
            self.assertIn("scc.qcid_execution_evidence", names)
            result = copilot._run_tool(
                CopilotToolCall(
                    "execution-evidence", "scc.qcid_execution_evidence",
                    {"project_id": project.project_id, "task_id": task.task_id,
                     "gate": "SUPERVISION_VERIFICACION"},
                ),
                project_id=project.project_id,
            )
            self.assertEqual(result["result"]["observations"][0]["event"], event)
            self.assertFalse(result["result"]["assessment_created"])
            self.assertEqual(
                result["result"]["gate_assessment"]["status"], "REVIEW_REQUIRED"
            )
            unbound = copilot._run_tool(
                CopilotToolCall(
                    "unbound-execution-evidence", "scc.qcid_execution_evidence",
                    {"project_id": project.project_id, "task_id": task.task_id,
                     "gate": "SUPERVISION_VERIFICACION"},
                )
            )
            self.assertEqual(unbound["error"], "project_scope_required")


    def test_project_scoped_copilot_exposes_project_recommendations_without_cross_scope(self):
        from scc_core.planning import PlannedTask
        from scc_core.project_director_records import ProjectDirectorRecordStore
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "scc.sqlite3"
            core = SQLiteStore(database)
            project_a = core.create_project("Recommendation project A")
            project_b = core.create_project("Recommendation project B")
            task_a = core.create_task(project_a.project_id, "Integration checkpoint")
            task_b = core.create_task(project_b.project_id, "Other task")
            director = ProjectDirectorStore(database)
            objective_a = director.create_objective(project_a.project_id, "A objective")
            objective_b = director.create_objective(project_b.project_id, "B objective")
            plan_a = director.create_plan_revision(
                objective_a.objective_id, [PlannedTask(task_a.task_id)]
            )
            plan_b = director.create_plan_revision(
                objective_b.objective_id, [PlannedTask(task_b.task_id)]
            )
            records = ProjectDirectorRecordStore(database)
            records.append(
                project_id=project_a.project_id, plan_id=plan_a.plan_id,
                record_type="INTEGRATION_CHECKPOINT",
                payload={"required_test_refs": ["test:contract"],
                         "evidence_status": "MISSING", "accepted_by_scc": False},
            )
            service = Mock()
            service.store = core
            copilot = SCCCopilot(
                service=service, model=FakeModel(), director_store=director,
            )
            names = {item["name"] for item in copilot._tool_specs(project_a.project_id)}
            self.assertIn("scc.project_recommendations", names)
            result = copilot._run_tool(CopilotToolCall(
                "project-recommendations", "scc.project_recommendations",
                {"project_id": project_a.project_id, "plan_id": plan_a.plan_id},
            ), project_id=project_a.project_id)
            codes = {item["code"] for item in result["result"]["recommendations"]}
            self.assertIn("INTEGRATION_EVIDENCE_GAP", codes)
            cross_project = copilot._run_tool(CopilotToolCall(
                "cross-project-recommendations", "scc.project_recommendations",
                {"project_id": project_b.project_id, "plan_id": plan_b.plan_id},
            ), project_id=project_a.project_id)
            self.assertEqual(cross_project["error"], "project_scope_mismatch")

    def test_project_scoped_copilot_reads_plan_monitoring_and_rejects_cross_project_plan(self):
        from scc_core.planning import PlannedTask
        with tempfile.TemporaryDirectory() as temp:
            database = Path(temp) / "scc.sqlite3"
            core = SQLiteStore(database)
            project_a = core.create_project("Monitoring project A")
            project_b = core.create_project("Monitoring project B")
            task_a = core.create_task(project_a.project_id, "A discovery")
            task_b = core.create_task(project_b.project_id, "B discovery")
            director = ProjectDirectorStore(database)
            objective_a = director.create_objective(project_a.project_id, "A objective")
            objective_b = director.create_objective(project_b.project_id, "B objective")
            plan_a = director.publish_plan_revision(director.create_plan_revision(
                objective_a.objective_id, [PlannedTask(task_a.task_id)]
            ).plan_id)
            plan_b = director.publish_plan_revision(director.create_plan_revision(
                objective_b.objective_id, [PlannedTask(task_b.task_id)]
            ).plan_id)
            service = Mock()
            service.store = core
            copilot = SCCCopilot(service=service, model=FakeModel(), director_store=director)
            names = {item["name"] for item in copilot._tool_specs(project_a.project_id)}
            self.assertIn("scc.project_plan_monitoring", names)
            result = copilot._run_tool(CopilotToolCall(
                "plan-monitoring", "scc.project_plan_monitoring",
                {"project_id": project_a.project_id, "plan_id": plan_a.plan_id},
            ), project_id=project_a.project_id)
            self.assertEqual(result["result"]["project_id"], project_a.project_id)
            self.assertEqual(result["result"]["summary"]["ready"], 1)
            self.assertEqual(result["result"]["items"][0]["agent_assignment_status"], "UNASSIGNED")
            cross_project = copilot._run_tool(CopilotToolCall(
                "cross-project-plan", "scc.project_plan_monitoring",
                {"project_id": project_b.project_id, "plan_id": plan_b.plan_id},
            ), project_id=project_a.project_id)
            self.assertEqual(cross_project["error"], "project_scope_mismatch")



if __name__ == "__main__":
    unittest.main()
