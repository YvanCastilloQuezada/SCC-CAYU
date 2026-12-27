from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from scc_core.errors import ConflictError, NotFoundError, ValidationError
from scc_core.quality_director import QualityDirectorStore
from scc_core.store import SQLiteStore


class QualityDirectorStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "scc.sqlite3"
        self.core = SQLiteStore(self.database)
        self.project = self.core.create_project("QCID test project")
        self.qcid = QualityDirectorStore(self.database)

    def tearDown(self):
        self.temp.cleanup()

    def test_assessment_digest_and_independent_verification(self):
        evidence = {"tests": {"passed": 12, "failed": 0}, "revision": "abc123"}
        assessment = self.qcid.record_assessment(
            project_id=self.project.project_id,
            lifecycle_stage="VALIDATION",
            lifecycle_stage_id="SUPERVISION_VERIFICACION",
            artifact_ref="commit:abc123",
            evidence=evidence,
            assessor_id="builder-agent",
        )
        with self.assertRaisesRegex(ValidationError, "differ from assessor"):
            self.qcid.record_independent_verification(
                assessment_id=assessment.assessment_id,
                verifier_id="builder-agent",
                artifact_digest=assessment.artifact_digest,
                result="PASS",
                rationale="Self-review is not independent",
            )
        with self.assertRaises(ConflictError):
            self.qcid.record_independent_verification(
                assessment_id=assessment.assessment_id,
                verifier_id="quality-agent",
                artifact_digest="0" * 64,
                result="PASS",
                rationale="Wrong artifact digest",
            )
        self.qcid.record_independent_verification(
            assessment_id=assessment.assessment_id,
            verifier_id="quality-agent",
            artifact_digest=assessment.artifact_digest,
            result="PASS",
            rationale="Evidence and artifact digest independently checked",
        )
        with self.assertRaises(ConflictError):
            self.qcid.record_independent_verification(
                assessment_id=assessment.assessment_id,
                verifier_id="quality-agent",
                artifact_digest=assessment.artifact_digest,
                result="PASS",
                rationale="Duplicate verification",
            )

    def test_high_finding_blocks_gate_recommendation(self):
        assessment = self.qcid.record_assessment(
            project_id=self.project.project_id,
            lifecycle_stage="TESTING",
            artifact_ref="commit:def456",
            evidence={"tests": "incomplete"},
            assessor_id="test-agent",
        )
        self.qcid.add_finding(
            assessment_id=assessment.assessment_id,
            severity="HIGH",
            category="TEST_COVERAGE",
            description="Critical path lacks regression coverage",
            evidence_ref="test-report:coverage",
        )
        gate = self.qcid.assess_gate(
            project_id=self.project.project_id, gate="TESTING"
        )
        self.assertEqual(gate.status, "BLOCKED_RECOMMENDATION")
        self.assertEqual(gate.blocking_findings, 1)
        self.assertEqual(gate.open_findings, 1)

    def test_gate_requires_verification_even_without_findings(self):
        gate = self.qcid.assess_gate(
            project_id=self.project.project_id, gate="ARCHITECTURE"
        )
        self.assertEqual(gate.status, "REVIEW_REQUIRED")

    def test_high_finding_stops_blocking_only_after_independent_mitigation(self):
        assessment = self.qcid.record_assessment(
            project_id=self.project.project_id, lifecycle_stage="TESTING",
            artifact_ref="commit:mitigation", evidence={"tests": "initial"},
            assessor_id="builder",
        )
        finding = self.qcid.add_finding(
            assessment_id=assessment.assessment_id, severity="CRITICAL",
            category="SECURITY", description="Authorization bypass",
            evidence_ref="security-test:initial",
        )
        with self.assertRaisesRegex(ValidationError, "independent verifier"):
            self.qcid.record_finding_mitigation(
                finding_id=finding.finding_id, verifier_id="builder",
                mitigation_evidence_ref="security-test:rerun",
                mitigation_evidence={"rerun": "passed"},
            )
        blocked = self.qcid.assess_gate(
            project_id=self.project.project_id, gate="TESTING"
        )
        self.assertEqual(blocked.status, "BLOCKED_RECOMMENDATION")
        mitigation_evidence = {"rerun": "passed", "tests": ["authorization-denied"]}
        with self.assertRaisesRegex(ValidationError, "exact mitigation evidence"):
            self.qcid.record_finding_mitigation(
                finding_id=finding.finding_id, verifier_id="independent-reviewer",
                mitigation_evidence_ref="security-test:rerun-passed",
                mitigation_evidence=mitigation_evidence,
            )
        self.qcid.record_mitigation_verification(
            finding_id=finding.finding_id,
            verifier_id="independent-reviewer",
            evidence_ref="security-test:rerun-passed",
            evidence=mitigation_evidence,
            result="PASS",
            rationale="Mitigation evidence independently rechecked",
        )
        with self.assertRaisesRegex(ValidationError, "exact mitigation evidence"):
            self.qcid.record_finding_mitigation(
                finding_id=finding.finding_id, verifier_id="independent-reviewer",
                mitigation_evidence_ref="security-test:rerun-passed",
                mitigation_evidence={"rerun": "passed", "tests": ["different-content"]},
            )
        self.qcid.record_finding_mitigation(
            finding_id=finding.finding_id, verifier_id="independent-reviewer",
            mitigation_evidence_ref="security-test:rerun-passed",
            mitigation_evidence=mitigation_evidence,
        )
        review_required = self.qcid.assess_gate(
            project_id=self.project.project_id, gate="TESTING"
        )
        self.assertEqual(review_required.status, "REVIEW_REQUIRED")
        with sqlite3.connect(self.database) as conn:
            with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                conn.execute(
                    "DELETE FROM qcid_finding_dispositions WHERE finding_id=?",
                    (finding.finding_id,),
                )

    def test_gate_requires_every_assessment_to_pass_independent_verification(self):
        first = self.qcid.record_assessment(
            project_id=self.project.project_id, lifecycle_stage="RELEASE",
            artifact_ref="commit:one", evidence={"revision": 1},
            assessor_id="builder-one",
        )
        second = self.qcid.record_assessment(
            project_id=self.project.project_id, lifecycle_stage="RELEASE",
            artifact_ref="commit:two", evidence={"revision": 2},
            assessor_id="builder-two",
        )
        self.qcid.record_independent_verification(
            assessment_id=first.assessment_id, verifier_id="reviewer-one",
            artifact_digest=first.artifact_digest, result="PASS",
            rationale="First artifact independently checked",
        )
        gate = self.qcid.assess_gate(
            project_id=self.project.project_id, gate="RELEASE"
        )
        self.assertEqual(gate.status, "REVIEW_REQUIRED")
        self.qcid.record_independent_verification(
            assessment_id=second.assessment_id, verifier_id="reviewer-two",
            artifact_digest=second.artifact_digest, result="PASS",
            rationale="Second artifact independently checked",
        )
        gate = self.qcid.assess_gate(
            project_id=self.project.project_id, gate="RELEASE"
        )
        self.assertEqual(gate.status, "QUALITY_EVIDENCE_PASS")

    def test_any_independent_failure_blocks_gate_even_when_another_reviewer_passes(self):
        assessment = self.qcid.record_assessment(
            project_id=self.project.project_id, lifecycle_stage="RELEASE",
            artifact_ref="commit:conflicting-review", evidence={"revision": 3},
            assessor_id="builder",
        )
        self.qcid.record_independent_verification(
            assessment_id=assessment.assessment_id, verifier_id="reviewer-pass",
            artifact_digest=assessment.artifact_digest, result="PASS",
            rationale="Reviewer pass",
        )
        self.qcid.record_independent_verification(
            assessment_id=assessment.assessment_id, verifier_id="reviewer-fail",
            artifact_digest=assessment.artifact_digest, result="FAIL",
            rationale="Reviewer found unresolved defects",
        )
        gate = self.qcid.assess_gate(
            project_id=self.project.project_id, gate="RELEASE"
        )
        self.assertEqual(gate.status, "BLOCKED_RECOMMENDATION")

    def test_improvement_proposals_are_persisted_and_append_only(self):
        proposal = self.qcid.propose_improvement(
            project_id=self.project.project_id,
            hypothesis="Reducing prompt duplication lowers context use",
            expected_measure="Mean input tokens per accepted task",
            baseline="12000 tokens over 10 comparable tasks",
            proposed_change="Reuse a versioned prompt fragment",
            author_id="qcid-agent",
        )
        self.assertEqual(proposal.status, "PROPOSED")
        with sqlite3.connect(self.database) as conn:
            with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                conn.execute(
                    "UPDATE qcid_improvements SET status='AUTHORIZED' WHERE proposal_id=?",
                    (proposal.proposal_id,),
                )
            with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                conn.execute(
                    "DELETE FROM qcid_improvements WHERE proposal_id=?",
                    (proposal.proposal_id,),
                )

    def test_assessment_evidence_is_append_only(self):
        assessment = self.qcid.record_assessment(
            project_id=self.project.project_id,
            lifecycle_stage="DISCOVERY",
            artifact_ref="requirement:1",
            evidence={"requirements": ["R1"]},
            assessor_id="copilot",
        )
        with sqlite3.connect(self.database) as conn:
            with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                conn.execute(
                    "DELETE FROM qcid_assessments WHERE assessment_id=?",
                    (assessment.assessment_id,),
                )

    def test_canonical_lifecycle_stage_is_persisted_and_assessed_without_rewriting_legacy_label(self):
        assessment = self.qcid.record_assessment(
            project_id=self.project.project_id, lifecycle_stage="legacy-quality-label",
            lifecycle_stage_id="SUPERVISION_VERIFICACION",
            artifact_ref="commit:canonical-stage", evidence={"checks": "complete"},
            assessor_id="builder",
        )
        self.assertEqual(assessment.lifecycle_stage, "legacy-quality-label")
        self.assertEqual(assessment.lifecycle_stage_id, "SUPERVISION_VERIFICACION")
        self.qcid.record_independent_verification(
            assessment_id=assessment.assessment_id, verifier_id="reviewer",
            artifact_digest=assessment.artifact_digest, result="PASS",
            rationale="Canonical stage evidence independently verified",
        )
        gate = self.qcid.assess_gate(
            project_id=self.project.project_id, gate="SUPERVISION_VERIFICACION"
        )
        self.assertEqual(gate.status, "QUALITY_EVIDENCE_PASS")

    def test_unknown_canonical_lifecycle_stage_is_rejected(self):
        with self.assertRaisesRegex(ValidationError, "nine canonical lifecycle stage IDs"):
            self.qcid.record_assessment(
                project_id=self.project.project_id, lifecycle_stage="legacy-label",
                lifecycle_stage_id="ROUTE_A_STAGE_5", artifact_ref="commit:invalid-stage",
                evidence={"checks": []}, assessor_id="builder",
            )

    def test_schema_v1_migrates_without_rewriting_existing_assessment_labels(self):
        legacy_database = Path(self.temp.name) / "legacy-scc.sqlite3"
        legacy_core = SQLiteStore(legacy_database)
        legacy_project = legacy_core.create_project("Legacy QCID project")
        with sqlite3.connect(legacy_database) as conn:
            conn.execute("CREATE TABLE qcid_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            conn.execute("INSERT INTO qcid_meta(key,value) VALUES('schema_version','1')")
            conn.execute("""
                CREATE TABLE qcid_assessments (
                    assessment_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id),
                    lifecycle_stage TEXT NOT NULL,
                    artifact_ref TEXT NOT NULL,
                    artifact_digest TEXT NOT NULL,
                    assessor_id TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute(
                "INSERT INTO qcid_assessments VALUES(?,?,?,?,?,?,?)",
                ("qca_legacy", legacy_project.project_id, "DISCOVERY",
                 "requirement:legacy", "a" * 64, "legacy-assessor", "2026-01-01T00:00:00Z"),
            )
        migrated = QualityDirectorStore(legacy_database)
        with sqlite3.connect(legacy_database) as conn:
            version = conn.execute(
                "SELECT value FROM qcid_meta WHERE key='schema_version'"
            ).fetchone()[0]
            row = conn.execute(
                "SELECT lifecycle_stage,lifecycle_stage_id FROM qcid_assessments WHERE assessment_id=?",
                ("qca_legacy",),
            ).fetchone()
        self.assertEqual(version, "2")
        self.assertEqual(row, ("DISCOVERY", None))
        new_assessment = migrated.record_assessment(
            project_id=legacy_project.project_id, lifecycle_stage="legacy-label",
            lifecycle_stage_id="DEFINICION", artifact_ref="requirement:new",
            evidence={"requirements": ["R1"]}, assessor_id="new-assessor",
        )
        self.assertEqual(new_assessment.lifecycle_stage_id, "DEFINICION")


    def test_unsupported_schema_version_does_not_leave_partial_migration(self):
        legacy_database = Path(self.temp.name) / "unsupported-scc.sqlite3"
        legacy_core = SQLiteStore(legacy_database)
        legacy_core.create_project("Unsupported QCID schema project")
        with sqlite3.connect(legacy_database) as conn:
            conn.execute("CREATE TABLE qcid_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            conn.execute("INSERT INTO qcid_meta(key,value) VALUES('schema_version','99')")
            conn.execute("""CREATE TABLE qcid_assessments (
                assessment_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL REFERENCES projects(project_id),
                lifecycle_stage TEXT NOT NULL,
                artifact_ref TEXT NOT NULL,
                artifact_digest TEXT NOT NULL,
                assessor_id TEXT NOT NULL,
                created_at TEXT NOT NULL
            )""")
        with self.assertRaisesRegex(RuntimeError, "Unsupported QCID schema 99"):
            QualityDirectorStore(legacy_database)
        with sqlite3.connect(legacy_database) as conn:
            columns = {row[1] for row in conn.execute("PRAGMA table_info(qcid_assessments)")}
            version = conn.execute(
                "SELECT value FROM qcid_meta WHERE key='schema_version'"
            ).fetchone()[0]
        self.assertNotIn("lifecycle_stage_id", columns)
        self.assertEqual(version, "99")


    def test_reconciled_execution_assessment_is_idempotent_and_rejects_conflicting_replay(self):
        from unittest.mock import patch

        proof = {
            "project_id": self.project.project_id,
            "evidence_digest": "a" * 64,
        }
        with patch(
            "scc_core.budget_ledger.BudgetLedger.get_verified_execution_proof",
            return_value=proof,
        ):
            first = self.qcid.record_reconciled_execution_assessment(
                intent_id="intent-e2e-001",
                lifecycle_stage="EXECUTION_RESULT",
                lifecycle_stage_id="EJECUCION",
                assessor_id="quality-assessor",
            )
            replay = self.qcid.record_reconciled_execution_assessment(
                intent_id="intent-e2e-001",
                lifecycle_stage="different-display-label",
                lifecycle_stage_id="EJECUCION",
                assessor_id="quality-assessor",
            )
            self.assertEqual(replay, first)
            self.assertEqual(first.artifact_digest, "a" * 64)
            with self.assertRaisesRegex(ConflictError, "assessor"):
                self.qcid.record_reconciled_execution_assessment(
                    intent_id="intent-e2e-001",
                    lifecycle_stage="EXECUTION_RESULT",
                    lifecycle_stage_id="EJECUCION",
                    assessor_id="different-assessor",
                )

        with sqlite3.connect(self.database) as conn:
            count = conn.execute(
                """SELECT COUNT(*) FROM qcid_assessments
                   WHERE project_id=? AND artifact_ref=?""",
                (self.project.project_id, "cayu-evidence:intent-e2e-001"),
            ).fetchone()[0]
        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()


    def test_execution_evidence_bundle_is_read_only_and_task_scoped(self):
        core_task = self.core.create_task(self.project.project_id, "CAYU execution")
        event = {
            "id": "qcid-event-1", "session_id": "qcid-session-1",
            "type": "task.completed", "payload": {"result": "verified"},
        }
        self.core.project_cayu_event(
            runtime_execution_id="qcid-runtime-1", session_id="qcid-session-1",
            sequence=1, event_id="qcid-event-1",
            project_id=self.project.project_id, task_id=core_task.task_id,
            event=event,
        )
        bundle = self.qcid.execution_evidence_bundle(
            project_id=self.project.project_id,
            task_id=core_task.task_id,
            gate="SUPERVISION_VERIFICACION",
        )
        self.assertEqual(bundle["project_id"], self.project.project_id)
        self.assertEqual(bundle["task_id"], core_task.task_id)
        self.assertEqual(bundle["observations"][0]["event"], event)
        self.assertEqual(bundle["observations"][0]["stage_status"], "UNMAPPED")
        self.assertIsNone(bundle["observations"][0]["lifecycle_stage_id"])
        self.assertEqual(bundle["gate_assessment"].status, "REVIEW_REQUIRED")
        self.assertFalse(bundle["assessment_created"])
        with self.assertRaises(ValidationError):
            self.qcid.execution_evidence_bundle(
                project_id=self.project.project_id,
                task_id=core_task.task_id,
                gate="SUPERVISION_VERIFICACION",
                limit=0,
            )


    def test_execution_evidence_stage_requires_explicit_canonical_identity(self):
        task = self.core.create_task(self.project.project_id, "Stage evidence")
        event = {
            "id": "stage-event-1", "session_id": "stage-session-1",
            "type": "task.completed",
            "payload": {"lifecycle_stage_id": "EJECUCION", "result": "done"},
        }
        self.core.project_cayu_event(
            runtime_execution_id="stage-runtime-1", session_id="stage-session-1",
            sequence=1, event_id="stage-event-1", project_id=self.project.project_id,
            task_id=task.task_id, event=event,
        )
        bundle = self.qcid.execution_evidence_bundle(
            project_id=self.project.project_id, task_id=task.task_id, gate="EJECUCION",
        )
        observation = bundle["observations"][0]
        self.assertEqual(observation["stage_status"], "EXPLICIT")
        self.assertEqual(observation["lifecycle_stage_id"], "EJECUCION")
        self.assertFalse(bundle["assessment_created"])

    def test_execution_evidence_rejects_unknown_explicit_stage(self):
        task = self.core.create_task(self.project.project_id, "Invalid stage evidence")
        event = {
            "id": "stage-event-invalid", "session_id": "stage-session-invalid",
            "type": "task.completed",
            "payload": {"lifecycle_stage_id": "STAGE_99"},
        }
        self.core.project_cayu_event(
            runtime_execution_id="stage-runtime-invalid", session_id="stage-session-invalid",
            sequence=1, event_id="stage-event-invalid", project_id=self.project.project_id,
            task_id=task.task_id, event=event,
        )
        with self.assertRaisesRegex(ValidationError, "nine canonical lifecycle stage IDs"):
            self.qcid.execution_evidence_bundle(
                project_id=self.project.project_id, task_id=task.task_id, gate="EJECUCION",
            )

    def test_require_independent_pass_matches_exact_project_artifact_and_digest(self):
        evidence = {"receipt_ref": "receipt:v2:task-17", "snapshot_digest": "a" * 64}
        assessment = self.qcid.record_assessment(
            project_id=self.project.project_id,
            lifecycle_stage="EXECUTION_VERIFICATION",
            artifact_ref="cayu-evidence:intent-17",
            evidence=evidence,
            assessor_id="execution-assessor",
        )
        verification_id = self.qcid.record_independent_verification(
            assessment_id=assessment.assessment_id,
            verifier_id="independent-qcid-reviewer",
            artifact_digest=assessment.artifact_digest,
            result="PASS",
            rationale="Exact CAYU evidence digest independently reviewed",
        )
        verified = self.qcid.require_independent_pass(
            assessment_id=assessment.assessment_id,
            project_id=self.project.project_id,
            artifact_ref="cayu-evidence:intent-17",
            artifact_digest=assessment.artifact_digest,
            verifier_id="independent-qcid-reviewer",
        )
        self.assertEqual(verified["verification_id"], verification_id)
        self.assertEqual(verified["result"], "PASS")
        with self.assertRaisesRegex(NotFoundError, "not found"):
            self.qcid.require_independent_pass(
                assessment_id=assessment.assessment_id,
                project_id="another-project",
                artifact_ref="cayu-evidence:intent-17",
                artifact_digest=assessment.artifact_digest,
                verifier_id="independent-qcid-reviewer",
            )
        with self.assertRaisesRegex(Exception, "not found"):
            self.qcid.require_independent_pass(
                assessment_id=assessment.assessment_id,
                project_id=self.project.project_id,
                artifact_ref="cayu-evidence:other-intent",
                artifact_digest=assessment.artifact_digest,
                verifier_id="independent-qcid-reviewer",
            )

    def test_require_independent_pass_rejects_failed_qcid_verification(self):
        assessment = self.qcid.record_assessment(
            project_id=self.project.project_id,
            lifecycle_stage="EXECUTION_VERIFICATION",
            artifact_ref="cayu-evidence:intent-failed",
            evidence={"receipt_ref": "receipt:v2:failed-task"},
            assessor_id="execution-assessor",
        )
        self.qcid.record_independent_verification(
            assessment_id=assessment.assessment_id,
            verifier_id="independent-qcid-reviewer",
            artifact_digest=assessment.artifact_digest,
            result="FAIL",
            rationale="Receipt evidence mismatch",
        )
        with self.assertRaisesRegex(ConflictError, "did not PASS"):
            self.qcid.require_independent_pass(
                assessment_id=assessment.assessment_id,
                project_id=self.project.project_id,
                artifact_ref="cayu-evidence:intent-failed",
                artifact_digest=assessment.artifact_digest,
                verifier_id="independent-qcid-reviewer",
            )
