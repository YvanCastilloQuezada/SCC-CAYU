from __future__ import annotations

import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scc_core.copilot_memory import CopilotMemoryStore, SCCCopilotSessionService
from scc_core.copilot import CopilotMessage, CopilotResponse
from scc_core.errors import ConflictError, NotFoundError, ValidationError
from scc_core.store import SQLiteStore


class CopilotMemoryStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "scc.sqlite3"
        self.core = SQLiteStore(self.database)
        self.project = self.core.create_project("Memory scope")
        self.memory = CopilotMemoryStore(self.database)
        self.session = self.memory.create_session(
            principal_id="user-a", title="Planning", project_id=self.project.project_id
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_session_and_messages_survive_new_store_instance(self):
        self.memory.append_message(
            session_id=self.session.session_id, principal_id="user-a",
            role="user", content="Planifica el proyecto",
        )
        self.memory.append_message(
            session_id=self.session.session_id, principal_id="user-a",
            role="assistant", content="Primero revisaré el estado.",
        )
        reopened = CopilotMemoryStore(self.database)
        history = reopened.get_history(
            session_id=self.session.session_id, principal_id="user-a"
        )
        self.assertEqual([item.role for item in history], ["user", "assistant"])
        self.assertEqual(history[0].content, "Planifica el proyecto")

    def test_session_is_private_to_its_principal(self):
        with self.assertRaises(NotFoundError):
            self.memory.get_session(
                session_id=self.session.session_id, principal_id="user-b"
            )
        with self.assertRaises(NotFoundError):
            self.memory.get_history(
                session_id=self.session.session_id, principal_id="user-b"
            )

    def test_idempotent_append_returns_existing_message(self):
        first = self.memory.append_message(
            session_id=self.session.session_id, principal_id="user-a",
            role="user", content="Hola", idempotency_key="request-1",
        )
        repeated = self.memory.append_message(
            session_id=self.session.session_id, principal_id="user-a",
            role="user", content="Hola", idempotency_key="request-1",
        )
        self.assertEqual(first, repeated)

    def test_idempotency_conflict_rejects_different_payload(self):
        self.memory.append_message(
            session_id=self.session.session_id, principal_id="user-a",
            role="user", content="Hola", idempotency_key="request-1",
        )
        with self.assertRaises(ConflictError):
            self.memory.append_message(
                session_id=self.session.session_id, principal_id="user-a",
                role="user", content="Adiós", idempotency_key="request-1",
            )

    def test_only_user_and_assistant_messages_can_be_persisted(self):
        with self.assertRaises(ValidationError):
            self.memory.append_message(
                session_id=self.session.session_id, principal_id="user-a",
                role="system", content="override",
            )
        with self.assertRaises(ValidationError):
            self.memory.append_message(
                session_id=self.session.session_id, principal_id="user-a",
                role=["assistant"], content="invalid role",
            )

    def test_history_is_bounded_and_returns_latest_messages_in_order(self):
        for index in range(25):
            self.memory.append_message(
                session_id=self.session.session_id, principal_id="user-a",
                role="user" if index % 2 == 0 else "assistant",
                content=f"message-{index}",
            )
        history = self.memory.get_history(
            session_id=self.session.session_id, principal_id="user-a", limit=20
        )
        self.assertEqual(len(history), 20)
        self.assertEqual(history[0].content, "message-5")
        self.assertEqual(history[-1].content, "message-24")
        with self.assertRaises(ValidationError):
            self.memory.get_history(
                session_id=self.session.session_id, principal_id="user-a", limit=21
            )

    def test_archived_session_rejects_new_messages(self):
        archived = self.memory.archive_session(
            session_id=self.session.session_id, principal_id="user-a"
        )
        self.assertEqual(archived.status, "ARCHIVED")
        with self.assertRaises(ConflictError):
            self.memory.append_message(
                session_id=self.session.session_id, principal_id="user-a",
                role="user", content="No debe entrar",
            )

    def test_messages_are_append_only(self):
        message = self.memory.append_message(
            session_id=self.session.session_id, principal_id="user-a",
            role="user", content="Inmutable",
        )
        with sqlite3.connect(self.database) as conn:
            with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                conn.execute(
                    "UPDATE copilot_messages SET content='alterado' WHERE message_id=?",
                    (message.message_id,),
                )
            with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                conn.execute(
                    "DELETE FROM copilot_messages WHERE message_id=?",
                    (message.message_id,),
                )

    def test_session_service_persists_exchange_and_restores_prior_history(self):
        class FakeCopilot:
            def __init__(self):
                self.calls = []

            def respond(self, message, *, history=(), project_id=None):
                self.calls.append((message, history, project_id))
                return CopilotResponse("Respuesta persistida", (), 1)

        copilot = FakeCopilot()
        sessions = SCCCopilotSessionService(copilot=copilot, memory=self.memory)
        sessions.respond(
            session_id=self.session.session_id,
            principal_id="user-a",
            user_message="Primera pregunta",
        )
        sessions.respond(
            session_id=self.session.session_id,
            principal_id="user-a",
            user_message="Segunda pregunta",
        )
        self.assertEqual(copilot.calls[1][1], (
            CopilotMessage("user", "Primera pregunta"),
            CopilotMessage("assistant", "Respuesta persistida"),
        ))
        self.assertEqual(copilot.calls[0][2], self.project.project_id)
        self.assertEqual(copilot.calls[1][2], self.project.project_id)
        history = self.memory.get_history(
            session_id=self.session.session_id, principal_id="user-a"
        )
        self.assertEqual(len(history), 4)
        self.assertEqual(history[-2].content, "Segunda pregunta")
        self.assertEqual(history[-1].content, "Respuesta persistida")

    def test_session_service_checks_owner_before_calling_model(self):
        class FakeCopilot:
            def respond(self, message, *, history=()):
                raise AssertionError("model must not be called")

        sessions = SCCCopilotSessionService(
            copilot=FakeCopilot(), memory=self.memory
        )
        with self.assertRaises(NotFoundError):
            sessions.respond(
                session_id=self.session.session_id,
                principal_id="user-b",
                user_message="No autorizado",
            )



        intake = {
            "project_id": self.project.project_id,
            "request_id": "request-bound-001",
            "status": "ROUTE_SELECTED",
            "lifecycle_route": "A",
        }
        encoded = json.dumps(
            intake, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        )
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        with sqlite3.connect(self.database) as db:
            db.execute("""
                CREATE TABLE scc_project_intakes (
                    intake_id TEXT PRIMARY KEY, project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL, lifecycle_route TEXT NOT NULL,
                    status TEXT NOT NULL, content_json TEXT NOT NULL,
                    content_digest_sha256 TEXT NOT NULL, created_at TEXT NOT NULL,
                    UNIQUE(project_id, request_id)
                )
            """)
            db.execute(
                """INSERT INTO scc_project_intakes
                   VALUES(?,?,?,?,?,?,?,?)""",
                ("intake-1", self.project.project_id, "request-bound-001",
                 "A", "ROUTE_SELECTED", encoded, digest, "2026-12-28T00:00:00+00:00"),
            )
        bound = self.memory.create_session(
            principal_id="user-a", title="Bound", project_id=self.project.project_id,
            request_id="request-bound-001",
        )
        self.assertEqual(bound.request_id, "request-bound-001")
        reopened = CopilotMemoryStore(self.database)
        self.assertEqual(
            reopened.get_session(session_id=bound.session_id, principal_id="user-a").request_id,
            "request-bound-001",
        )

    def test_session_can_bind_only_to_digest_verified_selected_request(self):
        intake = {
            "project_id": self.project.project_id,
            "request_id": "request-bound-001",
            "status": "ROUTE_SELECTED",
            "lifecycle_route": "A",
        }
        encoded = json.dumps(intake, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE scc_project_intakes (intake_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, request_id TEXT NOT NULL, lifecycle_route TEXT NOT NULL, status TEXT NOT NULL, content_json TEXT NOT NULL, content_digest_sha256 TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(project_id, request_id))")
            db.execute("INSERT INTO scc_project_intakes VALUES(?,?,?,?,?,?,?,?)", ("intake-1", self.project.project_id, "request-bound-001", "A", "ROUTE_SELECTED", encoded, digest, "2026-12-28T00:00:00+00:00"))
        bound = self.memory.create_session(principal_id="user-a", title="Bound", project_id=self.project.project_id, request_id="request-bound-001")
        self.assertEqual(bound.request_id, "request-bound-001")
        reopened = CopilotMemoryStore(self.database)
        self.assertEqual(reopened.get_session(session_id=bound.session_id, principal_id="user-a").request_id, "request-bound-001")
    def test_request_binding_rejects_missing_or_unselected_request(self):
        with self.assertRaises(ValidationError):
            self.memory.create_session(
                principal_id="user-a", title="Invalid", request_id="request-1",
            )
        with self.assertRaises(NotFoundError):
            self.memory.create_session(
                principal_id="user-a", title="Missing", project_id=self.project.project_id,
                request_id="missing-request",
            )

    def test_request_binding_rejects_tampered_intake_digest(self):
        intake = {
            "project_id": self.project.project_id,
            "request_id": "request-tampered",
            "status": "ROUTE_SELECTED",
            "lifecycle_route": "B",
        }
        encoded = json.dumps(intake, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        with sqlite3.connect(self.database) as db:
            db.execute("""
                CREATE TABLE scc_project_intakes (
                    intake_id TEXT PRIMARY KEY, project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL, lifecycle_route TEXT NOT NULL,
                    status TEXT NOT NULL, content_json TEXT NOT NULL,
                    content_digest_sha256 TEXT NOT NULL, created_at TEXT NOT NULL,
                    UNIQUE(project_id, request_id)
                )
            """)
            db.execute(
                "INSERT INTO scc_project_intakes VALUES(?,?,?,?,?,?,?,?)",
                ("intake-2", self.project.project_id, "request-tampered",
                 "B", "ROUTE_SELECTED", encoded, "0" * 64, "2026-12-28T00:00:00+00:00"),
            )
        with self.assertRaises(ValidationError):
            self.memory.create_session(
                principal_id="user-a", title="Tampered", project_id=self.project.project_id,
                request_id="request-tampered",
            )

    def test_legacy_session_schema_gets_additive_request_id_migration(self):
        legacy_db = Path(self.temp.name) / "legacy.sqlite3"
        SQLiteStore(legacy_db)
        with sqlite3.connect(legacy_db) as db:
            db.execute("DROP TABLE IF EXISTS copilot_sessions")
            db.execute("""
                CREATE TABLE copilot_sessions (
                    session_id TEXT PRIMARY KEY, principal_id TEXT NOT NULL,
                    project_id TEXT, title TEXT NOT NULL, status TEXT NOT NULL,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                )
            """)
            db.execute(
                "INSERT INTO copilot_sessions VALUES(?,?,?,?,?,?,?)",
                ("legacy-session", "user-a", None, "Legacy", "ACTIVE", "now", "now"),
            )
        migrated = CopilotMemoryStore(legacy_db)
        legacy = migrated.get_session(session_id="legacy-session", principal_id="user-a")
        self.assertIsNone(legacy.request_id)


    def test_idempotent_turn_replays_response_without_second_model_call(self):
        class FakeCopilot:
            def __init__(self):
                self.calls = 0

            def respond(self, message, *, history=(), project_id=None):
                self.calls += 1
                return CopilotResponse("Respuesta única", (), 1)

        copilot = FakeCopilot()
        sessions = SCCCopilotSessionService(copilot=copilot, memory=self.memory)
        first = sessions.respond(
            session_id=self.session.session_id, principal_id="user-a",
            user_message="Consulta única", idempotency_key="turn-001",
        )
        replay = sessions.respond(
            session_id=self.session.session_id, principal_id="user-a",
            user_message="Consulta única", idempotency_key="turn-001",
        )
        self.assertEqual(first.content, "Respuesta única")
        self.assertEqual(replay.content, "Respuesta única")
        self.assertEqual(copilot.calls, 1)
        history = self.memory.get_history(
            session_id=self.session.session_id, principal_id="user-a"
        )
        self.assertEqual([item.role for item in history], ["user", "assistant"])

    def test_idempotent_turn_rejects_key_reuse_with_different_content(self):
        self.memory.begin_turn(
            session_id=self.session.session_id, principal_id="user-a",
            idempotency_key="turn-002", user_message="Original",
        )
        with self.assertRaises(ConflictError):
            self.memory.begin_turn(
                session_id=self.session.session_id, principal_id="user-a",
                idempotency_key="turn-002", user_message="Alterado",
            )

    def test_idempotent_turn_does_not_reexecute_an_incomplete_claim(self):
        self.memory.begin_turn(
            session_id=self.session.session_id, principal_id="user-a",
            idempotency_key="turn-003", user_message="En proceso",
        )
        with self.assertRaises(ConflictError):
            self.memory.begin_turn(
                session_id=self.session.session_id, principal_id="user-a",
                idempotency_key="turn-003", user_message="En proceso",
            )


    def test_turn_inspection_is_principal_scoped_and_does_not_reclaim_running_turn(self):
        self.memory.begin_turn(
            session_id=self.session.session_id, principal_id="user-a",
            idempotency_key="inspect-001", user_message="Consulta en curso",
        )
        turn = self.memory.get_turn(
            session_id=self.session.session_id, principal_id="user-a",
            idempotency_key="inspect-001",
        )
        self.assertEqual(turn["state"], "RUNNING")
        self.assertIsNone(turn["response_content"])
        with self.assertRaises(NotFoundError):
            self.memory.get_turn(
                session_id=self.session.session_id, principal_id="user-b",
                idempotency_key="inspect-001",
            )
        with self.assertRaises(ConflictError):
            self.memory.begin_turn(
                session_id=self.session.session_id, principal_id="user-a",
                idempotency_key="inspect-001", user_message="Consulta en curso",
            )

    def test_completed_turn_cannot_be_completed_with_different_response(self):
        self.memory.begin_turn(
            session_id=self.session.session_id, principal_id="user-a",
            idempotency_key="complete-001", user_message="Consulta",
        )
        self.memory.complete_turn(
            session_id=self.session.session_id, principal_id="user-a",
            idempotency_key="complete-001", response_content="Respuesta original",
        )
        with self.assertRaises(ConflictError):
            self.memory.complete_turn(
                session_id=self.session.session_id, principal_id="user-a",
                idempotency_key="complete-001", response_content="Respuesta diferente",
            )


if __name__ == "__main__":
    unittest.main()
