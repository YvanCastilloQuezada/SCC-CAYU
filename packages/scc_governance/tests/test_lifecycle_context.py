from __future__ import annotations

import tempfile
import unittest
import hashlib
import json
import sqlite3
from pathlib import Path

from scc_core.copilot_memory import CopilotMemoryStore
from scc_core.errors import ValidationError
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


    def test_resolves_digest_verified_route_and_stage_eight_phase(self):
        database = Path(self.temp.name) / "scc.sqlite3"
        phases = [
            "RECEPCION_NECESIDAD", "DISCOVERY_PRODUCTO", "PREFACTIBILIDAD",
            "FACTIBILIDAD", "DECISION_INVERSION_SCC",
            "DEFINICION_PRODUCTO_REQUISITOS", "SEGURIDAD_INTEGRACION_PRUEBAS",
            "SEGURIDAD_INTEGRACION_PRUEBAS", "REVISION_FORMAL_DISENO",
            "ESPECIFICACION_LINEA_BASE", "AUTORIZACION_SCC_EJECUCION_CAYU",
            "VERIFICACION_ACEPTACION_OPERACION",
        ]
        content = {
            "project_id": self.project.project_id, "request_id": "request-001",
            "lifecycle_route": "A", "status": "ROUTE_SELECTED", "lifecycle_phases": phases,
        }
        encoded = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        with sqlite3.connect(database) as db:
            db.execute("""CREATE TABLE scc_project_intakes (
                project_id TEXT NOT NULL, request_id TEXT NOT NULL,
                lifecycle_route TEXT NOT NULL, status TEXT NOT NULL,
                content_json TEXT NOT NULL, content_digest_sha256 TEXT NOT NULL
            )""")
            db.execute("INSERT INTO scc_project_intakes VALUES(?,?,?,?,?,?)", (
                self.project.project_id, "request-001", "A", "ROUTE_SELECTED", encoded, digest,
            ))
        route = self.assembler.resolve_preparation_route(
            database, project_id=self.project.project_id, request_id="request-001",
        )
        self.assertEqual(route, {
            "route_id": "A", "route_phase_id": "ESPECIFICACION_LINEA_BASE",
            "enterprise_stage": 8,
        })
        context = self.assemble(route_context=route)
        self.assertEqual(context.route_id, "A")
        self.assertEqual(context.route_phase_id, "ESPECIFICACION_LINEA_BASE")
        self.assertEqual(context.enterprise_stage, 8)
        self.assertEqual(context.to_dict()["route_phase_id"], "ESPECIFICACION_LINEA_BASE")

    def test_rejects_tampered_persisted_route_intake(self):
        database = Path(self.temp.name) / "scc.sqlite3"
        content = {
            "project_id": self.project.project_id, "request_id": "request-001",
            "lifecycle_route": "A", "status": "ROUTE_SELECTED",
            "lifecycle_phases": ["ESPECIFICACION_LINEA_BASE"],
        }
        encoded = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        with sqlite3.connect(database) as db:
            db.execute("""CREATE TABLE scc_project_intakes (
                project_id TEXT NOT NULL, request_id TEXT NOT NULL,
                lifecycle_route TEXT NOT NULL, status TEXT NOT NULL,
                content_json TEXT NOT NULL, content_digest_sha256 TEXT NOT NULL
            )""")
            db.execute("INSERT INTO scc_project_intakes VALUES(?,?,?,?,?,?)", (
                self.project.project_id, "request-001", "A", "ROUTE_SELECTED", encoded, "0" * 64,
            ))
        with self.assertRaisesRegex(LifecycleContextError, "digest is invalid"):
            self.assembler.resolve_preparation_route(
                database, project_id=self.project.project_id, request_id="request-001",
            )

    def test_resolves_route_a_progress_from_canonical_phase_ledger(self):
        database = Path(self.temp.name) / "scc.sqlite3"
        with sqlite3.connect(database) as db:
            db.execute("""CREATE TABLE route_a_phase_records (
                project_id TEXT NOT NULL, request_id TEXT NOT NULL, phase_id TEXT NOT NULL,
                route TEXT NOT NULL, state TEXT NOT NULL, digest_sha256 TEXT NOT NULL,
                decided_by TEXT NOT NULL, decided_at TEXT NOT NULL,
                PRIMARY KEY(project_id, request_id, phase_id)
            )""")
            for index in range(1, 4):
                db.execute(
                    "INSERT INTO route_a_phase_records VALUES(?,?,?,?,?,?,?,?)",
                    (self.project.project_id, "request-001", f"A{index}", "ROUTE_A",
                     "ACCEPTED", f"{index:064x}", "scc-reviewer", f"2026-12-28T00:0{index}:00+00:00"),
                )
        progress = self.assembler.resolve_route_progress(
            database, project_id=self.project.project_id,
            request_id="request-001", route="A",
        )
        self.assertEqual(progress["phase_count"], 12)
        self.assertEqual(progress["accepted_count"], 3)
        self.assertEqual(progress["next_phase_id"], "A4")
        self.assertEqual(progress["status"], "IN_PROGRESS")
        self.assertEqual(len(progress["progress_digest"]), 64)

    def test_resolves_route_b_progress_only_after_bound_scc_acceptance(self):
        database = Path(self.temp.name) / "scc.sqlite3"
        dossier_body = {
            "project_id": self.project.project_id, "request_id": "request-001",
            "stage": 1, "status": "READY_FOR_SCC_REVIEW",
        }
        dossier_digest = LifecycleContextAssembler._digest(dossier_body)
        dossier = {**dossier_body, "digest_sha256": dossier_digest}
        review_body = {
            "review_id": "b-review-1",
            "project_id": self.project.project_id, "request_id": "request-001",
            "stage": 1, "dossier_digest_sha256": dossier_digest,
            "decision": "ACCEPTED",
        }
        review_digest = LifecycleContextAssembler._digest(review_body)
        review = {**review_body, "digest_sha256": review_digest}
        with sqlite3.connect(database) as db:
            db.executescript("""
                CREATE TABLE route_b_dossiers (
                    dossier_id TEXT PRIMARY KEY, project_id TEXT, request_id TEXT,
                    stage INTEGER, digest_sha256 TEXT, content_json TEXT, created_at TEXT
                );
                CREATE TABLE route_b_reviews (
                    review_id TEXT PRIMARY KEY, dossier_id TEXT, project_id TEXT,
                    request_id TEXT, stage INTEGER, dossier_digest_sha256 TEXT,
                    review_digest_sha256 TEXT, content_json TEXT, created_at TEXT
                );
                CREATE TABLE route_b_review_decision_bindings (
                    review_id TEXT PRIMARY KEY, decision_id TEXT UNIQUE,
                    decision_record_digest_sha256 TEXT, created_at TEXT
                );
                CREATE TABLE governance_decisions (
                    decision_id TEXT PRIMARY KEY, idempotency_key TEXT, project_id TEXT,
                    request_id TEXT, route TEXT, stage INTEGER, dossier_digest_sha256 TEXT,
                    decision TEXT, rationale TEXT, actor_id TEXT, actor_type TEXT,
                    created_at TEXT, record_digest_sha256 TEXT
                );
                CREATE TABLE lifecycle_transitions (
                    transition_id TEXT PRIMARY KEY, idempotency_key TEXT, decision_id TEXT,
                    project_id TEXT, request_id TEXT, route TEXT, stage INTEGER,
                    dossier_digest_sha256 TEXT, approval_record_digest_sha256 TEXT,
                    actor_id TEXT, created_at TEXT, transition_digest_sha256 TEXT
                );
            """)
            db.execute(
                "INSERT INTO route_b_dossiers VALUES(?,?,?,?,?,?,?)",
                ("b-dossier-1", self.project.project_id, "request-001", 1,
                 dossier_digest, json.dumps(dossier, sort_keys=True, separators=(",", ":")), "2026-12-28T00:00:00+00:00"),
            )
            db.execute(
                "INSERT INTO route_b_reviews VALUES(?,?,?,?,?,?,?,?,?)",
                ("b-review-1", "b-dossier-1", self.project.project_id, "request-001", 1,
                 dossier_digest, review_digest,
                 json.dumps(review, sort_keys=True, separators=(",", ":")), "2026-12-28T00:01:00+00:00"),
            )
        pending = self.assembler.resolve_route_progress(
            database, project_id=self.project.project_id,
            request_id="request-001", route="B",
        )
        self.assertEqual(pending["accepted_count"], 0)
        self.assertEqual(pending["phases"][0]["state"], "PENDING_SCC_ACCEPTANCE")
        with sqlite3.connect(database) as db:
            decision_body = {
                "decision_id": "decision-1", "idempotency_key": "decision-key-b1",
                "project_id": self.project.project_id, "request_id": "request-001",
                "route": "B", "stage": 1, "dossier_digest_sha256": dossier_digest,
                "decision": "APPROVED", "rationale": "accept exact B1 dossier",
                "actor_id": "human-reviewer", "actor_type": "HUMAN",
                "created_at": "2026-12-28T00:02:00+00:00",
            }
            decision_digest = LifecycleContextAssembler._digest(decision_body)
            db.execute(
                "INSERT INTO governance_decisions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (*decision_body.values(), decision_digest),
            )
            transition_body = {
                "transition_id": "transition-b1", "idempotency_key": "transition-key-b1",
                "decision_id": "decision-1", "project_id": self.project.project_id,
                "request_id": "request-001", "route": "B", "stage": 1,
                "dossier_digest_sha256": dossier_digest,
                "approval_record_digest_sha256": decision_digest,
                "actor_id": "human-reviewer", "created_at": "2026-12-28T00:03:00+00:00",
            }
            transition_digest = LifecycleContextAssembler._digest(transition_body)
            db.execute(
                "INSERT INTO lifecycle_transitions VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (*transition_body.values(), transition_digest),
            )
            db.execute(
                "INSERT INTO route_b_review_decision_bindings VALUES(?,?,?,?)",
                ("b-review-1", "decision-1", decision_digest, "2026-12-28T00:02:00+00:00"),
            )
        accepted = self.assembler.resolve_route_progress(
            database, project_id=self.project.project_id,
            request_id="request-001", route="B",
        )
        self.assertEqual(accepted["accepted_count"], 1)
        self.assertEqual(accepted["next_phase_id"], "B2")
        self.assertEqual(accepted["phases"][0]["decision_id"], "decision-1")

    def test_binds_verified_route_progress_into_lifecycle_context_digest(self):
        database = Path(self.temp.name) / "scc.sqlite3"
        with sqlite3.connect(database) as db:
            db.execute("""CREATE TABLE route_a_phase_records (
                project_id TEXT NOT NULL, request_id TEXT NOT NULL, phase_id TEXT NOT NULL,
                route TEXT NOT NULL, state TEXT NOT NULL, digest_sha256 TEXT NOT NULL,
                decided_by TEXT NOT NULL, decided_at TEXT NOT NULL,
                PRIMARY KEY(project_id, request_id, phase_id)
            )""")
            db.execute(
                "INSERT INTO route_a_phase_records VALUES(?,?,?,?,?,?,?,?)",
                (self.project.project_id, "request-001", "A1", "ROUTE_A",
                 "ACCEPTED", "a" * 64, "scc-reviewer", "2026-12-28T00:00:00+00:00"),
            )
        progress = self.assembler.resolve_route_progress(
            database, project_id=self.project.project_id,
            request_id="request-001", route="A",
        )
        route_context = {
            "route_id": "A", "route_phase_id": "ESPECIFICACION_LINEA_BASE",
            "enterprise_stage": 8,
        }
        context = self.assemble(route_context=route_context, route_progress=progress)
        self.assertEqual(context.route_progress["accepted_count"], 1)
        self.assertEqual(context.to_dict()["route_progress"]["progress_digest"], progress["progress_digest"])
        without_progress = self.assemble(route_context=route_context)
        self.assertNotEqual(context.context_digest, without_progress.context_digest)

    def test_resolves_route_c_progress_only_after_bound_scc_acceptance(self):
        database = Path(self.temp.name) / "scc.sqlite3"
        dossier_body = {
            "project_id": self.project.project_id, "request_id": "request-001",
            "stage": 1, "status": "READY_FOR_SCC_REVIEW",
        }
        dossier_digest = LifecycleContextAssembler._digest(dossier_body)
        dossier = {**dossier_body, "digest_sha256": dossier_digest}
        review_body = {
            "review_id": "c-review-1",
            "project_id": self.project.project_id, "request_id": "request-001",
            "stage": 1, "dossier_digest_sha256": dossier_digest,
            "decision": "ACCEPTED",
        }
        review_digest = LifecycleContextAssembler._digest(review_body)
        review = {**review_body, "digest_sha256": review_digest}
        with sqlite3.connect(database) as db:
            db.executescript("""
                CREATE TABLE route_c_dossiers (
                    dossier_id TEXT PRIMARY KEY, project_id TEXT, request_id TEXT,
                    stage INTEGER, digest_sha256 TEXT, content_json TEXT, created_at TEXT
                );
                CREATE TABLE route_c_reviews (
                    review_id TEXT PRIMARY KEY, dossier_id TEXT, project_id TEXT,
                    request_id TEXT, stage INTEGER, dossier_digest_sha256 TEXT,
                    review_digest_sha256 TEXT, content_json TEXT, created_at TEXT
                );
                CREATE TABLE route_c_review_decision_bindings (
                    review_id TEXT PRIMARY KEY, decision_id TEXT UNIQUE,
                    decision_record_digest_sha256 TEXT, created_at TEXT
                );
                CREATE TABLE governance_decisions (
                    decision_id TEXT PRIMARY KEY, idempotency_key TEXT, project_id TEXT,
                    request_id TEXT, route TEXT, stage INTEGER, dossier_digest_sha256 TEXT,
                    decision TEXT, rationale TEXT, actor_id TEXT, actor_type TEXT,
                    created_at TEXT, record_digest_sha256 TEXT
                );
                CREATE TABLE lifecycle_transitions (
                    transition_id TEXT PRIMARY KEY, idempotency_key TEXT, decision_id TEXT,
                    project_id TEXT, request_id TEXT, route TEXT, stage INTEGER,
                    dossier_digest_sha256 TEXT, approval_record_digest_sha256 TEXT,
                    actor_id TEXT, created_at TEXT, transition_digest_sha256 TEXT
                );
            """)
            db.execute(
                "INSERT INTO route_c_dossiers VALUES(?,?,?,?,?,?,?)",
                ("c-dossier-1", self.project.project_id, "request-001", 1,
                 dossier_digest, json.dumps(dossier, sort_keys=True, separators=(",", ":")), "2026-12-28T00:00:00+00:00"),
            )
            db.execute(
                "INSERT INTO route_c_reviews VALUES(?,?,?,?,?,?,?,?,?)",
                ("c-review-1", "c-dossier-1", self.project.project_id, "request-001", 1,
                 dossier_digest, review_digest,
                 json.dumps(review, sort_keys=True, separators=(",", ":")), "2026-12-28T00:01:00+00:00"),
            )
            decision_body = {
                "decision_id": "decision-c-1", "idempotency_key": "decision-key-c1",
                "project_id": self.project.project_id, "request_id": "request-001",
                "route": "C", "stage": 1, "dossier_digest_sha256": dossier_digest,
                "decision": "APPROVED", "rationale": "accept exact C1 dossier",
                "actor_id": "human-reviewer", "actor_type": "HUMAN",
                "created_at": "2026-12-28T00:02:00+00:00",
            }
            decision_digest = LifecycleContextAssembler._digest(decision_body)
            db.execute(
                "INSERT INTO governance_decisions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (*decision_body.values(), decision_digest),
            )
            transition_body = {
                "transition_id": "transition-c1", "idempotency_key": "transition-key-c1",
                "decision_id": "decision-c-1", "project_id": self.project.project_id,
                "request_id": "request-001", "route": "C", "stage": 1,
                "dossier_digest_sha256": dossier_digest,
                "approval_record_digest_sha256": decision_digest,
                "actor_id": "human-reviewer", "created_at": "2026-12-28T00:03:00+00:00",
            }
            transition_digest = LifecycleContextAssembler._digest(transition_body)
            db.execute(
                "INSERT INTO lifecycle_transitions VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (*transition_body.values(), transition_digest),
            )
            db.execute(
                "INSERT INTO route_c_review_decision_bindings VALUES(?,?,?,?)",
                ("c-review-1", "decision-c-1", decision_digest, "2026-12-28T00:02:00+00:00"),
            )
        progress = self.assembler.resolve_route_progress(
            database, project_id=self.project.project_id,
            request_id="request-001", route="C",
        )
        self.assertEqual(progress["phase_count"], 12)
        self.assertEqual(progress["accepted_count"], 1)
        self.assertEqual(progress["next_phase_id"], "C2")
        self.assertEqual(progress["phases"][0]["decision_id"], "decision-c-1")

    def test_rejects_route_progress_from_another_request(self):
        progress = {
            "schema_version": 1, "project_id": self.project.project_id,
            "request_id": "another-request", "route_id": "A",
            "phase_count": 12, "accepted_count": 0, "next_phase_id": "A1",
            "status": "IN_PROGRESS", "phases": [],
        }
        progress["progress_digest"] = self.assembler._digest(progress)
        with self.assertRaisesRegex(LifecycleContextError, "scope is invalid"):
            self.assemble(
                route_context={"route_id": "A", "route_phase_id": "ESPECIFICACION_LINEA_BASE", "enterprise_stage": 8},
                route_progress=progress,
            )

    def test_route_context_is_part_of_the_assembled_digest(self):
        without_route = self.assemble()
        with_route = self.assemble(route_context={
            "route_id": "B", "route_phase_id": "ARQUITECTURA_PLAN_OBJETIVO",
            "enterprise_stage": 8,
        })
        self.assertNotEqual(without_route.context_digest, with_route.context_digest)


    def _seed_route_a_specification_scope(self, accepted_through: int):
        database = Path(self.temp.name) / "scc.sqlite3"
        phase_names = [
            "RECEPCION_NECESIDAD", "DISCOVERY_PRODUCTO", "PREFACTIBILIDAD",
            "FACTIBILIDAD", "DECISION_INVERSION_SCC",
            "DEFINICION_PRODUCTO_REQUISITOS", "DISENO_UX_UI_ARQUITECTURA",
            "SEGURIDAD_INTEGRACION_PRUEBAS", "REVISION_FORMAL_DISENO",
            "ESPECIFICACION_LINEA_BASE", "AUTORIZACION_SCC_EJECUCION_CAYU",
            "VERIFICACION_ACEPTACION_OPERACION",
        ]
        intake = {
            "project_id": self.project.project_id,
            "request_id": "request-001",
            "lifecycle_route": "A",
            "status": "ROUTE_SELECTED",
            "lifecycle_phases": phase_names,
        }
        encoded = json.dumps(intake, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        with sqlite3.connect(database) as db:
            db.execute("""CREATE TABLE scc_project_intakes (
                project_id TEXT NOT NULL, request_id TEXT NOT NULL,
                lifecycle_route TEXT NOT NULL, status TEXT NOT NULL,
                content_json TEXT NOT NULL, content_digest_sha256 TEXT NOT NULL
            )""")
            db.execute(
                "INSERT INTO scc_project_intakes VALUES(?,?,?,?,?,?)",
                (self.project.project_id, "request-001", "A", "ROUTE_SELECTED", encoded, digest),
            )
            db.execute("""CREATE TABLE route_a_phase_records (
                project_id TEXT NOT NULL, request_id TEXT NOT NULL, phase_id TEXT NOT NULL,
                route TEXT NOT NULL, state TEXT NOT NULL, digest_sha256 TEXT NOT NULL,
                decided_by TEXT NOT NULL, decided_at TEXT NOT NULL,
                PRIMARY KEY(project_id, request_id, phase_id)
            )""")
            for index in range(1, accepted_through + 1):
                db.execute(
                    "INSERT INTO route_a_phase_records VALUES(?,?,?,?,?,?,?,?)",
                    (
                        self.project.project_id, "request-001", f"A{index}", "ROUTE_A",
                        "ACCEPTED", f"{index:064x}", "scc-reviewer",
                        f"2026-12-28T00:{index:02d}:00+00:00",
                    ),
                )

        self.plan = self.director.create_plan_revision(
            self.objective.objective_id,
            [PlannedTask(task_id=self.task.task_id, priority=80)],
            request_id="request-001",
        )
        self.plan = self.director.publish_plan_revision(self.plan.plan_id)

    def test_assembles_digest_bound_a6_specification_context_from_scc_sources(self):
        self._seed_route_a_specification_scope(accepted_through=5)
        envelope = self.assembler.assemble_specification_context(
            principal_id="principal-owner",
            project_id=self.project.project_id,
            request_id="request-001",
            objective_id=self.objective.objective_id,
            plan_id=self.plan.plan_id,
            task_id=self.task.task_id,
            target_phase_id="A6",
        )
        self.assertEqual(envelope.contract, "scc.specification.context.v1")
        self.assertEqual(envelope.route_phase_id, "A6")
        self.assertEqual(envelope.route_phase_name, "DECISION_INVERSION_SCC")
        self.assertEqual(envelope.phase_identity, {
            "phase_id": "route_a.canonical.a6.v1",
            "sequence_id": "route_a.canonical.v1",
            "route": "A", "stage": 6, "generation": "canonical",
        })
        self.assertEqual(envelope.lifecycle_stage_id, "DEFINICION")
        self.assertEqual(envelope.lifecycle_context["plan_revision"]["plan_id"], self.plan.plan_id)
        self.assertEqual(envelope.route_progress["next_phase_id"], "A6")
        self.assertEqual(len(envelope.intake_digest_sha256), 64)
        self.assertEqual(len(envelope.context_digest), 64)
        payload = envelope.to_dict()
        claimed = payload.pop("context_digest")
        self.assertEqual(claimed, LifecycleContextAssembler._digest(payload))

    def test_a7_specification_context_requires_scc_acceptance_of_a6(self):
        self._seed_route_a_specification_scope(accepted_through=5)
        with self.assertRaisesRegex(LifecycleContextError, "next_phase_id=A6"):
            self.assembler.assemble_specification_context(
                principal_id="principal-owner",
                project_id=self.project.project_id,
                request_id="request-001",
                objective_id=self.objective.objective_id,
                plan_id=self.plan.plan_id,
                task_id=self.task.task_id,
                target_phase_id="A7",
            )

    def test_a7_specification_context_is_available_only_after_a6_acceptance(self):
        self._seed_route_a_specification_scope(accepted_through=6)
        envelope = self.assembler.assemble_specification_context(
            principal_id="principal-owner",
            project_id=self.project.project_id,
            request_id="request-001",
            objective_id=self.objective.objective_id,
            plan_id=self.plan.plan_id,
            task_id=self.task.task_id,
            target_phase_id="A7",
        )
        self.assertEqual(envelope.route_phase_id, "A7")
        self.assertEqual(envelope.route_progress["next_phase_id"], "A7")
        self.assertEqual(envelope.route_progress["accepted_count"], 6)

    def test_specification_context_rejects_unaccepted_predecessor_and_cross_request(self):
        self._seed_route_a_specification_scope(accepted_through=4)
        with self.assertRaisesRegex(LifecycleContextError, "next_phase_id=A5"):
            self.assembler.assemble_specification_context(
                principal_id="principal-owner",
                project_id=self.project.project_id,
                request_id="request-001",
                objective_id=self.objective.objective_id,
                plan_id=self.plan.plan_id,
                task_id=self.task.task_id,
                target_phase_id="A6",
            )
        with self.assertRaisesRegex(LifecycleContextError, "exactly one persisted project intake"):
            self.assembler.assemble_specification_context(
                principal_id="principal-owner",
                project_id=self.project.project_id,
                request_id="other-request",
                objective_id=self.objective.objective_id,
                plan_id=self.plan.plan_id,
                task_id=self.task.task_id,
                target_phase_id="A6",
            )

    def test_specification_context_rejects_tampered_intake_digest(self):
        self._seed_route_a_specification_scope(accepted_through=5)
        database = Path(self.temp.name) / "scc.sqlite3"
        with sqlite3.connect(database) as db:
            db.execute(
                "UPDATE scc_project_intakes SET content_digest_sha256=?",
                ("0" * 64,),
            )
        with self.assertRaisesRegex(LifecycleContextError, "intake digest is invalid"):
            self.assembler.assemble_specification_context(
                principal_id="principal-owner",
                project_id=self.project.project_id,
                request_id="request-001",
                objective_id=self.objective.objective_id,
                plan_id=self.plan.plan_id,
                task_id=self.task.task_id,
                target_phase_id="A6",
            )


    def test_specification_context_rejects_rejected_target_phase_without_replan(self):
        self._seed_route_a_specification_scope(accepted_through=5)
        database = Path(self.temp.name) / "scc.sqlite3"
        with sqlite3.connect(database) as db:
            db.execute(
                "INSERT INTO route_a_phase_records VALUES(?,?,?,?,?,?,?,?)",
                (
                    self.project.project_id, "request-001", "A6", "ROUTE_A",
                    "REJECTED", "a" * 64, "scc-reviewer",
                    "2026-12-28T01:00:00+00:00",
                ),
            )
        with self.assertRaisesRegex(LifecycleContextError, "not eligible for specification context"):
            self.assembler.assemble_specification_context(
                principal_id="principal-owner",
                project_id=self.project.project_id,
                request_id="request-001",
                objective_id=self.objective.objective_id,
                plan_id=self.plan.plan_id,
                task_id=self.task.task_id,
                target_phase_id="A6",
            )


    def test_specification_context_rejects_project_plan_reuse_for_another_request(self):
        self._seed_route_a_specification_scope(accepted_through=5)
        database = Path(self.temp.name) / "scc.sqlite3"
        phase_names = [
            "RECEPCION_NECESIDAD", "DISCOVERY_PRODUCTO", "PREFACTIBILIDAD",
            "FACTIBILIDAD", "DECISION_INVERSION_SCC",
            "DEFINICION_PRODUCTO_REQUISITOS", "DISENO_UX_UI_ARQUITECTURA",
            "SEGURIDAD_INTEGRACION_PRUEBAS", "REVISION_FORMAL_DISENO",
            "ESPECIFICACION_LINEA_BASE", "AUTORIZACION_SCC_EJECUCION_CAYU",
            "VERIFICACION_ACEPTACION_OPERACION",
        ]
        intake = {
            "project_id": self.project.project_id,
            "request_id": "request-002",
            "lifecycle_route": "A",
            "status": "ROUTE_SELECTED",
            "lifecycle_phases": phase_names,
        }
        encoded = json.dumps(intake, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        with sqlite3.connect(database) as db:
            db.execute(
                "INSERT INTO scc_project_intakes VALUES(?,?,?,?,?,?)",
                (self.project.project_id, "request-002", "A", "ROUTE_SELECTED", encoded, digest),
            )
            for index in range(1, 6):
                db.execute(
                    "INSERT INTO route_a_phase_records VALUES(?,?,?,?,?,?,?,?)",
                    (
                        self.project.project_id, "request-002", f"A{index}", "ROUTE_A",
                        "ACCEPTED", f"{index:064x}", "scc-reviewer",
                        f"2026-12-28T02:{index:02d}:00+00:00",
                    ),
                )
        with self.assertRaisesRegex(
            LifecycleContextError,
            "not bound to the exact project/request intake",
        ):
            self.assembler.assemble_specification_context(
                principal_id="principal-owner",
                project_id=self.project.project_id,
                request_id="request-002",
                objective_id=self.objective.objective_id,
                plan_id=self.plan.plan_id,
                task_id=self.task.task_id,
                target_phase_id="A6",
            )

    def test_project_director_request_scoped_plan_requires_persisted_intake(self):
        with self.assertRaisesRegex(
            ValidationError,
            "request-scoped plan requires a persisted SCC project intake",
        ):
            self.director.create_plan_revision(
                self.objective.objective_id,
                [PlannedTask(task_id=self.task.task_id, priority=80)],
                request_id="missing-request",
            )

    def test_project_director_schema_v1_migrates_request_binding_column(self):
        legacy_database = Path(self.temp.name) / "legacy-director.sqlite3"
        with sqlite3.connect(legacy_database) as db:
            db.execute("CREATE TABLE director_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            db.execute("INSERT INTO director_meta VALUES('schema_version','1')")
            db.execute("""CREATE TABLE plan_revisions (
                plan_id TEXT PRIMARY KEY,
                objective_id TEXT NOT NULL,
                project_id TEXT NOT NULL,
                revision INTEGER NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                published_at TEXT,
                ordered_task_ids_json TEXT NOT NULL,
                waves_json TEXT NOT NULL,
                dependency_count INTEGER NOT NULL
            )""")
        ProjectDirectorStore(legacy_database)
        with sqlite3.connect(legacy_database) as db:
            columns = {row[1] for row in db.execute("PRAGMA table_info(plan_revisions)")}
            version = db.execute(
                "SELECT value FROM director_meta WHERE key='schema_version'"
            ).fetchone()[0]
        self.assertIn("request_id", columns)
        self.assertEqual(version, "2")


if __name__ == "__main__":
    unittest.main()
