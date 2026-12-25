from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scc_core.errors import AuthorizationError, ConflictError, ValidationError
from scc_core.execution_governance import ExecutionGovernanceStore
from scc_core.planning import PlannedTask
from scc_core.project_director import ProjectDirectorStore
from scc_core.specialist_assignments import SpecialistAssignmentStore
from scc_core.store import SQLiteStore


class SpecialistAssignmentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "scc.sqlite3"
        self.core = SQLiteStore(self.database)
        self.project = self.core.create_project("Specialist assignment test")
        self.task = self.core.create_task(self.project.project_id, "Design API")
        director = ProjectDirectorStore(self.database)
        objective = director.create_objective(self.project.project_id, "Deliver API")
        draft = director.create_plan_revision(objective.objective_id, [
            PlannedTask(self.task.task_id)
        ])
        self.plan = director.publish_plan_revision(draft.plan_id)
        self.governance = ExecutionGovernanceStore(self.database)
        self.assignments = SpecialistAssignmentStore(self.database)

    def tearDown(self):
        self.temp.cleanup()

    def authorize(self, decision="ALLOW", expires=None):
        return self.governance.authorize(
            project_id=self.project.project_id, plan_id=self.plan.plan_id,
            task_id=self.task.task_id, principal_id="scc:approver-7",
            decision=decision, policy_version="policy-v1", limits={},
            expires_at=expires or (
                datetime.now(timezone.utc) + timedelta(minutes=5)
            ).isoformat(),
            request_digest="request-digest",
        )

    def payload(self, authorization_id):
        return dict(
            authorization_id=authorization_id,
            specialist_agent_id="sdlc.software_engineer",
            catalog_version="opc-2026.12",
            prompt_manifest_id="pm-123",
            prompt_manifest_digest_sha256="a" * 64,
            context_digest_sha256="b" * 64,
            policy_ref="scc-policy:project",
            tools_ref="cayu-tools:limited",
        )

    def test_assignment_requires_live_allow_authorization(self):
        denied = self.authorize("DENY")
        with self.assertRaises(AuthorizationError):
            self.assignments.approve_assignment(**self.payload(denied.authorization_id))
        expired = self.authorize(
            expires=(datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        )
        with self.assertRaises(AuthorizationError):
            self.assignments.approve_assignment(**self.payload(expired.authorization_id))

    def test_assignment_binds_exact_project_plan_task_and_authorizing_principal(self):
        auth = self.authorize()
        record = self.assignments.approve_assignment(**self.payload(auth.authorization_id))
        self.assertEqual(record.project_id, self.project.project_id)
        self.assertEqual(record.plan_id, self.plan.plan_id)
        self.assertEqual(record.task_id, self.task.task_id)
        self.assertEqual(record.authorizing_principal_id, "scc:approver-7")
        self.assertEqual(record.specialist_agent_id, "sdlc.software_engineer")
        self.assertEqual(record.prompt_manifest_digest_sha256, "a" * 64)
        self.assertEqual(
            self.assignments.get_for_task(
                self.project.project_id, self.plan.plan_id, self.task.task_id
            ),
            record,
        )

    def test_replay_is_idempotent_but_assignment_conflict_is_rejected(self):
        auth = self.authorize()
        first = self.assignments.approve_assignment(**self.payload(auth.authorization_id))
        replay = self.assignments.approve_assignment(**self.payload(auth.authorization_id))
        self.assertEqual(first, replay)
        conflict = self.payload(auth.authorization_id)
        conflict["specialist_agent_id"] = "sdlc.security"
        with self.assertRaises(ConflictError):
            self.assignments.approve_assignment(**conflict)

    def test_digest_format_is_validated(self):
        auth = self.authorize()
        payload = self.payload(auth.authorization_id)
        payload["prompt_manifest_digest_sha256"] = "not-a-digest"
        with self.assertRaises(ValidationError):
            self.assignments.approve_assignment(**payload)

    def test_assignment_is_append_only(self):
        auth = self.authorize()
        record = self.assignments.approve_assignment(**self.payload(auth.authorization_id))
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            with sqlite3.connect(self.database) as conn:
                conn.execute(
                    "UPDATE specialist_assignments SET specialist_agent_id=? WHERE assignment_id=?",
                    ("sdlc.security", record.assignment_id),
                )
        with self.assertRaises(sqlite3.IntegrityError):
            with sqlite3.connect(self.database) as conn:
                conn.execute(
                    "DELETE FROM specialist_assignments WHERE assignment_id=?",
                    (record.assignment_id,),
                )


if __name__ == "__main__":
    unittest.main()
