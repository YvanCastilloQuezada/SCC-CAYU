from __future__ import annotations

import io
import json
import sqlite3

from scc_core.api import create_app
from scc_core.identity import AuthenticatedPrincipal
from scc_core.motor_registry import MotorRegistry
from scc_core.planning import PlannedTask
from scc_core.project_director import ProjectDirectorStore
from scc_core.service import SCCService
from scc_core.store import SQLiteStore
from scc_core.design_standard import DesignStandardStore
from scc_core.specification_verification_receipt import (
    compute_verification_link_digest,
    compute_verification_plan_digest,
)
import hashlib


class NoopRuntime:
    runtime_name = "noop"

    def submit(self, request):
        raise AssertionError("specification context lookup must not dispatch")

    def inspect(self, execution_id):
        raise AssertionError("specification context lookup must not inspect CAYU")


def _workload_resolver(environ):
    if not environ.get("HTTP_X_SCC_WORKLOAD_TOKEN"):
        return None
    permissions = frozenset(environ.get("test.permissions", {"specification:context:read"}))
    motor_id = environ.get("test.motor_id", "motor-spec-test")
    principal_id = environ.get("test.principal_id", "cayu-spec-worker")
    return AuthenticatedPrincipal(
        principal_id, permissions, "test-issuer", motor_id,
    )


def _request(
    app, body=None, *, path="/v1/specification/context", method="POST",
    workload_token=True, permissions=None, motor_id=None, principal_id=None,
):
    raw = b"" if body is None else json.dumps(body).encode("utf-8")
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "QUERY_STRING": "",
        "CONTENT_LENGTH": str(len(raw)),
        "wsgi.input": io.BytesIO(raw),
        "HTTP_AUTHORIZATION": "Bearer test-token",
    }
    if workload_token:
        environ["HTTP_X_SCC_WORKLOAD_TOKEN"] = "test-workload-token"
    if permissions is not None:
        environ["test.permissions"] = permissions
    if motor_id is not None:
        environ["test.motor_id"] = motor_id
    if principal_id is not None:
        environ["test.principal_id"] = principal_id
    captured = {}

    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = dict(headers)

    response = b"".join(app(environ, start_response))
    return captured, json.loads(response)


def _seed_route_a(database, project_id, request_id):
    phase_names = [
        "RECEPCION_CONTINUIDAD", "INVESTIGACION_CLASIFICACION", "DISCOVERY",
        "PREFACTIBILIDAD", "FACTIBILIDAD", "DECISION_INVERSION_SCC",
        "DEFINICION_PRODUCTO_REQUISITOS", "SNAPSHOT_AUTORIZACION",
        "DISPATCH_EJECUCION", "RESULTADOS_EVIDENCIA",
        "QCID_ACEPTACION", "REPLANIFICACION_CONTINUIDAD",
    ]
    intake = {
        "project_id": project_id,
        "request_id": request_id,
        "project_kind": "NEW",
        "description": "A new governed software product.",
        "lifecycle_route": "A",
        "status": "ROUTE_SELECTED",
        "lifecycle_phases": phase_names,
    }
    encoded = json.dumps(intake, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    import hashlib
    digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    with sqlite3.connect(database) as db:
        db.execute("""CREATE TABLE scc_project_intakes (
            project_id TEXT NOT NULL, request_id TEXT NOT NULL,
            lifecycle_route TEXT NOT NULL, status TEXT NOT NULL,
            content_json TEXT NOT NULL, content_digest_sha256 TEXT NOT NULL
        )""")
        db.execute(
            "INSERT INTO scc_project_intakes VALUES(?,?,?,?,?,?)",
            (project_id, request_id, "A", "ROUTE_SELECTED", encoded, digest),
        )
        db.execute("""CREATE TABLE route_a_phase_records (
            project_id TEXT NOT NULL, request_id TEXT NOT NULL, phase_id TEXT NOT NULL,
            route TEXT NOT NULL, state TEXT NOT NULL, digest_sha256 TEXT NOT NULL,
            decided_by TEXT NOT NULL, decided_at TEXT NOT NULL,
            PRIMARY KEY(project_id, request_id, phase_id)
        )""")
        for index in range(1, 6):
            db.execute(
                "INSERT INTO route_a_phase_records VALUES(?,?,?,?,?,?,?,?)",
                (
                    project_id, request_id, f"A{index}", "ROUTE_A", "ACCEPTED",
                    f"{index:064x}", "scc-reviewer",
                    f"2026-12-28T00:{index:02d}:00+00:00",
                ),
            )


def _setup(tmp_path):
    database = tmp_path / "scc.sqlite3"
    store = SQLiteStore(database)
    project = store.create_project(
        "A6/A7 specification context",
        "Test project for the workload context endpoint.",
    )
    task = store.create_task(project.project_id, "Produce A6 specification", "Draft product requirements.")
    director = ProjectDirectorStore(database)
    objective = director.create_objective(project.project_id, "Define product requirements")
    _seed_route_a(database, project.project_id, "request-a6")
    plan = director.create_plan_revision(
        objective.objective_id,
        [PlannedTask(task_id=task.task_id, priority=80)],
        request_id="request-a6",
    )
    director.publish_plan_revision(plan.plan_id)
    registry = MotorRegistry(database)
    registry.register_motor("motor-spec-test", "CAYU", created_by="test-operator")
    registry.bind_principal(
        "test-issuer", "cayu-spec-worker", "motor-spec-test", created_by="test-operator",
    )
    app = create_app(
        SCCService(store, NoopRuntime()),
        "test-token",
        workload_principal_resolver=_workload_resolver,
    )
    return app, project, objective, plan, task


def _body(project, objective, plan, task):
    return {
        "project_id": project.project_id,
        "request_id": "request-a6",
        "objective_id": objective.objective_id,
        "plan_id": plan.plan_id,
        "task_id": task.task_id,
        "target_phase_id": "A6",
    }


def test_workload_reads_exact_digest_bound_a6_context_from_scc(tmp_path):
    app, project, objective, plan, task = _setup(tmp_path)

    status, result = _request(app, _body(project, objective, plan, task))

    assert status["status"] == "200 OK"
    assert result["contract"] == "scc.specification.context.v1"
    assert result["principal_id"] == "cayu-spec-worker"
    assert result["project_id"] == project.project_id
    assert result["request_id"] == "request-a6"
    assert result["route_id"] == "A"
    assert result["route_phase_id"] == "A6"
    assert result["lifecycle_stage_id"] == "DEFINICION"
    assert result["route_progress"]["next_phase_id"] == "A6"
    assert result["lifecycle_context"]["objective"]["objective_id"] == objective.objective_id
    assert result["lifecycle_context"]["plan_revision"]["plan_id"] == plan.plan_id
    assert len(result["intake_digest_sha256"]) == 64
    assert len(result["context_digest"]) == 64


def test_specification_context_requires_workload_identity_and_explicit_permission(tmp_path):
    app, project, objective, plan, task = _setup(tmp_path)
    body = _body(project, objective, plan, task)

    status, result = _request(app, body, workload_token=False)
    assert status["status"] == "403 Forbidden"
    assert result["error"] == "forbidden"

    status, result = _request(app, body, permissions=[])
    assert status["status"] == "403 Forbidden"
    assert result["error"] == "forbidden"


def test_specification_context_requires_registered_motor_binding(tmp_path):
    app, project, objective, plan, task = _setup(tmp_path)

    status, result = _request(
        app, _body(project, objective, plan, task), motor_id="unregistered-motor",
    )

    assert status["status"] == "403 Forbidden"
    assert result["error"] == "forbidden"


def test_project_director_api_persists_request_id_on_plan_revision(tmp_path):
    app, project, objective, plan, task = _setup(tmp_path)
    status, result = _request(
        app,
        {
            "request_id": "request-a6",
            "tasks": [{"task_id": task.task_id, "priority": 80}],
        },
        path=f"/v1/objectives/{objective.objective_id}/plans",
    )
    assert status["status"] == "201 Created"
    assert result["request_id"] == "request-a6"
    assert result["project_id"] == project.project_id


def test_workload_can_submit_only_typed_a7_artifacts_as_draft(tmp_path):
    app, project, objective, plan, task = _setup(tmp_path)
    content = {
        "ux": "Task-focused interaction model",
        "ui": "Accessible component system",
        "accessibility": "WCAG 2.2 AA",
        "usability_validation": "Moderated usability test plan",
        "design_system_refs": ["design-system:v1"],
        "source_bundle_digest_sha256": "a" * 64,
    }
    status, result = _request(
        app,
        {
            "project_id": project.project_id,
            "artifact_type": "UX_UI_DESIGN",
            "content": content,
            "evidence_refs": ["evidence:a7:ux"],
        },
        path="/v1/design/artifacts",
        permissions={"design:submit"},
    )
    assert status["status"] == "201 Created"
    assert result["artifact_id"]


def test_workload_cannot_submit_unapproved_artifact_types_or_missing_bundle_digest(tmp_path):
    app, project, objective, plan, task = _setup(tmp_path)
    base = {
        "project_id": project.project_id,
        "artifact_type": "UNAPPROVED_TYPE",
        "content": {"source_bundle_digest_sha256": "a" * 64},
        "evidence_refs": ["evidence:a7:security"],
    }
    status, result = _request(
        app, base, path="/v1/design/artifacts", permissions={"design:submit"},
    )
    assert status["status"] == "403 Forbidden"
    assert result["error"] == "forbidden"

    base["artifact_type"] = "UX_UI_DESIGN"
    base["content"] = {
        "ux": "Task journeys",
        "ui": "Component system",
        "accessibility": "WCAG 2.2 AA",
        "usability_validation": "Moderated test plan",
        "design_system_refs": ["design-system:v1"],
    }
    status, result = _request(
        app, base, path="/v1/design/artifacts", permissions={"design:submit"},
    )
    assert status["status"] == "400 Bad Request"
    assert "source bundle SHA-256" in result["error"]


def test_specification_context_rejects_non_next_phase_and_unsupported_body_fields(tmp_path):
    app, project, objective, plan, task = _setup(tmp_path)
    body = _body(project, objective, plan, task)
    body["target_phase_id"] = "A7"

    status, result = _request(app, body)
    assert status["status"] == "400 Bad Request"
    assert "next_phase_id=A6" in result["error"]

    body = _body(project, objective, plan, task)
    body["principal_id"] = "forged-principal"
    status, result = _request(app, body)
    assert status["status"] == "400 Bad Request"
    assert "unsupported fields" in result["error"]


def _verification_receipt_fixture(database, project_id):
    store = DesignStandardStore(database)
    request_id = "request-verification-receipt"
    case_id = "case-verification-001"
    contribution_digest = "c" * 64
    case = {
        "test_case_id": case_id,
        "project_id": project_id,
        "request_id": request_id,
        "route": "A",
        "requirement_id": "FR-101",
        "contribution_digest_sha256": contribution_digest,
        "acceptance_criterion": "The published requirement is verified.",
        "verification_method": "Automated integration test",
    }
    content = {
        "contract": "scc.design-package.requirements-from-opc.v1",
        "project_id": project_id,
        "request_id": request_id,
        "route": "A",
        "source_bundle_digest_sha256": "a" * 64,
        "specification_plan_digest_sha256": "b" * 64,
        "analysis": {"status": "REVIEW_REQUIRED"},
        "contributions": [],
        "planned_verification_cases": [case],
        "verification_status": "PLANNED_NOT_EXECUTED",
    }
    artifact_id = store.record_artifact(
        project_id=project_id,
        artifact_type="REQUIREMENTS_SPECIFICATION",
        content=content,
        evidence_refs=["discovery:source-1"],
        owner_id="cayu-specification",
    )
    artifact = store.get_artifact(artifact_id=artifact_id)
    assignments = {
        case_id: "scc.verification.runner.service-contract."
        + hashlib.sha256(case_id.encode()).hexdigest()[:32]
    }
    plan_digest = compute_verification_plan_digest(
        project_id=project_id, request_id=request_id, route="A",
        specification_artifact_id=artifact_id,
        specification_artifact_content_digest_sha256=artifact["content_digest_sha256"],
        source_bundle_digest_sha256="a" * 64,
        specification_plan_digest_sha256="b" * 64,
        planned_cases=[case], runner_assignments=assignments,
    )
    link = {
        "contract": "scc.specification.verification-link.v1",
        "verification_id": "verification-001",
        "project_id": project_id,
        "request_id": request_id,
        "route": "A",
        "requirement_id": "FR-101",
        "contribution_digest_sha256": contribution_digest,
        "task_id": "task-verification-001",
        "test_case_id": case_id,
        "runtime_execution_id": "runtime-execution-001",
        "executor_id": "cayu-spec-worker",
        "claim_generation": 1,
        "artifact_store_id": "artifact-store-test",
        "artifact_id": "artifact-verification-001",
        "evidence_digest_sha256": "d" * 64,
        "execution_identity_verified": True,
        "terminal_status": "SUCCEEDED",
        "artifact_readback_verified": True,
        "result": "PASS",
    }
    link["verification_link_digest_sha256"] = compute_verification_link_digest(link)
    return {
        "contract": "scc.specification.verification-execution-receipt.v1",
        "project_id": project_id,
        "request_id": request_id,
        "route": "A",
        "specification_artifact_id": artifact_id,
        "specification_artifact_content_digest_sha256": artifact["content_digest_sha256"],
        "source_bundle_digest_sha256": "a" * 64,
        "specification_plan_digest_sha256": "b" * 64,
        "verification_plan_digest_sha256": plan_digest,
        "runner_assignments": assignments,
        "planned_case_count": 1,
        "completed_case_count": 1,
        "verification_execution_status": "SUCCEEDED",
        "verification_links": [link],
        "covered_requirement_ids": ["FR-101"],
        "uncovered_requirement_ids": [],
        "all_cases_passed_with_verified_evidence": True,
        "scc_review_status": "PENDING_SCC_REVIEW",
        "approval_granted": False,
        "snapshot_created": False,
        "execution_authorized": False,
    }


def test_workload_persists_and_reads_back_verification_receipt(tmp_path):
    app, project, objective, plan, task = _setup(tmp_path)
    receipt = _verification_receipt_fixture(tmp_path / "scc.sqlite3", project.project_id)
    status, submitted = _request(
        app, {"receipt": receipt}, path="/v1/specification/verification-receipts",
        permissions={"design:submit"},
    )
    assert status["status"] == "201 Created"
    assert submitted["receipt_id"].startswith("svr_")
    assert submitted["idempotent_replay"] is False
    receipt_id = submitted["receipt_id"]

    replay_status, replay = _request(
        app, {"receipt": receipt}, path="/v1/specification/verification-receipts",
        permissions={"design:submit"},
    )
    assert replay_status["status"] == "200 OK"
    assert replay["idempotent_replay"] is True
    assert replay["receipt_id"] == receipt_id

    read_status, readback = _request(
        app, None, method="GET",
        path=f"/v1/specification/verification-receipts/{receipt_id}",
        permissions={"design:read"},
    )
    assert read_status["status"] == "200 OK"
    assert readback["receipt_digest_sha256"] == submitted["receipt_digest_sha256"]
    assert readback["receipt"]["receipt_digest_sha256"] == submitted["receipt_digest_sha256"]
    assert readback["receipt"]["approval_granted"] is False


def test_verification_receipt_readback_is_limited_to_submitter_or_scc_reviewer(tmp_path):
    app, project, objective, plan, task = _setup(tmp_path)
    receipt = _verification_receipt_fixture(tmp_path / "scc.sqlite3", project.project_id)
    submitted_status, submitted = _request(
        app, {"receipt": receipt}, path="/v1/specification/verification-receipts",
        permissions={"design:submit"},
    )
    assert submitted_status["status"] == "201 Created"

    registry = MotorRegistry(tmp_path / "scc.sqlite3")
    registry.bind_principal(
        "test-issuer", "other-spec-worker", "motor-spec-test", created_by="test-operator",
    )
    denied_status, denied = _request(
        app, None, method="GET",
        path=f"/v1/specification/verification-receipts/{submitted['receipt_id']}",
        permissions={"design:read"}, principal_id="other-spec-worker",
    )
    assert denied_status["status"] == "403 Forbidden"
    assert denied["error"] == "forbidden"

    reviewer_status, reviewer = _request(
        app, None, method="GET",
        path=f"/v1/specification/verification-receipts/{submitted['receipt_id']}",
        permissions={"design:read", "design:review"}, principal_id="other-spec-worker",
    )
    assert reviewer_status["status"] == "200 OK"
    assert reviewer["receipt"]["receipt_id"] == submitted["receipt_id"]


def test_verification_receipt_submission_requires_design_submit_permission(tmp_path):
    app, project, objective, plan, task = _setup(tmp_path)
    receipt = _verification_receipt_fixture(tmp_path / "scc.sqlite3", project.project_id)
    status, result = _request(
        app, {"receipt": receipt}, path="/v1/specification/verification-receipts",
        permissions={"design:read"},
    )
    assert status["status"] == "403 Forbidden"
    assert result["error"] == "forbidden"
