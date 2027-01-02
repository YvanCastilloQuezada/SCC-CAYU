from __future__ import annotations

import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scc_core.api import create_app
from scc_core.copilot import CopilotResponse
from scc_core.copilot_memory import CopilotMemoryStore, SCCCopilotSessionService
from scc_core.identity import AuthenticatedPrincipal
from scc_core.errors import AuthorizationError, ConflictError, ValidationError
from scc_core.motor_registry import MotorRegistry
from scc_core.service import SCCService
from scc_core.models import OperationRequest, OperationStatus
from scc_core.execution_governance import ExecutionGovernanceStore, opportunity_request_digest
from scc_core.budget_ledger import BudgetLedger
from scc_core.store import SQLiteStore
from scc_core.project_memory_candidates import ProjectMemoryCandidateStore
from scc_core.project_memory_contradiction_staging import ProjectMemoryContradictionStager
from scc_core.project_memory_ingestion import ProjectMemoryIngestionService
from scc_core.project_memory_sources import ProjectMemorySourceStore
from scc_core.project_memory_contradiction_review import ProjectMemoryContradictionReviewQueue
from scc_core.project_memory import ProjectMemoryStore


class DenyAuthorizer:
    def authorize(self, **_kwargs):
        return False


class AllowAuthorizer:
    def authorize(self, **_kwargs):
        return True


class NoopRuntime:
    runtime_name = "noop"

    def submit(self, request):
        from scc_core.runtime import RuntimeSubmission
        return RuntimeSubmission("noop", "exec-1", "QUEUED")

    def inspect(self, execution_id):
        return {"runtime_execution_id": execution_id, "status": "pending"}


def trusted_test_resolver(environ):
    """Test double for upstream middleware after successful verification."""
    principal_id = environ.get("scc.authenticated_principal")
    if not isinstance(principal_id, str) or not principal_id.strip():
        return None
    return AuthenticatedPrincipal(
        principal_id, frozenset({"copilot:use"}), "test-issuer"
    )

def trusted_workload_test_resolver(environ):
    """Test double for a verified workload credential, not a body claim."""
    principal_id = environ.get("scc.authenticated_principal")
    if not isinstance(principal_id, str) or not principal_id.strip():
        return None
    return AuthenticatedPrincipal(
        principal_id, frozenset({"execution:worker"}), "test-workload-issuer", "test-motor"
    )


class SCCAPITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        store = SQLiteStore(Path(self.temp.name) / "scc.sqlite3")
        self.service = SCCService(store, NoopRuntime(), AllowAuthorizer())
        self.motor_registry = MotorRegistry(store.database)
        self.motor_registry.register_motor("test-motor", "test", created_by="unit-test")
        self.app = create_app(
            self.service, "unit-test-token",
            workload_principal_resolver=trusted_workload_test_resolver,
        )

    def tearDown(self):
        self.temp.cleanup()

    def request(self, method="GET", path="/health", body=None, token="unit-test-token", query="", principal=None, workload_token=None):
        raw = b"" if body is None else json.dumps(body).encode("utf-8")
        environ = {
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "QUERY_STRING": query,
            "CONTENT_LENGTH": str(len(raw)),
            "wsgi.input": io.BytesIO(raw),
            "HTTP_AUTHORIZATION": f"Bearer {token}" if token else "",
            "scc.authenticated_principal": principal,
        }
        if workload_token is not None:
            environ["HTTP_X_SCC_WORKLOAD_TOKEN"] = workload_token
        if principal and path.startswith("/v1/execution-dispatch-intents/") and path.endswith(
            ("/claim", "/claim-submission-recovery", "/submission-started", "/runtime-submission")
        ):
            try:
                self.motor_registry.resolve("test-workload-issuer", principal)
            except AuthorizationError:
                self.motor_registry.bind_principal(
                    "test-workload-issuer", principal, "test-motor", created_by="unit-test"
                )
        captured = {}

        def start_response(status, headers):
            captured["status"] = status
            captured["headers"] = dict(headers)

        response = b"".join(self.app(environ, start_response))
        return captured, json.loads(response)

    def test_reconciled_qcid_assessment_requires_trusted_assessor_permission(self):
        denied, body = self.request(
            "POST", "/v1/qcid/reconciled-assessments",
            {"intent_id": "intent-untrusted", "lifecycle_stage": "EXECUTION"},
            principal="assessor-without-qcid-permission",
        )
        self.assertEqual(denied["status"], "403 Forbidden")
        self.assertEqual(body["error"], "forbidden")

        def qcid_resolver(environ):
            principal_id = environ.get("scc.authenticated_principal")
            if not principal_id:
                return None
            return AuthenticatedPrincipal(
                principal_id, frozenset({"qcid:assess"}), "test-issuer"
            )

        self.app = create_app(
            self.service, "unit-test-token", principal_resolver=qcid_resolver
        )
        malformed, error = self.request(
            "POST", "/v1/qcid/reconciled-assessments",
            {"intent_id": "intent-untrusted", "lifecycle_stage": "EXECUTION",
             "artifact_digest": "client-controlled"},
            principal="independent-assessor",
        )
        self.assertEqual(malformed["status"], "400 Bad Request")
        self.assertIn("unsupported", error["error"])

    def test_authentication_required(self):
        result, body = self.request(token="")
        self.assertEqual(result["status"], "401 Unauthorized")
        self.assertEqual(body["error"], "unauthorized")

    def test_health_and_project_creation(self):
        result, body = self.request()
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(body["service"], "scc")

        result, project = self.request(
            "POST", "/v1/projects", {"name": "API project"}
        )
        self.assertEqual(result["status"], "201 Created")
        self.assertEqual(project["name"], "API project")

    def test_dispatch_requires_trusted_principal_and_ignores_body_actor(self):
        _, project = self.request("POST", "/v1/projects", {"name": "API project"})
        _, task = self.request("POST", "/v1/tasks", {
            "project_id": project["project_id"],
            "title": "Run test suite",
        })

        result, body = self.request("POST", "/v1/operations/dispatch", {
            "project_id": project["project_id"],
            "task_id": task["task_id"],
            "actor_id": "untrusted-body-value",
            "action": "run_tests",
            "payload": {"command": "pytest"},
            "idempotency_key": "api-op-001",
        })

        self.assertEqual(result["status"], "403 Forbidden")
        self.assertEqual(body["error"], "forbidden")

    def test_dispatch_denied_when_authorizer_denies(self):
        self.service.authorizer = DenyAuthorizer()
        _, project = self.request("POST", "/v1/projects", {"name": "Denied"})
        _, task = self.request("POST", "/v1/tasks", {
            "project_id": project["project_id"], "title": "Must not run"
        })
        result, body = self.request("POST", "/v1/operations/dispatch", {
            "project_id": project["project_id"], "task_id": task["task_id"],
            "actor_id": "untrusted-body-value", "action": "execute",
            "payload": {}, "idempotency_key": "denied-1",
        })
        self.assertEqual(result["status"], "403 Forbidden")
        self.assertEqual(body["error"], "forbidden")


    def test_project_director_objective_and_plan_api_lifecycle(self):
        _, project = self.request("POST", "/v1/projects", {"name": "Director API"})
        result, objective = self.request("POST", "/v1/objectives", {
            "project_id": project["project_id"], "title": "Deliver milestone",
            "description": "API lifecycle test",
        })
        self.assertEqual(result["status"], "201 Created")
        _, task_a = self.request("POST", "/v1/tasks", {
            "project_id": project["project_id"], "title": "Foundation"
        })
        _, task_b = self.request("POST", "/v1/tasks", {
            "project_id": project["project_id"], "title": "Integration"
        })
        result, revision = self.request(
            "POST", f"/v1/objectives/{objective['objective_id']}/plans",
            {"tasks": [
                {"task_id": task_a["task_id"], "priority": 80},
                {"task_id": task_b["task_id"], "depends_on": [task_a["task_id"]]},
            ]},
        )
        self.assertEqual(result["status"], "201 Created")
        self.assertEqual(revision["status"], "DRAFT")
        self.assertEqual(revision["waves"], [[task_a["task_id"]], [task_b["task_id"]]])
        result, listed = self.request("GET", f"/v1/objectives/{objective['objective_id']}/plans")
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(len(listed), 1)
        result, plan_tasks = self.request(
            "GET", f"/v1/plan-revisions/{revision['plan_id']}/tasks"
        )
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(len(plan_tasks), 2)
        result, published = self.request(
            "POST", f"/v1/plan-revisions/{revision['plan_id']}/publish", {}
        )
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(published["status"], "PUBLISHED")


    def test_project_director_three_engines_api_returns_one_verified_plan_digest(self):
        _, project = self.request("POST", "/v1/projects", {"name": "Three engines API"})
        _, objective = self.request("POST", "/v1/objectives", {
            "project_id": project["project_id"], "title": "Deliver"
        })
        _, task = self.request("POST", "/v1/tasks", {
            "project_id": project["project_id"], "title": "Build"
        })
        _, revision = self.request(
            "POST", f"/v1/objectives/{objective['objective_id']}/plans",
            {"tasks": [{"task_id": task["task_id"]}]},
        )
        self.request("POST", f"/v1/plan-revisions/{revision['plan_id']}/publish", {})
        response, body = self.request(
            "GET", f"/v1/plan-revisions/{revision['plan_id']}/engines"
        )
        self.assertEqual(response["status"], "200 OK")
        self.assertEqual(body["contract"], "scc.project_director.three_engines.v1")
        self.assertTrue(body["consistency"]["plan_digest_verified_before_and_after"])
        digest = body["plan_revision_digest_sha256"]
        self.assertEqual(len(digest), 64)
        self.assertTrue(all(
            item["plan_revision_digest_sha256"] == digest
            for item in body["engines"].values()
        ))

    def test_project_director_requires_project_id_and_valid_task_array(self):
        result, body = self.request("GET", "/v1/objectives")
        self.assertEqual(result["status"], "400 Bad Request")
        self.assertIn("project_id", body["error"])
        _, project = self.request("POST", "/v1/projects", {"name": "Bad plan"})
        _, objective = self.request("POST", "/v1/objectives", {
            "project_id": project["project_id"], "title": "Objective"
        })
        result, body = self.request(
            "POST", f"/v1/objectives/{objective['objective_id']}/plans",
            {"tasks": "invalid"},
        )
        self.assertEqual(result["status"], "400 Bad Request")
        self.assertIn("tasks", body["error"])

    def test_copilot_http_requires_trusted_principal_and_persists_session_turn(self):
        class FakeCopilot:
            def respond(self, message, *, history=()):
                return CopilotResponse(f"Respuesta: {message}", (), 1)

        memory = CopilotMemoryStore(self.service.store.database)
        sessions = SCCCopilotSessionService(copilot=FakeCopilot(), memory=memory)
        self.app = create_app(
            self.service, "unit-test-token", copilot_sessions=sessions,
            principal_resolver=trusted_test_resolver,
        )
        denied, _ = self.request("POST", "/v1/copilot/sessions", {"title": "Sin identidad"})
        self.assertEqual(denied["status"], "403 Forbidden")

        created, session = self.request(
            "POST", "/v1/copilot/sessions", {"title": "SCC session"}, principal="user-a"
        )
        self.assertEqual(created["status"], "201 Created")
        self.assertEqual(session["principal_id"], "user-a")

        turn, response = self.request(
            "POST", "/v1/copilot/sessions/" + session["session_id"] + "/turn",
            {"message": "Resume el proyecto"}, principal="user-a"
        )
        self.assertEqual(turn["status"], "200 OK")
        self.assertEqual(response["content"], "Respuesta: Resume el proyecto")
        history = memory.get_history(session_id=session["session_id"], principal_id="user-a")
        self.assertEqual([item.role for item in history], ["user", "assistant"])

        foreign, body = self.request(
            "POST", "/v1/copilot/sessions/" + session["session_id"] + "/turn",
            {"message": "No autorizado"}, principal="user-b"
        )
        self.assertEqual(foreign["status"], "404 Not Found")
        self.assertEqual(body["error"], "Copilot session not found")

    def test_copilot_http_binds_session_to_verified_selected_request(self):
        import hashlib
        import json
        import sqlite3

        _, project = self.request("POST", "/v1/projects", {"name": "Copilot request scope"})
        intake = {
            "project_id": project["project_id"],
            "request_id": "request-copilot-001",
            "status": "ROUTE_SELECTED",
            "lifecycle_route": "C",
        }
        encoded = json.dumps(intake, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        with sqlite3.connect(self.service.store.database) as db:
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
                ("intake-copilot-1", project["project_id"], "request-copilot-001",
                 "C", "ROUTE_SELECTED", encoded, digest, "2026-12-28T00:00:00+00:00"),
            )
        sessions = SCCCopilotSessionService(
            copilot=type("FakeCopilot", (), {
                "respond": lambda self, message, *, history=(): CopilotResponse("ok", (), 1)
            })(),
            memory=CopilotMemoryStore(self.service.store.database),
        )
        self.app = create_app(
            self.service, "unit-test-token", copilot_sessions=sessions,
            principal_resolver=trusted_test_resolver,
        )
        created, body = self.request(
            "POST", "/v1/copilot/sessions",
            {"title": "Request-bound", "project_id": project["project_id"],
             "request_id": "request-copilot-001"},
            principal="user-a",
        )
        self.assertEqual(created["status"], "201 Created")
        self.assertEqual(body["request_id"], "request-copilot-001")
        rejected, error = self.request(
            "POST", "/v1/copilot/sessions",
            {"title": "Unbound", "project_id": project["project_id"],
             "request_id": "request-does-not-exist"},
            principal="user-a",
        )
        self.assertEqual(rejected["status"], "404 Not Found")
        self.assertIn("request", error["error"])

    def test_copilot_http_rejects_untyped_or_unprivileged_principals(self):
        class FakeCopilot:
            def respond(self, message, *, history=()):
                return CopilotResponse("must not run", (), 1)

        sessions = SCCCopilotSessionService(
            copilot=FakeCopilot(), memory=CopilotMemoryStore(self.service.store.database)
        )

        self.app = create_app(
            self.service, "unit-test-token", copilot_sessions=sessions,
            principal_resolver=lambda environ: environ.get("scc.authenticated_principal"),
        )
        untyped, _ = self.request(
            "POST", "/v1/copilot/sessions", {"title": "Unverified"},
            principal="user-a",
        )
        self.assertEqual(untyped["status"], "403 Forbidden")

        self.app = create_app(
            self.service, "unit-test-token", copilot_sessions=sessions,
            principal_resolver=lambda _environ: AuthenticatedPrincipal(
                "user-a", frozenset(), "test-issuer"
            ),
        )
        unprivileged, body = self.request(
            "POST", "/v1/copilot/sessions", {"title": "No permission"},
            principal="user-a",
        )
        self.assertEqual(unprivileged["status"], "403 Forbidden")
        self.assertEqual(body["error"], "forbidden")

    def test_authenticated_principal_rejects_invalid_claims(self):
        with self.assertRaises(ValidationError):
            AuthenticatedPrincipal("user-a", {"copilot:use"}, "test-issuer")
        with self.assertRaises(ValidationError):
            AuthenticatedPrincipal("user-a", frozenset({"bad\npermission"}), "test-issuer")
        with self.assertRaises(ValidationError):
            AuthenticatedPrincipal(" " * 2, frozenset(), "test-issuer")

    def test_copilot_http_rejects_client_supplied_identity_fields(self):
        class FakeCopilot:
            def respond(self, message, *, history=()):
                return CopilotResponse("ok", (), 1)

        sessions = SCCCopilotSessionService(
            copilot=FakeCopilot(), memory=CopilotMemoryStore(self.service.store.database)
        )
        self.app = create_app(
            self.service, "unit-test-token", copilot_sessions=sessions,
            principal_resolver=trusted_test_resolver,
        )
        result, body = self.request(
            "POST", "/v1/copilot/sessions",
            {"title": "Spoof", "principal_id": "admin"}, principal="user-a"
        )
        self.assertEqual(result["status"], "400 Bad Request")
        self.assertIn("unsupported", body["error"])

    def test_contradiction_dossier_http_endpoint_is_read_only_and_project_scoped(self):
        _, project = self.request(
            "POST", "/v1/projects", {"name": "Dossier API project"}
        )
        # Initialize the memory schema before stores that depend on it.
        ProjectMemoryStore(self.service.store.database)
        sources = ProjectMemorySourceStore(self.service.store.database)
        candidates = ProjectMemoryCandidateStore(self.service.store.database)
        ingestion = ProjectMemoryIngestionService(sources, candidates)
        ingestion.ingest_text_document(
            project_id=project["project_id"], source_ref="api-left.md",
            title="API left", content="Dato: El sistema usa SQLite.",
            media_type="text/markdown",
        )
        ingestion.ingest_text_document(
            project_id=project["project_id"], source_ref="api-right.md",
            title="API right", content="Dato: El sistema no usa SQLite.",
            media_type="text/markdown",
        )
        staged = ProjectMemoryContradictionStager(
            str(self.service.store.database)
        ).stage_project(project_id=project["project_id"])
        self.assertEqual(staged.findings_count, 1)
        case_id = staged.case_ids[0]

        result, dossier = self.request(
            "GET",
            f"/v1/projects/{project['project_id']}/contradictions/{case_id}/dossier",
        )
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(dossier["project_id"], project["project_id"])
        self.assertEqual(dossier["case_id"], case_id)
        self.assertEqual(dossier["review_status"], "PENDING_REVIEW")
        self.assertEqual(len(dossier["sides"]), 2)
        self.assertEqual(dossier["completeness"], "RESOLVED")
        self.assertIn("timeline", dossier)
        self.assertIn("INGESTION_COMPLETED", [item["event_type"] for item in dossier["timeline"]])
        self.assertEqual(dossier["timeline"][-1]["event_type"], "PENDING_REVIEW")

        foreign, body = self.request(
            "GET",
            f"/v1/projects/other-project/contradictions/{case_id}/dossier",
        )
        self.assertEqual(foreign["status"], "404 Not Found")
        self.assertIn("not found", body["error"].lower())

    def test_project_contradiction_list_is_paginated_filtered_and_scoped(self):
        _, project_a = self.request("POST", "/v1/projects", {"name": "Contradictions A"})
        _, project_b = self.request("POST", "/v1/projects", {"name": "Contradictions B"})
        queue = ProjectMemoryContradictionReviewQueue(self.service.store.database)

        created = []
        for index in range(3):
            created.append(queue.create_case(
                project_id=project_a["project_id"],
                left_content=f"A left statement {index}",
                right_content=f"A right statement {index}",
                left_category="FACT", right_category="FACT",
                left_source_ref=f"a-left-{index}.md",
                right_source_ref=f"a-right-{index}.md",
            ))
        queue.create_case(
            project_id=project_b["project_id"],
            left_content="B left", right_content="B right",
            left_category="FACT", right_category="FACT",
            left_source_ref="b-left.md", right_source_ref="b-right.md",
        )
        queue.review_case(
            project_id=project_a["project_id"], case_id=created[0].case_id,
            expected="CONFLICT", reviewer="reviewer-test",
            annotation_rationale="Explicit opposite assertions.",
        )

        first, page_one = self.request(
            "GET", f"/v1/projects/{project_a['project_id']}/contradictions",
            query="limit=2&offset=0",
        )
        self.assertEqual(first["status"], "200 OK")
        self.assertEqual(len(page_one["items"]), 2)
        self.assertEqual(page_one["pagination"], {
            "limit": 2, "offset": 0, "total": 3, "has_more": True,
        })
        self.assertTrue(all(item["project_id"] == project_a["project_id"]
                            for item in page_one["items"]))

        second, page_two = self.request(
            "GET", f"/v1/projects/{project_a['project_id']}/contradictions",
            query="limit=2&offset=2",
        )
        self.assertEqual(second["status"], "200 OK")
        self.assertEqual(len(page_two["items"]), 1)
        self.assertFalse(page_two["pagination"]["has_more"])

        reviewed, reviewed_page = self.request(
            "GET", f"/v1/projects/{project_a['project_id']}/contradictions",
            query="status=REVIEWED&limit=10&offset=0",
        )
        self.assertEqual(reviewed["status"], "200 OK")
        self.assertEqual(reviewed_page["pagination"]["total"], 1)
        self.assertEqual(reviewed_page["items"][0]["status"], "REVIEWED")

        isolated, project_b_page = self.request(
            "GET", f"/v1/projects/{project_b['project_id']}/contradictions",
        )
        self.assertEqual(isolated["status"], "200 OK")
        self.assertEqual(project_b_page["pagination"]["total"], 1)
        self.assertEqual(project_b_page["items"][0]["project_id"], project_b["project_id"])

    def test_oversized_body_is_rejected(self):
        raw = b"x" * (1_048_577)
        environ = {
            "REQUEST_METHOD": "POST", "PATH_INFO": "/v1/projects",
            "QUERY_STRING": "", "CONTENT_LENGTH": str(len(raw)),
            "wsgi.input": io.BytesIO(raw),
            "HTTP_AUTHORIZATION": "Bearer unit-test-token",
        }
        captured = {}

        def start_response(status, headers):
            captured["status"] = status

        self.app(environ, start_response)
        self.assertEqual(captured["status"], "400 Bad Request")


    def test_copilot_session_is_bound_to_existing_project_and_lists_by_scope(self):
        class ScopedCopilot:
            def __init__(self):
                self.project_ids = []

            def respond(self, message, *, history=(), project_id=None):
                self.project_ids.append(project_id)
                return CopilotResponse("scoped", (), 1)

        copilot = ScopedCopilot()
        sessions = SCCCopilotSessionService(
            copilot=copilot, memory=CopilotMemoryStore(self.service.store.database)
        )
        self.app = create_app(
            self.service, "unit-test-token", copilot_sessions=sessions,
            principal_resolver=trusted_test_resolver,
        )
        _, project_a = self.request("POST", "/v1/projects", {"name": "Project A"})
        _, project_b = self.request("POST", "/v1/projects", {"name": "Project B"})

        created, session_a = self.request(
            "POST", "/v1/copilot/sessions",
            {"title": "A session", "project_id": project_a["project_id"]},
            principal="builder",
        )
        self.assertEqual(created["status"], "201 Created")
        self.assertEqual(session_a["project_id"], project_a["project_id"])

        missing, body = self.request(
            "POST", "/v1/copilot/sessions",
            {"title": "Unknown project", "project_id": "prj-does-not-exist"},
            principal="builder",
        )
        self.assertEqual(missing["status"], "404 Not Found")
        self.assertEqual(body["error"], "SCC project not found")

        _, session_b = self.request(
            "POST", "/v1/copilot/sessions",
            {"title": "B session", "project_id": project_b["project_id"]},
            principal="builder",
        )
        listed, sessions_a = self.request(
            "GET", "/v1/copilot/sessions", principal="builder",
            query="project_id=" + project_a["project_id"],
        )
        self.assertEqual(listed["status"], "200 OK")
        self.assertEqual([item["session_id"] for item in sessions_a],
                         [session_a["session_id"]])

        turn, response = self.request(
            "POST", "/v1/copilot/sessions/" + session_a["session_id"] + "/turn",
            {"message": "Stay in project A"}, principal="builder",
        )
        self.assertEqual(turn["status"], "200 OK")
        self.assertEqual(response["content"], "scoped")
        self.assertEqual(copilot.project_ids, [project_a["project_id"]])
        self.assertNotEqual(session_a["project_id"], session_b["project_id"])

    def test_copilot_session_rejects_non_string_project_id(self):
        class FakeCopilot:
            def respond(self, message, *, history=()):
                return CopilotResponse("unused", (), 1)

        sessions = SCCCopilotSessionService(
            copilot=FakeCopilot(), memory=CopilotMemoryStore(self.service.store.database)
        )
        self.app = create_app(
            self.service, "unit-test-token", copilot_sessions=sessions,
            principal_resolver=trusted_test_resolver,
        )
        result, body = self.request(
            "POST", "/v1/copilot/sessions",
            {"title": "Invalid scope", "project_id": 42}, principal="builder",
        )
        self.assertEqual(result["status"], "400 Bad Request")
        self.assertIn("project_id", body["error"])



    def _create_governed_intent(self, suffix="api"):
        _, project = self.request("POST", "/v1/projects", {"name": f"Governed {suffix}"})
        _, task = self.request("POST", "/v1/tasks", {
            "project_id": project["project_id"], "title": f"Task {suffix}"
        })
        _, objective = self.request("POST", "/v1/objectives", {
            "project_id": project["project_id"], "title": f"Objective {suffix}"
        })
        _, plan = self.request(
            "POST", f"/v1/objectives/{objective['objective_id']}/plans",
            {"tasks": [{"task_id": task["task_id"]}]},
        )
        published, _ = self.request(
            "POST", f"/v1/plan-revisions/{plan['plan_id']}/publish", {}
        )
        self.assertEqual(published["status"], "200 OK")
        governance = ExecutionGovernanceStore(self.service.store.database)
        authorization = governance.authorize(
            project_id=project["project_id"],
            plan_id=plan["plan_id"],
            task_id=task["task_id"],
            principal_id="trusted-owner-1",
            decision="ALLOW",
            policy_version="test-v1",
            limits={},
            expires_at="2099-01-01T00:00:00+00:00",
            request_digest="a" * 64,
        )
        intent, created = governance.create_intent(
            authorization.authorization_id,
            idempotency_key=f"governed-{suffix}",
            request_digest="a" * 64,
        )
        self.assertTrue(created)
        return governance, project, task, authorization, intent

    def test_execution_authorization_read_api_returns_minimal_record(self):
        _, project, task, authorization, _ = self._create_governed_intent("authorization")
        result, body = self.request(
            "GET", f"/v1/execution-authorizations/{authorization.authorization_id}"
        )
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(body["authorization_id"], authorization.authorization_id)
        self.assertEqual(body["project_id"], project["project_id"])
        self.assertEqual(body["task_id"], task["task_id"])
        self.assertEqual(body["decision"], "ALLOW")
        self.assertEqual(body["request_digest"], "a" * 64)
        self.assertNotIn("principal_id", body)
        self.assertNotIn("revocation_reason", body)

    def test_dispatch_intent_read_and_fenced_submission_lifecycle(self):
        _, _, _, authorization, intent = self._create_governed_intent("fenced")
        result, body = self.request(
            "GET", f"/v1/execution-dispatch-intents/{intent.intent_id}"
        )
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(body["intent_id"], intent.intent_id)
        self.assertEqual(body["authorization_id"], authorization.authorization_id)
        self.assertEqual(body["state"], "PREPARED")
        self.assertIsNone(body["runtime_execution_id"])

        claim_result, claim = self.request(
            "POST", f"/v1/execution-dispatch-intents/{intent.intent_id}/claim",
            {"lease_seconds": 60},
            principal="cayu-bridge-1",
        )
        self.assertEqual(claim_result["status"], "200 OK")
        self.assertEqual(claim["state"], "CLAIMED")
        self.assertEqual(claim["fencing_token"], 1)

        stale_start, _ = self.request(
            "POST", f"/v1/execution-dispatch-intents/{intent.intent_id}/submission-started",
            {"fencing_token": 0},
            principal="cayu-bridge-1",
        )
        self.assertEqual(stale_start["status"], "409 Conflict")

        started_result, started = self.request(
            "POST", f"/v1/execution-dispatch-intents/{intent.intent_id}/submission-started",
            {"fencing_token": 1},
            principal="cayu-bridge-1",
        )
        self.assertEqual(started_result["status"], "200 OK")
        self.assertEqual(started["state"], "SUBMISSION_STARTED")

        stale_runtime, _ = self.request(
            "POST", f"/v1/execution-dispatch-intents/{intent.intent_id}/runtime-submission",
            {
                "fencing_token": 0,
                "runtime_name": "cayu", "runtime_execution_id": "stale-task",
                "status": "QUEUED",
            },
            principal="cayu-bridge-1",
        )
        self.assertEqual(stale_runtime["status"], "409 Conflict")

        runtime_result, recorded = self.request(
            "POST", f"/v1/execution-dispatch-intents/{intent.intent_id}/runtime-submission",
            {
                "fencing_token": 1,
                "runtime_name": "cayu", "runtime_execution_id": "cayu-task-001",
                "status": "QUEUED",
            },
            principal="cayu-bridge-1",
        )
        self.assertEqual(runtime_result["status"], "200 OK")
        self.assertEqual(recorded["state"], "SUBMITTED")
        self.assertEqual(recorded["runtime_execution_id"], "cayu-task-001")

    def test_worker_transition_rejects_body_identity_not_matching_verified_workload(self):
        _, _, _, _, intent = self._create_governed_intent("worker-spoof")
        result, body = self.request(
            "POST", f"/v1/execution-dispatch-intents/{intent.intent_id}/claim",
            {"worker_id": "attacker-selected-worker", "lease_seconds": 60},
            principal="verified-worker",
        )
        self.assertEqual(result["status"], "400 Bad Request")
        self.assertIn("lease_seconds only", body["error"])

    def test_worker_transition_fails_closed_without_workload_resolver(self):
        _, _, _, _, intent = self._create_governed_intent("worker-no-resolver")
        app = create_app(self.service, "unit-test-token")
        raw = json.dumps({"lease_seconds": 60}).encode()
        environ = {
            "REQUEST_METHOD": "POST",
            "PATH_INFO": f"/v1/execution-dispatch-intents/{intent.intent_id}/claim",
            "QUERY_STRING": "",
            "CONTENT_LENGTH": str(len(raw)),
            "wsgi.input": io.BytesIO(raw),
            "HTTP_AUTHORIZATION": "Bearer unit-test-token",
        }
        captured = {}
        def start_response(status, headers):
            captured["status"] = status
        payload = b"".join(app(environ, start_response))
        self.assertEqual(captured["status"], "403 Forbidden")
        self.assertEqual(json.loads(payload)["error"], "forbidden")

    def test_execution_dispatch_intent_machine_api_requires_bearer_token(self):
        result, body = self.request(
            "POST", "/v1/execution-dispatch-intents/intent-1/claim",
            {"lease_seconds": 60},
            token="invalid-token",
        )
        self.assertEqual(result["status"], "401 Unauthorized")
        self.assertEqual(body["error"], "unauthorized")

    def test_execution_authorization_read_api_returns_not_found_for_unknown_id(self):
        result, body = self.request(
            "GET", "/v1/execution-authorizations/auth-does-not-exist"
        )
        self.assertEqual(result["status"], "404 Not Found")
        self.assertIn("Authorization not found", body["error"])


    def _create_opportunity_dispatch_intent(self):
        _, project = self.request("POST", "/v1/projects", {"name": "Opportunity dispatch"})
        _, task = self.request("POST", "/v1/tasks", {
            "project_id": project["project_id"], "title": "Evaluate opportunity"
        })
        _, objective = self.request("POST", "/v1/objectives", {
            "project_id": project["project_id"], "title": "Opportunity plan"
        })
        _, plan = self.request(
            "POST", f"/v1/objectives/{objective['objective_id']}/plans",
            {"tasks": [{"task_id": task["task_id"]}]},
        )
        self.request("POST", f"/v1/plan-revisions/{plan['plan_id']}/publish", {})
        payload = {
            "project_id": project["project_id"],
            "plan_id": plan["plan_id"],
            "scc_task_id": task["task_id"],
            "request_id": "request-opportunity-1",
            "idea": "Evaluate a governed opportunity",
            "context": {"sector": "software"},
        }
        digest = opportunity_request_digest(**payload)
        governance = ExecutionGovernanceStore(self.service.store.database)
        authorization = governance.authorize(
            project_id=project["project_id"],
            plan_id=plan["plan_id"],
            task_id=task["task_id"],
            principal_id="trusted-owner-1",
            decision="ALLOW",
            policy_version="test-v1",
            limits={"max_tokens": 10000},
            expires_at="2099-01-01T00:00:00+00:00",
            request_digest=digest,
        )
        intent, _ = governance.create_intent(
            authorization.authorization_id,
            idempotency_key="opportunity-dispatch-1",
            request_digest=digest,
        )
        body = {
            **payload,
            "authorization_ref": authorization.authorization_id,
            "request_digest": digest,
        }
        return intent, body

    def test_opportunity_intent_dispatch_requires_execution_principal(self):
        intent, body = self._create_opportunity_dispatch_intent()
        path = f"/v1/execution-dispatch-intents/{intent.intent_id}/dispatch"

        # A valid service bearer alone is insufficient for a human-authorized dispatch.
        result, response = self.request("POST", path, body)
        self.assertEqual(result["status"], "403 Forbidden")
        self.assertEqual(response["error"], "forbidden")

        app = create_app(
            self.service,
            "unit-test-token",
            principal_resolver=lambda _env: AuthenticatedPrincipal(
                "viewer", frozenset({"copilot:use"}), "test-issuer"
            ),
        )
        previous = self.app
        self.app = app
        try:
            result, response = self.request("POST", path, body)
            self.assertEqual(result["status"], "403 Forbidden")
            self.assertEqual(response["error"], "forbidden")
        finally:
            self.app = previous

    def test_atomic_governed_operation_rolls_back_operation_when_link_conflicts(self):
        store = self.service.store
        project = store.create_project("Atomic governed operation rollback")
        task = store.create_task(project.project_id, "Atomicity test task")
        payload = {"request_id": "atomic-rollback-1", "idea": "atomicity"}
        request = OperationRequest(
            operation_id="op-atomic-rollback-1",
            idempotency_key="atomic-rollback-key",
            project_id=project.project_id,
            task_id=task.task_id,
            actor_id="trusted-owner-1",
            action="opportunity.evaluate",
            payload=payload,
            payload_digest=store.digest_payload({
                "project_id": project.project_id,
                "task_id": task.task_id,
                "actor_id": "trusted-owner-1",
                "action": "opportunity.evaluate",
                "payload": payload,
            }),
            created_at="",
        )
        with sqlite3.connect(store.database) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS dispatch_operation_links (
                    operation_id TEXT PRIMARY KEY,
                    intent_id TEXT NOT NULL UNIQUE,
                    project_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    request_digest TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(project_id, idempotency_key)
                )
            """)
            connection.execute(
                """INSERT INTO dispatch_operation_links(
                    operation_id,intent_id,project_id,idempotency_key,request_digest,created_at
                ) VALUES(?,?,?,?,?,?)""",
                ("op-preexisting-other", "intent-preexisting-other",
                 project.project_id, request.idempotency_key, "other-digest", "2026-12-27T00:00:00Z"),
            )
        with self.assertRaisesRegex(ConflictError, "already linked to another intent"):
            store.create_governed_operation(
                request, intent_id="intent-atomic-rollback", request_digest="atomic-digest"
            )
        with sqlite3.connect(store.database) as connection:
            operation_count = connection.execute(
                "SELECT COUNT(*) FROM operations WHERE project_id=? AND idempotency_key=?",
                (project.project_id, request.idempotency_key),
            ).fetchone()[0]
            event_count = connection.execute(
                "SELECT COUNT(*) FROM audit_events WHERE aggregate_id=?",
                (request.operation_id,),
            ).fetchone()[0]
        self.assertEqual(operation_count, 0)
        self.assertEqual(event_count, 0)

    def test_opportunity_intent_dispatch_calls_cayu_only_after_scope_and_digest_checks(self):
        from unittest.mock import patch

        intent, body = self._create_opportunity_dispatch_intent()
        path = f"/v1/execution-dispatch-intents/{intent.intent_id}/dispatch"
        app = create_app(
            self.service,
            "unit-test-token",
            principal_resolver=lambda _env: AuthenticatedPrincipal(
                "trusted-owner-1", frozenset({"execution:dispatch"}), "test-issuer"
            ),
        )
        previous = self.app
        self.app = app
        governance = ExecutionGovernanceStore(self.service.store.database)
        worker_id = "cayu-native-test-worker"

        def submit(payload):
            current = governance.get_intent(intent.intent_id)
            if current.state != "SUBMITTED":
                claim = governance.claim_intent(
                    intent.intent_id, worker_id=worker_id, lease_seconds=60
                )
                governance.mark_submission_started(
                    intent.intent_id, worker_id=worker_id,
                    fencing_token=claim.fencing_token,
                )
                governance.record_runtime_submission(
                    intent.intent_id, worker_id=worker_id,
                    fencing_token=claim.fencing_token, runtime_name="cayu",
                    runtime_execution_id="cayu-task-001", status="QUEUED",
                )
            return {
                "task_id": "cayu-task-001",
                "dispatch_intent_ref": intent.intent_id,
                "status": "SUBMITTED",
            }

        try:
            with patch("scc_core.api._submit_to_cayu", side_effect=submit) as submit_mock:
                result, response = self.request("POST", path, body)
                self.assertEqual(result["status"], "202 Accepted")
                self.assertEqual(response["task_id"], "cayu-task-001")
                self.assertEqual(
                    submit_mock.call_args.args[0]["dispatch_intent_ref"], intent.intent_id
                )
                reservation = BudgetLedger(self.service.store.database).get(intent.intent_id)
                self.assertEqual(reservation.state, "RESERVED")
                self.assertEqual(reservation.reserved_tokens, 10000)
                persisted_intent = governance.get_intent(intent.intent_id)
                self.assertEqual(persisted_intent.state, "SUBMITTED")
                self.assertEqual(persisted_intent.runtime_execution_id, "cayu-task-001")
                operation = self.service.store.get_operation_by_idempotency_key(
                    intent.project_id, intent.idempotency_key
                )
                self.assertEqual(operation.status, OperationStatus.QUEUED)
                self.assertEqual(operation.runtime_execution_id, "cayu-task-001")
                persisted_request = self.service.store.get_operation_request(
                    operation.operation_id
                )
                self.assertEqual(persisted_request.action, "opportunity.evaluate")
                self.assertEqual(
                    persisted_request.payload["authorization_id"],
                    intent.authorization_id,
                )
                self.assertEqual(
                    persisted_request.payload["authorization_request_digest"],
                    ExecutionGovernanceStore(
                        self.service.store.database
                    ).get_authorization(intent.authorization_id).request_digest,
                )

            # A replay reaches CAYU again so its native creation receipt can
            # verify exact replay; SCC does not invent a second operation.
            with patch("scc_core.api._submit_to_cayu", side_effect=submit) as submit_mock:
                result, response = self.request("POST", path, body)
                self.assertEqual(result["status"], "202 Accepted")
                self.assertEqual(response["task_id"], "cayu-task-001")
                submit_mock.assert_called_once()
                operation = self.service.store.get_operation_by_idempotency_key(
                    intent.project_id, intent.idempotency_key
                )
                self.assertEqual(operation.status, OperationStatus.QUEUED)

            altered = dict(body, idea="Different content with old digest")
            with patch("scc_core.api._submit_to_cayu") as submit_mock:
                result, response = self.request("POST", path, altered)
                self.assertEqual(result["status"], "403 Forbidden")
                self.assertEqual(response["error"], "forbidden")
                submit_mock.assert_not_called()
        finally:
            self.app = previous


    def test_snapshot_bound_http_dispatch_persists_exact_reconciliation_chain(self):
        from datetime import datetime, timedelta, timezone
        from unittest.mock import patch
        from scc_core.project_context_snapshot import snapshot_digest
        from scc_core.project_context_snapshot_store import ProjectContextSnapshotStore
        from scc_core.opportunity_reconciliation import PersistedSnapshotResolver

        _, project = self.request("POST", "/v1/projects", {"name": "Snapshot-bound HTTP dispatch"})
        _, task = self.request("POST", "/v1/tasks", {
            "project_id": project["project_id"], "title": "Evaluate Snapshot-bound opportunity"
        })
        _, objective = self.request("POST", "/v1/objectives", {
            "project_id": project["project_id"], "title": "Snapshot-bound plan"
        })
        _, plan = self.request(
            "POST", f"/v1/objectives/{objective['objective_id']}/plans",
            {"tasks": [{"task_id": task["task_id"]}]},
        )
        self.request("POST", f"/v1/plan-revisions/{plan['plan_id']}/publish", {})
        principal_id = "trusted-owner-1"
        idempotency_key = "snapshot-bound-http-001"
        snapshot = {
            "contract": "scc.project_context_snapshot",
            "version": "1.0",
            "snapshot_id": "snapshot-bound-http-001",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
            "project": {"project_id": project["project_id"], "plan_id": plan["plan_id"]},
            "request": {
                "principal_id": principal_id,
                "task_id": task["task_id"],
                "idempotency_key": idempotency_key,
            },
            "context": {"approved": True},
        }
        snapshot["snapshot_digest"] = snapshot_digest(snapshot)
        ProjectContextSnapshotStore(self.service.store.database).save(snapshot)

        request_fields = {
            "project_id": project["project_id"],
            "plan_id": plan["plan_id"],
            "scc_task_id": task["task_id"],
            "request_id": "snapshot-bound-request-001",
            "idea": "Evaluate this opportunity using the immutable approved Snapshot",
            "context": {
                "snapshot_id": snapshot["snapshot_id"],
                "snapshot_digest": snapshot["snapshot_digest"],
            },
        }
        digest = opportunity_request_digest(**request_fields)
        governance = ExecutionGovernanceStore(self.service.store.database)
        authorization = governance.authorize(
            project_id=project["project_id"],
            plan_id=plan["plan_id"],
            task_id=task["task_id"],
            principal_id=principal_id,
            decision="ALLOW",
            policy_version="snapshot-bound-http-v1",
            limits={"max_tokens": 10000},
            expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            request_digest=digest,
            snapshot_id=snapshot["snapshot_id"],
            snapshot_digest_sha256=snapshot["snapshot_digest"].removeprefix("sha256:"),
            authorized_workstream_ids=["opportunity-assessment"],
        )
        intent, _ = governance.create_intent(
            authorization.authorization_id,
            idempotency_key=idempotency_key,
            request_digest=digest,
        )
        body = {
            **request_fields,
            "authorization_ref": authorization.authorization_id,
            "request_digest": digest,
            "snapshot_id": snapshot["snapshot_id"],
            "snapshot_digest_sha256": snapshot["snapshot_digest"].removeprefix("sha256:"),
            "authorized_workstream_ids": ["opportunity-assessment"],
        }
        self.app = create_app(
            self.service,
            "unit-test-token",
            principal_resolver=lambda _env: AuthenticatedPrincipal(
                principal_id, frozenset({"execution:dispatch"}), "test-issuer"
            ),
        )
        path = f"/v1/execution-dispatch-intents/{intent.intent_id}/dispatch"

        def submit(payload):
            current = governance.get_intent(intent.intent_id)
            if current.state != "SUBMITTED":
                claim = governance.claim_intent(
                    intent.intent_id, worker_id="cayu-snapshot-test", lease_seconds=60
                )
                governance.mark_submission_started(
                    intent.intent_id, worker_id="cayu-snapshot-test",
                    fencing_token=claim.fencing_token,
                )
                governance.record_runtime_submission(
                    intent.intent_id, worker_id="cayu-snapshot-test",
                    fencing_token=claim.fencing_token, runtime_name="cayu",
                    runtime_execution_id="cayu-snapshot-task-001", status="QUEUED",
                )
            return {
                "task_id": "cayu-snapshot-task-001",
                "dispatch_intent_ref": payload["dispatch_intent_ref"],
                "status": "SUBMITTED",
            }

        with patch("scc_core.api._submit_to_cayu", side_effect=submit):
            result, response = self.request("POST", path, body)
        self.assertEqual(result["status"], "202 Accepted")
        self.assertEqual(response["task_id"], "cayu-snapshot-task-001")
        with patch("scc_core.api._submit_to_cayu", side_effect=submit) as replay_mock:
            replay_result, replay_response = self.request("POST", path, body)
        self.assertEqual(replay_result["status"], "202 Accepted")
        self.assertEqual(replay_response["task_id"], "cayu-snapshot-task-001")
        replay_mock.assert_called_once()
        operation = self.service.store.get_operation_by_idempotency_key(
            project["project_id"], idempotency_key
        )
        persisted = self.service.store.get_operation_request(operation.operation_id)
        self.assertEqual(persisted.action, "opportunity.evaluate")
        self.assertEqual(
            persisted.payload["authorization_request_digest"],
            authorization.request_digest,
        )
        self.assertEqual(persisted.payload["project_context_snapshot"], snapshot)
        resolved = PersistedSnapshotResolver(self.service.store.database)(
            governance.get_intent(intent.intent_id)
        )
        self.assertEqual(resolved, snapshot)
        with sqlite3.connect(self.service.store.database) as connection:
            linked = connection.execute(
                """SELECT operation_id,intent_id,request_digest
                   FROM dispatch_operation_links
                   WHERE project_id=? AND idempotency_key=?""",
                (project["project_id"], idempotency_key),
            ).fetchall()
            operation_count = connection.execute(
                "SELECT COUNT(*) FROM operations WHERE project_id=? AND idempotency_key=?",
                (project["project_id"], idempotency_key),
            ).fetchone()[0]
            authorization_count = connection.execute(
                "SELECT COUNT(*) FROM execution_authorizations WHERE authorization_id=?",
                (authorization.authorization_id,),
            ).fetchone()[0]
        self.assertEqual(len(linked), 1)
        self.assertEqual(linked[0][0], operation.operation_id)
        self.assertEqual(linked[0][1], intent.intent_id)
        self.assertEqual(linked[0][2], digest)
        self.assertEqual(operation_count, 1)
        self.assertEqual(authorization_count, 1)

    def test_opportunity_dispatch_uncertain_outcome_replays_exact_cayu_operation(self):
        from unittest.mock import patch
        from scc_core.errors import RuntimeUnavailableError

        intent, body = self._create_opportunity_dispatch_intent()
        path = f"/v1/execution-dispatch-intents/{intent.intent_id}/dispatch"
        self.app = create_app(
            self.service,
            "unit-test-token",
            principal_resolver=lambda _env: AuthenticatedPrincipal(
                "trusted-owner-1", frozenset({"execution:dispatch"}), "test-issuer"
            ),
        )
        governance = ExecutionGovernanceStore(self.service.store.database)
        worker_id = "cayu-native-recovery-test-worker"
        attempts = {"count": 0}

        def submit(payload):
            attempts["count"] += 1
            if attempts["count"] == 1:
                claim = governance.claim_intent(
                    intent.intent_id, worker_id=worker_id, lease_seconds=60
                )
                governance.mark_submission_started(
                    intent.intent_id, worker_id=worker_id,
                    fencing_token=claim.fencing_token,
                )
                governance.mark_submission_unknown(
                    intent.intent_id, worker_id=worker_id,
                    fencing_token=claim.fencing_token,
                )
                raise RuntimeUnavailableError("simulated lost acknowledgement")
            claim = governance.claim_submission_recovery(
                intent.intent_id, worker_id=worker_id, lease_seconds=60
            )
            governance.mark_submission_started(
                intent.intent_id, worker_id=worker_id,
                fencing_token=claim.fencing_token,
            )
            governance.record_runtime_submission(
                intent.intent_id, worker_id=worker_id,
                fencing_token=claim.fencing_token, runtime_name="cayu",
                runtime_execution_id="cayu-task-recovered", status="QUEUED",
            )
            return {
                "task_id": "cayu-task-recovered",
                "dispatch_intent_ref": intent.intent_id,
                "status": "SUBMITTED",
            }

        with patch("scc_core.api._submit_to_cayu", side_effect=submit) as submit_mock:
            result, response = self.request("POST", path, body)
            self.assertEqual(result["status"], "503 Service Unavailable")
            self.assertEqual(attempts["count"], 1)
            persisted = governance.get_intent(intent.intent_id)
            self.assertEqual(persisted.state, "UNKNOWN")
            self.assertIsNone(persisted.runtime_execution_id)
            operation = self.service.store.get_operation_by_idempotency_key(
                intent.project_id, intent.idempotency_key
            )
            self.assertEqual(operation.status, OperationStatus.UNKNOWN)

            # The exact request is replayed through CAYU's deterministic native
            # creation operation. Its durable receipt, not SCC, deduplicates it.
            result, response = self.request("POST", path, body)
            self.assertEqual(result["status"], "202 Accepted")
            self.assertEqual(response["task_id"], "cayu-task-recovered")
            self.assertEqual(attempts["count"], 2)
            operation = self.service.store.get_operation_by_idempotency_key(
                intent.project_id, intent.idempotency_key
            )
            self.assertEqual(operation.status, OperationStatus.QUEUED)
            self.assertEqual(operation.runtime_execution_id, "cayu-task-recovered")


    def test_opportunity_reconciliation_endpoint_requires_dedicated_trusted_permission(self):
        intent, _body = self._create_opportunity_dispatch_intent()
        path = f"/v1/execution-dispatch-intents/{intent.intent_id}/reconcile"
        previous = self.app
        try:
            self.app = create_app(
                self.service,
                "unit-test-token",
                principal_resolver=lambda _env: AuthenticatedPrincipal(
                    "dispatcher-only", frozenset({"execution:dispatch"}), "test-issuer"
                ),
            )
            denied, body = self.request("POST", path, {})
            self.assertEqual(denied["status"], "403 Forbidden")
            self.assertEqual(body["error"], "forbidden")

            self.app = create_app(
                self.service,
                "unit-test-token",
                principal_resolver=lambda _env: AuthenticatedPrincipal(
                    "reconciler-1", frozenset({"execution:reconcile"}), "test-issuer"
                ),
            )
            unavailable, body = self.request("POST", path, {})
            self.assertEqual(unavailable["status"], "503 Service Unavailable")
            self.assertEqual(body["error"], "runtime_unavailable")
        finally:
            self.app = previous


    def test_route_c11_endpoint_fails_closed_without_application(self):
        result, body = self.request(
            "POST", "/v1/route-c/c11/authorize", {}, principal="reviewer-1"
        )
        self.assertEqual(result["status"], "503 Service Unavailable")
        self.assertEqual(body["error"], "runtime_unavailable")

    def test_route_c11_endpoint_requires_trusted_principal_and_permission(self):
        class FakeRouteC:
            def authorize_stage_11(self, **_kwargs):
                raise AssertionError("must not be called")

        self.app = create_app(
            self.service, "unit-test-token", route_c_application=FakeRouteC()
        )
        denied, body = self.request(
            "POST", "/v1/route-c/c11/authorize", {}, principal="spoofed"
        )
        self.assertEqual(denied["status"], "403 Forbidden")
        self.assertEqual(body["error"], "forbidden")

        self.app = create_app(
            self.service, "unit-test-token",
            principal_resolver=lambda _env: AuthenticatedPrincipal(
                "viewer-1", frozenset({"copilot:use"}), "test-issuer"
            ),
            route_c_application=FakeRouteC(),
        )
        denied, body = self.request("POST", "/v1/route-c/c11/authorize", {})
        self.assertEqual(denied["status"], "403 Forbidden")
        self.assertEqual(body["error"], "forbidden")

    def test_route_c11_endpoint_uses_verified_identity_and_rejects_body_identity(self):
        calls = []
        allowed_fields = {
            "c6_dossier_id", "c10_dossier_id", "c6_review_id", "c10_review_id",
            "c6_decision_id", "c10_decision_id", "plan_id", "task_id",
            "action", "motor_id", "idea", "context",
            "authorization_idempotency_key", "dispatch_idempotency_key",
        }

        class FakeRouteC:
            def authorize_stage_11(self, *, principal, payload):
                if set(payload) != allowed_fields:
                    raise ValueError("unsupported Route C fields")
                calls.append((principal.principal_id, dict(payload)))
                return {
                    "authorization_id": "auth-1",
                    "dispatch_intent_id": "intent-1",
                    "created_or_reused": "CREATED",
                }

        self.app = create_app(
            self.service, "unit-test-token",
            principal_resolver=lambda _env: AuthenticatedPrincipal(
                "verified-reviewer", frozenset({"route-c:authorize-execution"}),
                "test-issuer",
            ),
            route_c_application=FakeRouteC(),
        )
        payload = {field: "value" for field in allowed_fields}
        payload["context"] = {}
        accepted, response = self.request(
            "POST", "/v1/route-c/c11/authorize", payload
        )
        self.assertEqual(accepted["status"], "201 Created")
        self.assertEqual(calls[0][0], "verified-reviewer")

        spoofed = dict(payload, execution_principal_id="attacker")
        rejected, body = self.request(
            "POST", "/v1/route-c/c11/authorize", spoofed
        )
        self.assertEqual(rejected["status"], "400 Bad Request")
        self.assertIn("unsupported Route C fields", body["error"])

    def test_opportunity_reconciliation_endpoint_wires_persisted_snapshot_resolver(self):
        import os
        from unittest.mock import Mock, patch
        from scc_core.opportunity_reconciliation import PersistedSnapshotResolver

        intent, _body = self._create_opportunity_dispatch_intent()
        path = f"/v1/execution-dispatch-intents/{intent.intent_id}/reconcile"
        self.app = create_app(
            self.service,
            "unit-test-token",
            principal_resolver=lambda _env: AuthenticatedPrincipal(
                "reconciler-e2e", frozenset({"execution:reconcile"}), "test-issuer"
            ),
        )
        adapter = Mock()
        adapter.reconcile.return_value = {"status": "DEFERRED"}
        with patch.dict(os.environ, {
            "CAYU_SCC_READBACK_BASE_URL": "http://127.0.0.1:8766",
            "CAYU_SCC_DISPATCH_TOKEN": "unit-test-cayu-token",
            "CAYU_SCC_READBACK_ALLOW_HTTP_INTERNAL": "true",
        }), patch(
            "scc_core.opportunity_reconciliation.SCCOpportunityReconciliationAdapter",
            return_value=adapter,
        ) as adapter_factory:
            result, response = self.request("POST", path, {})
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(response, {"status": "DEFERRED"})
        kwargs = adapter_factory.call_args.kwargs
        self.assertIsInstance(kwargs["snapshot_resolver"], PersistedSnapshotResolver)
        self.assertEqual(kwargs["snapshot_resolver"].database, self.service.store.database)



    def test_design_artifact_submit_and_readback_use_scoped_workload_identity(self):
        from scc_core.design_standard import DesignStandardStore

        project = self.service.store.create_project("OPC workload design artifact")
        principals = {
            "cayu-specification": frozenset({"design:submit", "design:read"}),
            "cayu-read-only": frozenset({"design:read"}),
            "cayu-submit-only": frozenset({"design:submit"}),
        }
        for principal_id in principals:
            self.motor_registry.bind_principal(
                "test-workload-issuer", principal_id, "test-motor",
                created_by="unit-test",
            )

        def workload_resolver(environ):
            principal_id = environ.get("scc.authenticated_principal")
            permissions = principals.get(principal_id)
            if permissions is None:
                return None
            return AuthenticatedPrincipal(
                principal_id, permissions, "test-workload-issuer", "test-motor"
            )

        design_store = DesignStandardStore(self.service.store.database)
        self.app = create_app(
            self.service, "unit-test-token",
            workload_principal_resolver=workload_resolver,
            design_standard_store=design_store,
        )
        payload = {
            "project_id": project.project_id,
            "artifact_type": "REQUIREMENTS_SPECIFICATION",
            "content": {
                "contract": "scc.design-package.requirements-from-opc.v1",
                "project_id": project.project_id,
                "request_id": "request-workload-001",
                "route": "A",
                "source_bundle_digest_sha256": "a" * 64,
                "analysis": {"status": "REVIEW_REQUIRED"},
                "contributions": [{"contribution_id": "contribution-001"}],
                "planned_verification_cases": [
                    {"requirement_id": "REQ-WORKLOAD-001", "status": "PLANNED"}
                ],
                "verification_status": "PLANNED_NOT_EXECUTED",
            },
            "evidence_refs": ["evidence:specification-bundle:001"],
        }
        submitted, response = self.request(
            "POST", "/v1/design/artifacts", payload,
            principal="cayu-specification", workload_token="signed-workload-token",
        )
        self.assertEqual(submitted["status"], "201 Created")
        artifact_id = response["artifact_id"]
        persisted = design_store.get_artifact(artifact_id=artifact_id)
        self.assertEqual(response["content_digest_sha256"], persisted["content_digest_sha256"])
        self.assertEqual(persisted["owner_id"], "cayu-specification")
        self.assertEqual(persisted["review_status"], "DRAFT")
        self.assertEqual(persisted["content"], payload["content"])

        readback, recovered = self.request(
            "GET", f"/v1/design/artifacts/{artifact_id}",
            principal="cayu-specification", workload_token="fresh-signed-workload-token",
        )
        self.assertEqual(readback["status"], "200 OK")
        self.assertEqual(recovered["artifact_id"], artifact_id)
        self.assertEqual(recovered["content_digest_sha256"], persisted["content_digest_sha256"])

        typed_artifacts = {
            "PRODUCT_BRIEF": {"mandate":"m","sponsor":"s","problem_statement":"p","new_product_case":{"need":"n"}},
            "UX_UI_DESIGN": {"ux":"u","ui":"i","accessibility":"a","usability_validation":"v","design_system_refs":["ds"]},
            "ARCHITECTURE_DESIGN": {"architecture":"a","architecture_quality_attributes":{"availability":"measured"}},
            "ADR_REGISTER": {"adr_refs":["ADR-001"]},
            "THREAT_MODEL": {"threat_model":"t","data_classification":"internal","security_controls":["c"],"privacy_assessment":"p","failure_modes":["f"],"observability":"o"},
            "INTEGRATION_CONTRACTS": {"integration_contracts":["contract:v1"]},
            "TEST_STRATEGY": {"test_strategy":"unit/integration/e2e"},
            "OPERATIONAL_DESIGN": {"operational_model":"ops","observability":"metrics","backup_restore":"tested","continuity_recovery":"documented","support_runbooks":["runbook:1"]},
            "DESIGN_REVIEW_RECORD": {"review_id":"review-1","review_scope":"draft","findings":["pending independent review"],"conditions":["assign reviewer"],"review_status":"PENDING"},
            "IMPLEMENTATION_BASELINE": {"technical_specification":"draft","implementation_plan":"draft","baseline_acceptance_criteria":["reviewed"],"release_strategy":"staged","rollback_strategy":"revert","resource_baseline":"estimate","change_control":"required"},
        }
        for artifact_type, typed_content in typed_artifacts.items():
            typed_payload = {
                "project_id": project.project_id,
                "artifact_type": artifact_type,
                "content": {
                    **typed_content,
                    "route": "A",
                    "request_id": "request-workload-001",
                    "source_bundle_digest_sha256": "c" * 64,
                },
                "evidence_refs": ["evidence:design-package:001"],
            }
            accepted, accepted_body = self.request(
                "POST", "/v1/design/artifacts", typed_payload,
                principal="cayu-specification", workload_token=f"token-{artifact_type}",
            )
            self.assertEqual(accepted["status"], "201 Created", artifact_type)
            stored = design_store.get_artifact(artifact_id=accepted_body["artifact_id"])
            self.assertEqual(stored["artifact_type"], artifact_type)
            self.assertEqual(stored["review_status"], "DRAFT")

        route_cases = {
            "A": {"new_product_case": {"need": "new capability"}},
            "B": {"existing_product_assessment": {"asset_id": "asset-001"}},
            "C": {"hybrid_workstreams": [{"workstream_id": "new-001", "kind": "NEW"}]},
        }
        for route, route_case in route_cases.items():
            brief = {
                "project_id": project.project_id,
                "artifact_type": "PRODUCT_BRIEF",
                "content": {
                    "mandate": "Governed product brief",
                    "sponsor": "Project sponsor",
                    "problem_statement": "Documented problem",
                    "route": route,
                    "request_id": f"request-{route}",
                    "source_bundle_digest_sha256": "d" * 64,
                    **route_case,
                },
                "evidence_refs": ["evidence:product-brief:001"],
            }
            accepted, accepted_body = self.request(
                "POST", "/v1/design/artifacts", brief,
                principal="cayu-specification", workload_token=f"product-brief-{route}",
            )
            self.assertEqual(accepted["status"], "201 Created", route)
            stored = design_store.get_artifact(artifact_id=accepted_body["artifact_id"])
            self.assertEqual(stored["content"]["route"], route)
            self.assertEqual(stored["review_status"], "DRAFT")

        incomplete_brief = {
            "project_id": project.project_id,
            "artifact_type": "PRODUCT_BRIEF",
            "content": {
                "mandate": "Governed product brief",
                "sponsor": "Project sponsor",
                "problem_statement": "Documented problem",
                "route": "B",
                "source_bundle_digest_sha256": "e" * 64,
            },
            "evidence_refs": ["evidence:product-brief:missing-route-case"],
        }
        rejected_brief, _ = self.request(
            "POST", "/v1/design/artifacts", incomplete_brief,
            principal="cayu-specification", workload_token="product-brief-incomplete",
        )
        self.assertEqual(rejected_brief["status"], "400 Bad Request")

        denied_submit, _ = self.request(
            "POST", "/v1/design/artifacts", payload,
            principal="cayu-read-only", workload_token="read-only-token",
        )
        self.assertEqual(denied_submit["status"], "403 Forbidden")

        denied_read, _ = self.request(
            "GET", f"/v1/design/artifacts/{artifact_id}",
            principal="cayu-submit-only", workload_token="submit-only-token",
        )
        self.assertEqual(denied_read["status"], "403 Forbidden")

        elevated_payload = {**payload, "review_status": "APPROVED"}
        denied_elevation, _ = self.request(
            "POST", "/v1/design/artifacts", elevated_payload,
            principal="cayu-specification", workload_token="elevation-token",
        )
        self.assertEqual(denied_elevation["status"], "400 Bad Request")

        acceptance = {
            "snapshot_id": "snapshot-not-authorized",
            "snapshot_digest": "b" * 64,
            "result": "ACCEPTED",
            "evidence": {"verification_id": "verification-not-authorized"},
        }
        denied_acceptance, _ = self.request(
            "POST", "/v1/design/acceptance", acceptance,
            principal="cayu-specification", workload_token="workload-cannot-approve",
        )
        self.assertEqual(denied_acceptance["status"], "403 Forbidden")


    def test_design_artifact_readback_requires_design_read_and_returns_verified_record(self):
        from scc_core.design_standard import DesignStandardStore

        project = self.service.store.create_project("Design readback API")
        design_store = DesignStandardStore(self.service.store.database)
        content = {
            "source_bundle_digest_sha256": "b" * 64,
            "requirements": [{"requirement_id": "REQ-API-01"}],
        }
        artifact_id = design_store.record_artifact(
            project_id=project.project_id,
            artifact_type="REQUIREMENTS_SPECIFICATION",
            content=content,
            owner_id="cayu-workload",
            evidence_refs=["evidence:bundle:api"],
        )

        self.app = create_app(
            self.service,
            "unit-test-token",
            principal_resolver=lambda _env: AuthenticatedPrincipal(
                "readback-workload", frozenset({"design:read"}), "test-issuer"
            ),
            design_standard_store=design_store,
        )
        result, response = self.request(
            "GET", f"/v1/design/artifacts/{artifact_id}",
            principal="readback-workload",
        )
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(response["artifact_id"], artifact_id)
        self.assertEqual(response["project_id"], project.project_id)
        self.assertEqual(response["artifact_type"], "REQUIREMENTS_SPECIFICATION")
        self.assertEqual(response["content"], content)
        self.assertEqual(response["evidence_refs"], ["evidence:bundle:api"])
        self.assertEqual(response["review_status"], "DRAFT")

        self.app = create_app(
            self.service,
            "unit-test-token",
            principal_resolver=lambda _env: AuthenticatedPrincipal(
                "write-only", frozenset({"design:manage"}), "test-issuer"
            ),
            design_standard_store=design_store,
        )
        denied, body = self.request(
            "GET", f"/v1/design/artifacts/{artifact_id}",
            principal="write-only",
        )
        self.assertEqual(denied["status"], "403 Forbidden")
        self.assertEqual(body["error"], "forbidden")


    def test_design_verification_and_acceptance_take_actor_only_from_trusted_principal(self):
        calls = []

        class FakeDesignStandardStore:
            def verify_execution(self, **kwargs):
                calls.append(("verify", kwargs))
                return "verification-api"

            def accept(self, **kwargs):
                calls.append(("accept", kwargs))
                return "acceptance-api"

        design_store = FakeDesignStandardStore()
        self.app = create_app(
            self.service,
            "unit-test-token",
            principal_resolver=lambda environ: AuthenticatedPrincipal(
                environ["scc.authenticated_principal"],
                frozenset({"design:verify", "design:accept"}),
                "test-issuer",
            ),
            design_standard_store=design_store,
        )
        verify_body = {
            "snapshot_id": "snapshot-api",
            "snapshot_digest": "a" * 64,
            "authorization_id": "authorization-api",
            "intent_id": "intent-api",
            "evidence": {"qcid": {"assessment_id": "qcid-api"}},
        }
        verified, verify_result = self.request(
            "POST", "/v1/design/verifications", verify_body,
            principal="trusted-verifier",
        )
        self.assertEqual(verified["status"], "201 Created")
        self.assertEqual(verify_result["verification_id"], "verification-api")
        self.assertEqual(calls[0][1]["verified_by"], "trusted-verifier")

        acceptance_body = {
            "snapshot_id": "snapshot-api",
            "snapshot_digest": "a" * 64,
            "result": "ACCEPTED",
            "evidence": {"verification_id": "verification-api"},
        }
        accepted, accept_result = self.request(
            "POST", "/v1/design/acceptance", acceptance_body,
            principal="trusted-scc-acceptor",
        )
        self.assertEqual(accepted["status"], "201 Created")
        self.assertEqual(accept_result["acceptance_id"], "acceptance-api")
        self.assertEqual(calls[1][1]["accepted_by"], "trusted-scc-acceptor")

        spoofed, spoofed_body = self.request(
            "POST", "/v1/design/acceptance",
            {**acceptance_body, "accepted_by": "attacker"},
            principal="trusted-scc-acceptor",
        )
        self.assertEqual(spoofed["status"], "400 Bad Request")
        self.assertIn("unsupported", spoofed_body["error"])
        self.assertEqual(len(calls), 2)

    def test_design_acceptance_requires_trusted_principal_and_permission(self):
        class FakeDesignStandardStore:
            def accept(self, **_kwargs):
                raise AssertionError("acceptance must not be invoked")

        body = {
            "snapshot_id": "snapshot-api",
            "snapshot_digest": "a" * 64,
            "result": "ACCEPTED",
            "evidence": {"verification_id": "verification-api"},
        }
        self.app = create_app(
            self.service, "unit-test-token",
            design_standard_store=FakeDesignStandardStore(),
        )
        missing_identity, _ = self.request(
            "POST", "/v1/design/acceptance", body, principal="untrusted",
        )
        self.assertEqual(missing_identity["status"], "403 Forbidden")

        self.app = create_app(
            self.service, "unit-test-token",
            principal_resolver=lambda _env: AuthenticatedPrincipal(
                "viewer", frozenset({"design:verify"}), "test-issuer"
            ),
            design_standard_store=FakeDesignStandardStore(),
        )
        missing_permission, _ = self.request(
            "POST", "/v1/design/acceptance", body, principal="viewer",
        )
        self.assertEqual(missing_permission["status"], "403 Forbidden")


    def test_route_a_acceptance_invokes_a12_finalizer_with_trusted_principal(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        calls = []

        class FileBackedDesignStore:
            database = str(Path(self.temp.name) / "scc.sqlite3")

            def accept(self, **kwargs):
                assert kwargs["accepted_by"] == "trusted-scc-acceptor"
                return "acceptance-http-a12"

        def finalize(**kwargs):
            calls.append(kwargs)
            return SimpleNamespace(
                verification_id="verification-http-a12",
                acceptance_id="acceptance-http-a12",
                phase_evidence_id="phase-evidence-http-a12",
                phase_digest_sha256="d" * 64,
            )

        self.app = create_app(
            self.service,
            "unit-test-token",
            principal_resolver=lambda _env: AuthenticatedPrincipal(
                "trusted-scc-acceptor", frozenset({"design:accept"}), "test-issuer"
            ),
            design_standard_store=FileBackedDesignStore(),
        )
        with patch("scc_core.route_a_a12.preflight_route_a_acceptance", return_value=True) as preflight, patch(
            "scc_core.route_a_a12.finalize_route_a_acceptance", side_effect=finalize
        ):
            response, payload = self.request(
                "POST",
                "/v1/design/acceptance",
                {
                    "snapshot_id": "snapshot-http-a12",
                    "snapshot_digest": "c" * 64,
                    "result": "ACCEPTED",
                    "evidence": {
                        "verification_id": "verification-http-a12",
                        "authorization_id": "authorization-http-a12",
                        "intent_id": "intent-http-a12",
                        "snapshot_id": "snapshot-http-a12",
                        "snapshot_digest": "c" * 64,
                    },
                },
                principal="trusted-scc-acceptor",
            )
        self.assertEqual(response["status"], "201 Created")
        self.assertEqual(payload["acceptance_id"], "acceptance-http-a12")
        self.assertEqual(payload["route_a_a11"]["phase_evidence_id"], "phase-evidence-http-a12")
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["database"], FileBackedDesignStore.database)
        self.assertEqual(calls[0]["acceptor_principal"].principal_id, "trusted-scc-acceptor")


    def test_route_a_http_acceptance_reuses_real_sqlite_decision_after_finalizer_interruption(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from scc_core.design_standard import DesignStandardStore

        database = str(Path(self.temp.name) / "scc.sqlite3")
        design = DesignStandardStore(database)
        snapshot_id = "snapshot-durable-a12"
        snapshot_digest = "c" * 64
        acceptance_evidence = {
            "verification_id": "verification-durable-a12",
            "authorization_id": "authorization-durable-a12",
            "intent_id": "intent-durable-a12",
            "snapshot_id": snapshot_id,
            "snapshot_digest": snapshot_digest,
        }
        with sqlite3.connect(database) as conn:
            conn.execute(
                "INSERT INTO projects(project_id,name,description,status,created_at) VALUES(?,?,?,?,?)",
                ("project-durable-a12", "A12 recovery test", "test fixture", "ACTIVE", "2026-12-28T00:00:00Z"),
            )
            conn.execute(
                "INSERT INTO design_snapshots(snapshot_id,project_id,route,revision,digest,manifest_json,status,created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                (snapshot_id, "project-durable-a12", "A", 1, snapshot_digest, "{}", "VERIFIED", "snapshot-owner", "2026-12-28T00:00:00Z"),
            )
            conn.execute(
                "INSERT INTO design_verifications(verification_id,snapshot_id,snapshot_digest,authorization_id,intent_id,evidence_json,verified_by,created_at) VALUES(?,?,?,?,?,?,?,?)",
                ("verification-durable-a12", snapshot_id, snapshot_digest, "authorization-durable-a12", "intent-durable-a12", "{}", "execution-verifier", "2026-12-28T00:00:00Z"),
            )

        principal = AuthenticatedPrincipal(
            "scc-acceptor-durable", frozenset({"design:accept"}), "trusted-test-issuer"
        )
        body = {
            "snapshot_id": snapshot_id,
            "snapshot_digest": snapshot_digest,
            "result": "ACCEPTED",
            "evidence": acceptance_evidence,
        }

        def build_app_with_fresh_store():
            return create_app(
                self.service,
                "unit-test-token",
                principal_resolver=lambda _env: principal,
                design_standard_store=DesignStandardStore(database),
            )

        self.app = build_app_with_fresh_store()
        with patch("scc_core.route_a_a12.preflight_route_a_acceptance", return_value=True), patch(
            "scc_core.route_a_a12.finalize_route_a_acceptance",
            side_effect=RuntimeError("simulated process interruption after durable acceptance"),
        ):
            interrupted, interrupted_payload = self.request(
                "POST", "/v1/design/acceptance", body, principal="trusted-acceptance-request"
            )
        self.assertEqual(interrupted["status"], "500 Internal Server Error")
        self.assertEqual(interrupted_payload["error"], "internal_error")

        # A new store/app instance models a process restart; the decision is
        # read back from the actual SQLite file, not a test double.
        persisted = DesignStandardStore(database)
        with sqlite3.connect(database) as conn:
            rows = conn.execute(
                "SELECT acceptance_id,result,accepted_by FROM design_acceptance WHERE snapshot_id=?",
                (snapshot_id,),
            ).fetchall()
        self.assertEqual(len(rows), 1)
        acceptance_id, result, accepted_by = rows[0]
        self.assertEqual(result, "ACCEPTED")
        self.assertEqual(accepted_by, principal.principal_id)
        self.assertEqual(persisted.get_acceptance(acceptance_id=acceptance_id)["evidence"], acceptance_evidence)

        self.app = build_app_with_fresh_store()
        recovered_result = SimpleNamespace(
            verification_id="verification-durable-a12",
            acceptance_id=acceptance_id,
            phase_evidence_id="phase-evidence-durable-a12",
            phase_digest_sha256="d" * 64,
        )
        with patch("scc_core.route_a_a12.preflight_route_a_acceptance", return_value=True), patch(
            "scc_core.route_a_a12.finalize_route_a_acceptance",
            return_value=recovered_result,
        ) as finalizer:
            recovered, recovered_payload = self.request(
                "POST", "/v1/design/acceptance", body, principal="trusted-acceptance-request"
            )
        self.assertEqual(recovered["status"], "201 Created")
        self.assertEqual(recovered_payload["acceptance_id"], acceptance_id)
        self.assertEqual(
            recovered_payload["route_a_a11"]["phase_evidence_id"],
            "phase-evidence-durable-a12",
        )
        self.assertEqual(finalizer.call_count, 1)
        with sqlite3.connect(database) as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM design_acceptance WHERE snapshot_id=?",
                (snapshot_id,),
            ).fetchone()[0]
        self.assertEqual(count, 1)



    def test_route_a_acceptance_preflight_failure_prevents_acceptance_write(self):
        from unittest.mock import patch
        from scc_core.errors import ConflictError

        calls = []

        class FileBackedDesignStore:
            database = str(Path(self.temp.name) / "preflight.sqlite3")

            def accept(self, **kwargs):
                calls.append(kwargs)
                raise AssertionError("acceptance write must not run after failed A12 preflight")

        self.app = create_app(
            self.service,
            "unit-test-token",
            principal_resolver=lambda _env: AuthenticatedPrincipal(
                "trusted-scc-acceptor", frozenset({"design:accept"}), "test-issuer"
            ),
            design_standard_store=FileBackedDesignStore(),
        )
        with patch(
            "scc_core.route_a_a12.preflight_route_a_acceptance",
            side_effect=ConflictError("A12 A11 scope mismatch"),
        ) as preflight, patch(
            "scc_core.route_a_a12.finalize_route_a_acceptance"
        ) as finalizer:
            response, payload = self.request(
                "POST",
                "/v1/design/acceptance",
                {
                    "snapshot_id": "snapshot-preflight",
                    "snapshot_digest": "c" * 64,
                    "result": "ACCEPTED",
                    "evidence": {
                        "verification_id": "verification-preflight",
                        "authorization_id": "authorization-preflight",
                        "intent_id": "intent-preflight",
                        "snapshot_id": "snapshot-preflight",
                        "snapshot_digest": "c" * 64,
                    },
                },
                principal="trusted-scc-acceptor",
            )
        self.assertEqual(response["status"], "409 Conflict")
        self.assertIn("A12 A11 scope mismatch", payload["error"])
        preflight.assert_called_once()
        finalizer.assert_not_called()
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()


class CockpitReadModelAPITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = SQLiteStore(Path(self.temp.name) / "cockpit.sqlite3")
        self.service = SCCService(self.store, NoopRuntime(), AllowAuthorizer())

        def resolver(environ):
            principal_id = environ.get("scc.authenticated_principal")
            if not isinstance(principal_id, str) or not principal_id.strip():
                return None
            project_id = environ.get("scc.test_project_id")
            return AuthenticatedPrincipal(
                principal_id,
                frozenset({f"cockpit:project:{project_id}:read"}),
                "test-operator-issuer",
            )

        self.app = create_app(
            self.service, "unit-test-token", principal_resolver=resolver
        )
        self.project = self.store.create_project("Cockpit read model project")

    def tearDown(self):
        self.temp.cleanup()

    def request(self, path, *, principal=None, query=""):
        environ = {
            "REQUEST_METHOD": "GET",
            "PATH_INFO": path,
            "QUERY_STRING": query,
            "CONTENT_LENGTH": "0",
            "wsgi.input": io.BytesIO(b""),
            "HTTP_AUTHORIZATION": "Bearer unit-test-token",
            "scc.authenticated_principal": principal,
            "scc.test_project_id": self.project.project_id,
        }
        captured = {}

        def start_response(status, headers):
            captured["status"] = status

        payload = b"".join(self.app(environ, start_response))
        return captured["status"], json.loads(payload)

    def test_project_read_requires_verified_project_scoped_principal(self):
        status, body = self.request(
            f"/v1/cockpit/projects/{self.project.project_id}"
        )
        self.assertEqual(status, "403 Forbidden")
        self.assertEqual(body["error"], "forbidden")

    def test_project_read_returns_canonical_scc_projection(self):
        status, body = self.request(
            f"/v1/cockpit/projects/{self.project.project_id}",
            principal="operator-1",
        )
        self.assertEqual(status, "200 OK")
        self.assertEqual(body["source_system"], "SCC")
        self.assertEqual(body["resource_id"], self.project.project_id)
        self.assertEqual(body["freshness"], "FRESH")
        self.assertEqual(body["data"]["project"]["project_id"], self.project.project_id)
        self.assertEqual(body["data"]["tasks"], [])
        self.assertEqual(body["data"]["operations"], [])

    def test_project_read_returns_canonical_task_projection(self):
        task = self.store.create_task(
            self.project.project_id, "Verify cockpit task projection"
        )
        status, body = self.request(
            f"/v1/cockpit/projects/{self.project.project_id}",
            principal="operator-1",
        )
        self.assertEqual(status, "200 OK")
        self.assertEqual(
            [item["task_id"] for item in body["data"]["tasks"]],
            [task.task_id],
        )
        self.assertEqual(body["data"]["tasks"][0]["title"], task.title)

    def test_project_read_rejects_out_of_scope_project(self):
        other = self.store.create_project("Out of scope")
        status, body = self.request(
            f"/v1/cockpit/projects/{other.project_id}",
            principal="operator-1",
        )
        self.assertEqual(status, "403 Forbidden")
        self.assertEqual(body["error"], "forbidden")

    def test_project_read_enforces_bounded_task_limit(self):
        status, body = self.request(
            f"/v1/cockpit/projects/{self.project.project_id}",
            principal="operator-1",
            query="task_limit=101",
        )
        self.assertEqual(status, "400 Bad Request")
        self.assertIn("between 1 and 100", body["error"])

    def test_project_read_enforces_bounded_operation_limit(self):
        status, body = self.request(
            f"/v1/cockpit/projects/{self.project.project_id}",
            principal="operator-1",
            query="operation_limit=101",
        )
        self.assertEqual(status, "400 Bad Request")
        self.assertIn("operation_limit must be between 1 and 100", body["error"])

    def test_project_read_rejects_duplicate_query_parameters(self):
        status, body = self.request(
            f"/v1/cockpit/projects/{self.project.project_id}",
            principal="operator-1",
            query="task_limit=10&task_limit=100",
        )
        self.assertEqual(status, "400 Bad Request")
        self.assertIn("duplicate cockpit query parameter", body["error"])
