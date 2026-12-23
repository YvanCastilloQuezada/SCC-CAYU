from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scc_core.copilot_memory import CopilotMemoryStore
from scc_core.lifecycle_context import (
    LifecycleContextAssembler,
    LifecycleContextError,
)
from scc_core.planning import PlannedTask
from scc_core.project_director import ProjectDirectorStore
from scc_core.project_memory import ProjectMemoryStore
from scc_core.store import SQLiteStore


class LifecycleContextAssemblerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        database = Path(self.temp.name) / "scc.sqlite3"
        self.core = SQLiteStore(database)
        self.project = self.core.create_project("Context project")
        self.task = self.core.create_task(
            self.project.project_id, "Implement governed feature",
        )
        self.director = ProjectDirectorStore(database)
        self.objective = self.director.create_objective(
            self.project.project_id, "Deliver governed feature",
        )
        self.plan = self.director.create_plan_revision(
            self.objective.objective_id, [PlannedTask(self.task.task_id, priority=80)],
        )
        self.plan = self.director.publish_plan_revision(self.plan.plan_id)
        self.project_memory = ProjectMemoryStore(database)
        self.copilot_memory = CopilotMemoryStore(database)
        self.assembler = LifecycleContextAssembler(
            core=self.core, director=self.director,
            project_memory=self.project_memory,
            copilot_memory=self.copilot_memory,
        )

    def tearDown(self):
        self.temp.cleanup()

    def assemble(self, **overrides):
        values = {
            "principal_id": "principal-owner",
            "request_id": "request-001",
            "stage_id": "PREPARACION_ENCARGO",
            "project_id": self.project.project_id,
            "objective_id": self.objective.objective_id,
            "plan_id": self.plan.plan_id,
            "task_id": self.task.task_id,
        }
        values.update(overrides)
        return self.assembler.assemble(**values)

    def test_assembles_published_plan_task_and_provenance_bearing_memory(self):
        memory = self.project_memory.add_memory(
            project_id=self.project.project_id, category="DECISION",
            content="Use the existing native CAYU worker.",
            source_type="MANUAL", source_ref="decision:worker-architecture",
        )
        context = self.assemble()
        self.assertEqual(context.project["project_id"], self.project.project_id)
        self.assertEqual(context.plan_revision["plan_id"], self.plan.plan_id)
        self.assertEqual(context.current_task["task_id"], self.task.task_id)
        self.assertEqual(context.project_memory[0]["memory_id"], memory.memory_id)
        self.assertEqual(len(context.context_digest), 64)
        self.assertEqual(context.to_dict()["context_digest"], context.context_digest)

    def test_copilot_history_is_scoped_to_authenticated_principal_and_project(self):
        session = self.copilot_memory.create_session(
            principal_id="principal-owner", title="Project session",
            project_id=self.project.project_id,
        )
        self.copilot_memory.append_message(
            session_id=session.session_id, principal_id="principal-owner",
            role="user", content="Continue the approved implementation.",
        )
        context = self.assemble(copilot_session_id=session.session_id)
        self.assertEqual(context.copilot_session_id, session.session_id)
        self.assertEqual(context.copilot_history[0]["role"], "user")

    def test_rejects_copilot_session_owned_by_another_principal(self):
        session = self.copilot_memory.create_session(
            principal_id="other-principal", title="Private session",
            project_id=self.project.project_id,
        )
        with self.assertRaisesRegex(LifecycleContextError, "authenticated principal"):
            self.assemble(copilot_session_id=session.session_id)

    def test_rejects_session_from_another_project(self):
        other = self.core.create_project("Other project")
        session = self.copilot_memory.create_session(
            principal_id="principal-owner", title="Other project session",
            project_id=other.project_id,
        )
        with self.assertRaisesRegex(LifecycleContextError, "not bound"):
            self.assemble(copilot_session_id=session.session_id)

    def test_rejects_unpublished_plan_revision(self):
        draft = self.director.create_plan_revision(
            self.objective.objective_id, [PlannedTask(self.task.task_id)],
        )
        with self.assertRaisesRegex(LifecycleContextError, "PUBLISHED"):
            self.assemble(plan_id=draft.plan_id)

    def test_rejects_task_outside_exact_published_plan(self):
        other_task = self.core.create_task(self.project.project_id, "Unplanned task")
        with self.assertRaisesRegex(LifecycleContextError, "not a member"):
            self.assemble(task_id=other_task.task_id)

    def test_rejects_cross_project_plan(self):
        other = self.core.create_project("Other project")
        other_task = self.core.create_task(other.project_id, "Other task")
        other_objective = self.director.create_objective(other.project_id, "Other objective")
        other_plan = self.director.create_plan_revision(
            other_objective.objective_id, [PlannedTask(other_task.task_id)],
        )
        self.director.publish_plan_revision(other_plan.plan_id)
        with self.assertRaisesRegex(LifecycleContextError, "share project_id"):
            self.assemble(plan_id=other_plan.plan_id)

    def test_rejects_noncanonical_stage_id(self):
        with self.assertRaisesRegex(LifecycleContextError, "nine canonical"):
            self.assemble(stage_id="ROUTE_A_STAGE_5")

    def test_digest_changes_when_authoritative_memory_changes(self):
        first = self.assemble()
        self.project_memory.add_memory(
            project_id=self.project.project_id, category="FACT",
            content="The deployment remains disabled pending acceptance.",
            source_type="MANUAL", source_ref="constraint:execution-disabled",
        )
        second = self.assemble()
        self.assertNotEqual(first.context_digest, second.context_digest)


if __name__ == "__main__":
    unittest.main()
