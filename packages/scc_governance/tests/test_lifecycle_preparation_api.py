from __future__ import annotations

import io
import json
import hashlib
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from scc_core.api import create_app
from scc_core.identity import AuthenticatedPrincipal
from scc_core.planning import PlannedTask
from scc_core.service import SCCService
from scc_core.store import SQLiteStore


class NoopRuntime:
    runtime_name = "noop"

    def submit(self, request):
        raise AssertionError("lifecycle preparation must not dispatch")

    def inspect(self, execution_id):
        raise AssertionError("lifecycle preparation must not inspect CAYU")


@dataclass
class FakeEvidence:
    payload: dict

    def to_dict(self):
        return dict(self.payload)


@dataclass
class FakePreparationResult:
    evidence: FakeEvidence


def resolver(environ):
    principal_id = environ.get("test.principal")
    if not principal_id:
        return None
    return AuthenticatedPrincipal(
        principal_id,
        frozenset({"lifecycle:prepare"}),
        "test-issuer",
    )


def request(app, *, body, principal="owner-1"):
    raw = json.dumps(body).encode("utf-8")
    environ = {
        "REQUEST_METHOD": "POST",
        "PATH_INFO": "/v1/lifecycle/preparations",
        "QUERY_STRING": "",
        "CONTENT_LENGTH": str(len(raw)),
        "wsgi.input": io.BytesIO(raw),
        "HTTP_AUTHORIZATION": "Bearer test-token",
        "test.principal": principal,
    }
    captured = {}

    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = dict(headers)

    response = b"".join(app(environ, start_response))
    return captured, json.loads(response)


def evidence_for(context, *, principal_id="owner-1", request_id="req-1",
                 context_digest=None):
    payload = {
        "schema_version": 1,
        "principal_id": principal_id,
        "request_id": request_id,
        "stage_id": "PREPARACION_ENCARGO",
        "project_id": context.project["project_id"],
        "objective_id": context.objective["objective_id"],
        "plan_id": context.plan_revision["plan_id"],
        "plan_revision": context.plan_revision["revision"],
        "task_id": context.current_task["task_id"],
        "context_digest": context_digest or context.context_digest,
        "need_assessment_digest": "b" * 64,
        "selected_agents": ("sdlc.software_engineer",),
        "selection_rationale": "Test adapter uses the existing OPC preparation seam contract.",
        "manifest_ids": ("manifest-1",),
        "manifest_digests": ("c" * 64,),
        "assignment_context_digests": ("d" * 64,),
        "prompt_tests_passed": (True,),
        "model_profile_ref": "model-profile:test",
        "policy_ref": "policy:test",
        "tools_ref": "tools:restricted",
        "readiness": "PREPARED_PENDING_SCC_APPROVAL",
        "requires_scc_approval": True,
    }
    payload["preparation_id"] = "prep-" + SQLiteStore.digest_payload(payload)[:24]
    payload["evidence_digest"] = SQLiteStore.digest_payload(payload)
    return payload


class TestLifecyclePreparationAPI:
    def setup(self, tmp_path):
        self.database = tmp_path / "scc.sqlite3"
        self.store = SQLiteStore(self.database)
        self.service = SCCService(self.store, NoopRuntime())
        self.project = self.store.create_project("Lifecycle API project", "D3-C test")
        self.objective = self._director().create_objective(
            self.project.project_id, "Complete lifecycle preparation"
        )
        self.task = self.store.create_task(
            self.project.project_id, "Prepare package", "Prepare package for review"
        )
        self.plan = self._director().create_plan_revision(
            self.objective.objective_id,
            [PlannedTask(task_id=self.task.task_id, priority=80)],
        )
        self._director().publish_plan_revision(self.plan.plan_id)

    def _director(self):
        from scc_core.project_director import ProjectDirectorStore
        return ProjectDirectorStore(self.database)

    def body(self):
        return {
            "request_id": "req-1",
            "stage_id": "PREPARACION_ENCARGO",
            "project_id": self.project.project_id,
            "objective_id": self.objective.objective_id,
            "plan_id": self.plan.plan_id,
            "task_id": self.task.task_id,
        }

    def test_authenticated_api_assembles_context_persists_and_reads_back(self, tmp_path):
        self.setup(tmp_path)
        calls = []

        def adapter(context):
            calls.append(context.context_digest)
            return FakePreparationResult(FakeEvidence(evidence_for(context)))

        app = create_app(
            self.service, "test-token", principal_resolver=resolver,
            lifecycle_preparation_adapter=adapter,
        )
        status, result = request(app, body=self.body())

        assert status["status"] == "201 Created"
        assert result["readiness"] == "PREPARED_PENDING_SCC_APPROVAL"
        assert result["requires_scc_approval"] is True
        assert result["created"] is True
        assert calls and calls[0] == result["context_digest"]
        persisted = self.store.get_lifecycle_preparation(result["preparation_id"])
        assert persisted["context_digest"] == result["context_digest"]
        assert persisted["principal_id"] == "owner-1"
        assert persisted["stage_id"] == "PREPARACION_ENCARGO"

    def test_missing_verified_principal_fails_before_adapter(self, tmp_path):
        self.setup(tmp_path)
        calls = []
        app = create_app(
            self.service, "test-token", principal_resolver=resolver,
            lifecycle_preparation_adapter=lambda context: calls.append(context),
        )
        status, result = request(app, body=self.body(), principal=None)
        assert status["status"] == "403 Forbidden"
        assert result["error"] == "forbidden"
        assert calls == []

    def test_adapter_evidence_cannot_change_authenticated_scope(self, tmp_path):
        self.setup(tmp_path)

        def adapter(context):
            return FakePreparationResult(FakeEvidence(
                evidence_for(context, principal_id="forged-principal")
            ))

        app = create_app(
            self.service, "test-token", principal_resolver=resolver,
            lifecycle_preparation_adapter=adapter,
        )
        status, result = request(app, body=self.body())
        assert status["status"] == "403 Forbidden"
        assert result["error"] == "forbidden"

    def test_preparation_route_rejects_wrong_stage_before_adapter(self, tmp_path):
        self.setup(tmp_path)
        calls = []
        app = create_app(
            self.service, "test-token", principal_resolver=resolver,
            lifecycle_preparation_adapter=lambda context: calls.append(context),
        )
        body = self.body()
        body["stage_id"] = "EJECUCION"
        status, result = request(app, body=body)
        assert status["status"] == "400 Bad Request"
        assert "restricted to PREPARACION_ENCARGO" in result["error"]
        assert calls == []

    def test_missing_adapter_fails_closed(self, tmp_path):
        self.setup(tmp_path)
        app = create_app(self.service, "test-token", principal_resolver=resolver)
        status, result = request(app, body=self.body())
        assert status["status"] == "503 Service Unavailable"
        assert result["error"] == "runtime_unavailable"


    def test_adapter_cannot_mutate_assembled_context_after_digest_validation(self, tmp_path):
        self.setup(tmp_path)

        def mutating_adapter(context):
            context.project["name"] = "mutated after context digest"
            return FakePreparationResult(FakeEvidence(evidence_for(context)))

        app = create_app(
            self.service, "test-token", principal_resolver=resolver,
            lifecycle_preparation_adapter=mutating_adapter,
        )
        status, result = request(app, body=self.body())
        assert status["status"] == "409 Conflict"
        assert "context was mutated" in result["error"]


    def test_same_principal_and_request_id_replays_without_reinvoking_opc_adapter(self, tmp_path):
        self.setup(tmp_path)
        calls = []

        def adapter(context):
            calls.append(context.context_digest)
            return FakePreparationResult(FakeEvidence(evidence_for(context)))

        app = create_app(
            self.service, "test-token", principal_resolver=resolver,
            lifecycle_preparation_adapter=adapter,
        )
        first_status, first = request(app, body=self.body())
        second_status, second = request(app, body=self.body())
        assert first_status["status"] == "201 Created"
        assert second_status["status"] == "200 OK"
        assert first["preparation_id"] == second["preparation_id"]
        assert first["event_id"] == second["event_id"]
        assert second["created"] is False
        assert len(calls) == 1


    def test_transversal_event_is_enqueued_after_readback_and_replay_is_idempotent(self, tmp_path):
        self.setup(tmp_path)
        from scc_core.lifecycle_context import LifecycleContextAssembler
        from scc_core.transversal_agents import TransversalAgentCoordinator, TransversalAgentEventStore
        phases = [
            "RECEPCION_CONTINUIDAD", "INVESTIGACION_CLASIFICACION", "DISCOVERY",
            "PREFACTIBILIDAD", "FACTIBILIDAD", "DECISION_INVERSION_SCC",
            "DEFINICION_PRODUCTO_REQUISITOS", "SNAPSHOT_AUTORIZACION",
            "DISPATCH_EJECUCION", "RESULTADOS_EVIDENCIA",
            "QCID_ACEPTACION", "REPLANIFICACION_CONTINUIDAD",
        ]
        intake = {
            "project_id": self.project.project_id, "request_id": "req-1",
            "lifecycle_route": "A", "status": "ROUTE_SELECTED",
            "lifecycle_phases": phases,
        }
        encoded = json.dumps(intake, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE scc_project_intakes (
                intake_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, request_id TEXT NOT NULL,
                lifecycle_route TEXT NOT NULL, status TEXT NOT NULL, content_json TEXT NOT NULL,
                content_digest_sha256 TEXT NOT NULL, created_at TEXT NOT NULL,
                UNIQUE(project_id, request_id)
            )""")
            db.execute("INSERT INTO scc_project_intakes VALUES(?,?,?,?,?,?,?,?)", (
                "intake-1", self.project.project_id, "req-1", "A", "ROUTE_SELECTED",
                encoded, digest, "2026-12-28T00:00:00+00:00",
            ))
            db.execute("""CREATE TABLE route_a_phase_records (
                project_id TEXT NOT NULL, request_id TEXT NOT NULL, phase_id TEXT NOT NULL,
                route TEXT NOT NULL, state TEXT NOT NULL, digest_sha256 TEXT NOT NULL,
                decided_by TEXT NOT NULL, decided_at TEXT NOT NULL,
                PRIMARY KEY(project_id, request_id, phase_id)
            )""")
            db.executemany("INSERT INTO route_a_phase_records VALUES(?,?,?,?,?,?,?,?)", [
                (
                    self.project.project_id, "req-1", f"A{phase}", "ROUTE_A", "ACCEPTED",
                    hashlib.sha256(f"route-a-phase-A{phase}".encode("utf-8")).hexdigest(),
                    "scc-reviewer", "2026-12-28T00:01:00+00:00",
                )
                for phase in range(1, 8)
            ])
        route_resolver = lambda project_id, request_id: LifecycleContextAssembler.resolve_preparation_route(
            self.database, project_id=project_id, request_id=request_id,
        )
        route_progress_resolver = lambda project_id, request_id, route: LifecycleContextAssembler.resolve_route_progress(
            self.database, project_id=project_id, request_id=request_id, route=route,
        )
        event_store = TransversalAgentEventStore(self.database)
        coordinator = TransversalAgentCoordinator(event_store, {})
        calls = []

        def adapter(context):
            calls.append(context.context_digest)
            assert context.route_id == "A"
            assert context.route_phase_id == "SNAPSHOT_AUTORIZACION"
            assert context.route_progress["accepted_count"] == 7
            assert context.route_progress["next_phase_id"] == "A8"
            return FakePreparationResult(FakeEvidence(evidence_for(context)))

        app = create_app(
            self.service, "test-token", principal_resolver=resolver,
            lifecycle_preparation_adapter=adapter,
            lifecycle_route_resolver=route_resolver,
            lifecycle_route_progress_resolver=route_progress_resolver,
            transversal_event_coordinator=coordinator,
        )
        first_status, first = request(app, body=self.body())
        second_status, second = request(app, body=self.body())
        assert first_status["status"] == "201 Created"
        assert second_status["status"] == "200 OK"
        assert first["transversal_event_id"] == second["transversal_event_id"]
        assert first["transversal_event_id"] is not None
        assert len(calls) == 1
        assert event_store.list_pending_event_ids(limit=10) == (first["transversal_event_id"],)
        deliveries = event_store.list_deliveries(first["transversal_event_id"])
        assert {item.agent_role for item in deliveries} == {"PROJECT_DIRECTOR", "MEMORY_MANAGER", "QCID"}
        assert all(item.state == "PENDING" for item in deliveries)
        assert event_store.get_event(first["transversal_event_id"]).authorization_id is None

    def test_authenticated_principal_without_lifecycle_permission_is_rejected(self, tmp_path):
        self.setup(tmp_path)
        calls = []

        def unprivileged_resolver(environ):
            return AuthenticatedPrincipal(
                "owner-1", frozenset({"copilot:use"}), "test-issuer"
            )

        app = create_app(
            self.service, "test-token", principal_resolver=unprivileged_resolver,
            lifecycle_preparation_adapter=lambda context: calls.append(context),
        )
        status, result = request(app, body=self.body())
        assert status["status"] == "403 Forbidden"
        assert result["error"] == "forbidden"
        assert calls == []

    def test_reusing_request_id_after_context_changes_returns_conflict(self, tmp_path):
        self.setup(tmp_path)
        calls = []

        def adapter(context):
            calls.append(context.context_digest)
            return FakePreparationResult(FakeEvidence(evidence_for(context)))

        app = create_app(
            self.service, "test-token", principal_resolver=resolver,
            lifecycle_preparation_adapter=adapter,
        )
        first_status, _ = request(app, body=self.body())
        assert first_status["status"] == "201 Created"

        from scc_core.project_memory import ProjectMemoryStore
        ProjectMemoryStore(self.database).add_memory(
            project_id=self.project.project_id,
            category="FACT",
            content="A new authoritative project constraint.",
            source_type="MANUAL",
            source_ref="test:changed-context",
        )
        second_status, second = request(app, body=self.body())
        assert second_status["status"] == "409 Conflict"
        assert "different lifecycle context" in second["error"]
        assert len(calls) == 1
