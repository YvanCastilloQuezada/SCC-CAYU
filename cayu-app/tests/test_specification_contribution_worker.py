from __future__ import annotations

import asyncio
from dataclasses import asdict

from cayu import AgentSpec
from cayu.evals import ScriptedModelProvider, scripted_structured_output
from cayu.providers import ModelStreamEvent
from cayu.tasks import InMemoryTaskStore, TaskStatus
from jsonschema import Draft202012Validator

from app import build_app
from operations.specification_tasks import (
    SPECIFICATION_CONTRIBUTION_INPUT_SCHEMA,
    SPECIFICATION_CONTRIBUTION_TASK,
    create_specification_contribution_task,
)
from operations.specification_worker import _run_specification_worker, run_specification_worker
from opc_agents.agent_director import ProjectContext
from opc_agents.specification_prompt_plan import (
    SpecificationSectionRequest, compile_specification_prompt_plan,
)


def _context():
    return ProjectContext(
        project_id="PROJECT-SPEC-E2E", request_id="REQUEST-SPEC-E2E",
        domain="software", software_kind="web application",
        product_typology="service platform", industry="general",
        jurisdiction="PE", project_phase="SPECIFICATION",
        objectives=("define a verifiable service specification",),
        constraints=("no external side effects",),
        unknowns=("deployment topology not confirmed",),
        authoritative_sources=("evidence:intake-001",),
    )


def _contribution():
    return {
        "contract": "scc.specification.contribution.v1",
        "project_id": "PROJECT-SPEC-E2E",
        "request_id": "REQUEST-SPEC-E2E",
        "route": "A",
        "contributor_agent_id": "sdlc.business_analyst",
        "contribution_id": "contribution:requirements-001",
        "scope": "Functional requirements for the service request flow.",
        "requirements": [{
            "requirement_id": "FR-001",
            "statement": "The system shall record a service request with a unique identifier.",
            "requirement_type": "FUNCTIONAL",
            "priority": "MUST",
            "source_refs": ["evidence:intake-001"],
            "acceptance_criteria": ["A test creates a request and reads its unique identifier."],
            "verification_method": "Automated integration test",
            "component_refs": ["component:request-api"],
            "depends_on": [],
        }],
        "evidence_refs": ["evidence:intake-001"],
        "dependencies": [],
        "workstream_id": "",
        "workstream_kind": "",
        "existing_asset_id": "",
        "assumptions": [],
        "unknowns": [],
        "version": "1.0.0",
    }


def _scripted_reply(_request):
    return (
        scripted_structured_output(_contribution())[0],
        ModelStreamEvent.completed({
            "finish_reason": "tool_calls",
            "usage": {"input_tokens": 12, "output_tokens": 20, "total_tokens": 32},
        }),
    )


def test_native_specification_task_schema_is_registered_and_strict():
    async def exercise():
        app = build_app(task_store=InMemoryTaskStore())
        try:
            spec = app.get_task_type(SPECIFICATION_CONTRIBUTION_TASK)
            Draft202012Validator.check_schema(spec.input_schema)
            assert spec.input_schema == SPECIFICATION_CONTRIBUTION_INPUT_SCHEMA
            assert spec.input_schema["additionalProperties"] is False
        finally:
            await app.aclose()
    asyncio.run(exercise())


def test_specification_contribution_executes_through_cayu_worker_and_validates():
    provider = ScriptedModelProvider(response_factory=_scripted_reply)
    section = SpecificationSectionRequest(
        section_id="requirements",
        title="Functional requirements",
        description="Define functional requirements with traceable evidence.",
        agent_id="sdlc.business_analyst",
        deliverables=("typed functional requirements", "evidence register"),
        acceptance_criteria=("each requirement has evidence and a testable criterion",),
        source_refs=("evidence:intake-001",),
    )
    plan = compile_specification_prompt_plan(
        _context(), "A", (section,),
        model_profile_ref="model-profile:scripted",
        policy_ref="scc-policy:specification",
        tools_ref="cayu-tools:specification",
    )
    entry = plan.entries[0]

    async def exercise():
        app = build_app(provider=provider, task_store=InMemoryTaskStore())
        try:
            app.register_agent(AgentSpec(
                name="sdlc.business_analyst",
                model="scripted-specification-model",
                provider_name=provider.name,
            ))
            task = await create_specification_contribution_task(
                app, route="A", section_id=entry.section_id,
                agent_id=entry.agent_id,
                prompt_manifest=asdict(entry.manifest),
                assignment=asdict(entry.assignment),
            )
            duplicate = await create_specification_contribution_task(
                app, route="A", section_id=entry.section_id,
                agent_id=entry.agent_id,
                prompt_manifest=asdict(entry.manifest),
                assignment=asdict(entry.assignment),
            )
            assert duplicate.id == task.id
            completed = await _run_specification_worker(app, stop=asyncio.Event(), max_tasks=1)
            stored = await app.task_store.load_task(task.id)
            assert completed == 1
            assert stored.status is TaskStatus.COMPLETED, f"task failed: {stored!r}"
            assert stored.result["contribution"]["contract"] == "scc.specification.contribution.v1"
            assert isinstance(stored.result["contribution"]["requirements"], list)
            assert isinstance(stored.result["contribution"]["requirements"][0]["source_refs"], list)
            assert stored.result["contribution"]["requirements"][0]["requirement_id"] == "FR-001"
            assert stored.result["manifest_digest_sha256"] == entry.manifest.digest_sha256
            assert stored.result["executor_id"].startswith("scc-specification-")
            assert stored.result["claim_generation"] == 1
            assert len(provider.requests) == 1
        finally:
            await app.aclose()
    asyncio.run(exercise())

def test_cayu_cli_discovers_the_declared_specification_worker_entrypoint():
    """The native CLI resolves this worker from the canonical project config."""
    from pathlib import Path

    from cayu.cli.worker import _load_worker_target, resolve_worker_project

    project_root = Path(__file__).resolve().parents[1]
    configured = resolve_worker_project("specification", start=project_root)

    assert configured.root == project_root
    assert configured.worker_target == "operations.specification_worker:run_specification_worker"
    assert configured.processes == 1
    target = _load_worker_target(configured.worker_target, name="specification")
    assert target is run_specification_worker

def test_specification_worker_runs_runtime_preflight_before_polling():
    class PreflightRejected(RuntimeError):
        pass

    called = []

    def reject(app):
        called.append(app.task_store is not None)
        raise PreflightRejected("runtime preflight rejected")

    async def exercise():
        app = build_app(task_store=InMemoryTaskStore())
        try:
            try:
                await _run_specification_worker(
                    app, stop=asyncio.Event(), max_tasks=0,
                    runtime_preflight=reject,
                )
            except PreflightRejected:
                pass
            else:
                raise AssertionError("worker must stop when runtime preflight rejects")
            assert called == [True]
        finally:
            await app.aclose()

    asyncio.run(exercise())

def test_e2e_provider_uses_actual_cayu_request_metadata_for_specialist_identity():
    from types import SimpleNamespace
    import pytest

    from e2e_support.runtime import _structured_result
    from opc_agents.cayu_specification_workflow import CONTRIBUTION_OUTPUT_SCHEMA

    def request(agent_id, prompt=""):
        message = SimpleNamespace(
            role=SimpleNamespace(value="user"),
            content=[SimpleNamespace(text=prompt)],
        )
        return SimpleNamespace(
            messages=[message],
            tools=[],
            options={
                "structured_output": {
                    "name": "scc_specification_contribution",
                    "schema": CONTRIBUTION_OUTPUT_SCHEMA,
                    "max_retries": 2,
                    "repair_prompt": "",
                    "strategy": "tool",
                },
                "agent_metadata": {"scc_agent_id": agent_id},
            },
        )

    # Legacy requirements-only contributions remain supported for BA and SA.
    business_result = _structured_result(request("sdlc.business_analyst"))
    assert business_result["contract"] == "scc.specification.contribution.v1"
    assert business_result["contributor_agent_id"] == "sdlc.business_analyst"
    assert business_result["requirements"][0]["requirement_id"] == "E2EBA-001"
    architecture_result = _structured_result(request("sdlc.solution_architect"))
    assert architecture_result["requirements"][0]["requirement_id"] == "E2ESA-001"

    assignments = {
        "PRODUCT_BRIEF": "sdlc.product_manager",
        "UX_UI_DESIGN": "sdlc.ux_ui",
        "ARCHITECTURE_DESIGN": "sdlc.solution_architect",
        "ADR_REGISTER": "sdlc.solution_architect",
        "THREAT_MODEL": "sdlc.security",
        "INTEGRATION_CONTRACTS": "sdlc.solution_architect",
        "TEST_STRATEGY": "sdlc.qa",
        "OPERATIONAL_DESIGN": "sdlc.reliability",
        "IMPLEMENTATION_BASELINE": "sdlc.devops",
    }
    for artifact_type, agent_id in assignments.items():
        result = _structured_result(request(
            agent_id,
            f"Produce exactly one {artifact_type} artifact. Return artifact_type={artifact_type}.",
        ))
        assert result["artifact_type"] == artifact_type
        assert result["contributor_agent_id"] == agent_id
        assert result["artifact_payload"]["fixture_only"] is True
        assert all(value for key, value in result["artifact_payload"].items() if key != "fixture_only")
        Draft202012Validator(CONTRIBUTION_OUTPUT_SCHEMA).validate(result)

    with pytest.raises(ValueError, match="identity mismatch"):
        _structured_result(request(
            "sdlc.security", "Produce exactly one PRODUCT_BRIEF. Return artifact_type=PRODUCT_BRIEF."
        ))
    with pytest.raises(ValueError, match="unsupported E2E A7 artifact type"):
        _structured_result(request(
            "sdlc.security", "Produce exactly one UNKNOWN_ARTIFACT. Return artifact_type=UNKNOWN_ARTIFACT."
        ))
    with pytest.raises(ValueError, match="exactly one artifact_type"):
        _structured_result(request(
            "sdlc.solution_architect",
            "Return artifact_type=ADR_REGISTER and artifact_type=ARCHITECTURE_DESIGN.",
        ))
    with pytest.raises(ValueError, match="unsupported E2E specialist identity"):
        _structured_result(request("sdlc.unassigned_agent"))


def test_specification_worker_executes_tasks_and_reopens_sqlite_but_blocks_incomplete_route_bundle(
    tmp_path, monkeypatch,
):
    import os

    import pytest

    from e2e_support.orchestrator import ThreeProcessHarness
    from e2e_support.runtime import build_app as build_e2e_app
    from operations.specification_coordinator import (
        SpecificationCoordinationError,
        execute_specification_plan,
    )

    database = tmp_path / "specification-e2e.sqlite3"
    data_root = tmp_path / "specification-data"
    ready_file = tmp_path / "specification-worker.ready"
    monkeypatch.setenv("CAYU_DATABASE_URL", f"sqlite:///{database}")
    monkeypatch.setenv("SCC_CAYU_E2E_DATA_DIR", str(data_root))
    monkeypatch.setenv("SCC_CAYU_E2E_SPECIFICATION_WORKER_READY_FILE", str(ready_file))

    sections = (
        SpecificationSectionRequest(
            section_id="requirements",
            title="Functional requirements",
            description="Define functional requirements with traceable evidence.",
            agent_id="sdlc.business_analyst",
            deliverables=("typed functional requirements", "evidence register"),
            acceptance_criteria=("each requirement has evidence and a testable criterion",),
            source_refs=("evidence:intake-001",),
        ),
        SpecificationSectionRequest(
            section_id="solution-architecture",
            title="Solution architecture",
            description="Define component boundaries and verifiable technical interfaces.",
            agent_id="sdlc.solution_architect",
            deliverables=("component architecture", "interface requirements"),
            acceptance_criteria=("each interface has a verifiable contract",),
            source_refs=("evidence:intake-001",),
        ),
    )
    plan = compile_specification_prompt_plan(
        _context(), "A", sections,
        model_profile_ref="model-profile:e2e",
        policy_ref="scc-policy:specification",
        tools_ref="cayu-tools:specification",
    )

    environment = os.environ.copy()
    with ThreeProcessHarness(environment=environment) as harness:
        worker = harness.start_specification_worker()
        app = build_e2e_app()
        try:
            with pytest.raises(
                SpecificationCoordinationError,
                match="Route A validation failed",
            ):
                asyncio.run(
                    execute_specification_plan(
                        app, plan, timeout_seconds=30, poll_interval_seconds=0.05,
                    )
                )
            for entry in plan.entries:
                stored = asyncio.run(app.task_store.load_task(entry.assignment.task_id))
                assert stored.status is TaskStatus.COMPLETED
                assert stored.result["executor_id"].startswith("scc-specification-")
                assert stored.result["agent_id"] == entry.agent_id
                assert stored.result["contribution"]["contributor_agent_id"] == entry.agent_id
                assert stored.result["manifest_digest_sha256"] == entry.manifest.digest_sha256
        finally:
            asyncio.run(app.aclose())
        assert worker.poll() is None

        reopened = build_e2e_app()
        try:
            stored_after_reopen = asyncio.run(
                reopened.task_store.load_task(plan.entries[0].assignment.task_id)
            )
            assert stored_after_reopen.status is TaskStatus.COMPLETED
            assert stored_after_reopen.result["manifest_digest_sha256"] == plan.entries[0].manifest.digest_sha256
            assert stored_after_reopen.result["agent_id"] == "sdlc.business_analyst"
            architect_after_reopen = asyncio.run(
                reopened.task_store.load_task(plan.entries[1].assignment.task_id)
            )
            assert architect_after_reopen.status is TaskStatus.COMPLETED
            assert architect_after_reopen.result["manifest_digest_sha256"] == plan.entries[1].manifest.digest_sha256
            assert architect_after_reopen.result["agent_id"] == "sdlc.solution_architect"
        finally:
            asyncio.run(reopened.aclose())


def test_nine_a7_specialists_publish_and_read_back_eleven_drafts_across_independent_processes(
    tmp_path, monkeypatch,
):
    import json
    import os
    import sqlite3

    import pytest

    from e2e_support.orchestrator import ThreeProcessHarness
    from e2e_support.runtime import build_app as build_e2e_app
    from operations.specification_service import execute_specification_engineering
    from operations.specification_coordinator import SpecificationCoordinationError
    from scc_core.design_standard import DesignStandardStore
    from scc_core.motor_registry import MotorRegistry
    from scc_core.store import SQLiteStore

    scc_database = tmp_path / "scc-specification.sqlite3"
    cayu_database = tmp_path / "cayu-specification.sqlite3"
    data_root = tmp_path / "specification-scc-e2e-data"
    ready_file = tmp_path / "specification-scc-e2e-worker.ready"

    project_id = "PROJECT-SPEC-E2E"
    request_id = "REQUEST-SPEC-E2E"
    workload_secret = "specification-e2e-workload-secret-with-32-bytes"
    bearer_token = "specification-e2e-scc-bearer-token-with-32-bytes"
    workload_issuer = "scc-workloads"
    workload_principal = "cayu-specification"
    motor_id = "cayu-028"
    key_id = "cayu-specification-key"
    audience = "scc-workload-api"

    SQLiteStore(scc_database)
    DesignStandardStore(scc_database)
    with sqlite3.connect(scc_database) as connection:
        connection.execute(
            "INSERT INTO projects(project_id,name,description,status,created_at) "
            "VALUES(?,?,?,?,?)",
            (
                project_id,
                "Specification Engineering E2E",
                "Canonical SCC project fixture",
                "ACTIVE",
                "2026-12-28T00:00:00Z",
            ),
        )

    MotorRegistry(scc_database).bootstrap_motor_binding(
        motor_id,
        "cayu-0.28.0",
        workload_issuer,
        workload_principal,
        created_by="operator:specification-e2e",
    )
    key_config = {
        key_id: {
            "secret": workload_secret,
            "issuer": workload_issuer,
            "principal_id": workload_principal,
            "motor_id": motor_id,
            "permissions": ["design:submit", "design:read"],
        }
    }
    environment = os.environ.copy()
    from pathlib import Path
    repository_root = Path(__file__).resolve().parents[2]
    scc_source_root = repository_root / "packages" / "scc_governance" / "src"
    environment["PYTHONPATH"] = (
        str(scc_source_root) + os.pathsep + environment.get("PYTHONPATH", "")
    )
    environment.update({
        "CAYU_DATABASE_URL": f"sqlite:///{cayu_database}",
        "SCC_CAYU_E2E_DATA_DIR": str(data_root),
        "SCC_CAYU_E2E_SPECIFICATION_WORKER_READY_FILE": str(ready_file),
        "SCC_DATABASE_PATH": str(scc_database),
        "SCC_API_BEARER_TOKEN": bearer_token,
        "SCC_WORKLOAD_TOKEN_KEYS": json.dumps(key_config),
        "SCC_WORKLOAD_TOKEN_AUDIENCE": audience,
    })
    monkeypatch.setenv("CAYU_DATABASE_URL", f"sqlite:///{cayu_database}")
    monkeypatch.setenv("SCC_CAYU_E2E_DATA_DIR", str(data_root))
    monkeypatch.setenv("SCC_API_BEARER_TOKEN", bearer_token)
    monkeypatch.setenv("SCC_API_ALLOW_INTERNAL_HTTP", "true")
    monkeypatch.setenv("SCC_API_TIMEOUT_SECONDS", "5")
    monkeypatch.setenv("SCC_WORKLOAD_KEY_ID", key_id)
    monkeypatch.setenv("SCC_WORKLOAD_HMAC_SECRET", workload_secret)
    monkeypatch.setenv("SCC_WORKLOAD_ISSUER", workload_issuer)
    monkeypatch.setenv("SCC_WORKLOAD_PRINCIPAL_ID", workload_principal)
    monkeypatch.setenv("SCC_WORKLOAD_MOTOR_ID", motor_id)
    monkeypatch.setenv("SCC_WORKLOAD_TOKEN_AUDIENCE", audience)

    from operations.specification_service import (
        A7_SPECIALIST_ARTIFACT_TYPES,
        assemble_a7_design_package_proposals,
        build_a7_specialist_section_requests,
        extract_a7_specialist_artifacts_from_requirements_artifact,
        publish_design_package_artifacts_from_scc,
    )
    sections = build_a7_specialist_section_requests()
    assert len(sections) == 9
    assert {item.agent_id for item in sections} == {
        "sdlc.product_manager", "sdlc.ux_ui", "sdlc.solution_architect",
        "sdlc.security", "sdlc.qa", "sdlc.reliability", "sdlc.devops",
    }
    context = _context()
    assert context.project_id == project_id
    assert context.request_id == request_id
    plan = compile_specification_prompt_plan(
        context,
        "A",
        sections,
        model_profile_ref="model-profile:scc-e2e",
        policy_ref="scc-policy:specification-e2e",
        tools_ref="cayu-tools:specification-e2e",
    )

    with ThreeProcessHarness(environment=environment) as harness:
        scc_url = harness.start_scc()
        monkeypatch.setenv("SCC_API_BASE_URL", scc_url)
        worker = harness.start_specification_worker()
        app = build_e2e_app()
        try:
            receipt = asyncio.run(
                execute_specification_engineering(
                    app, plan, timeout_seconds=60, poll_interval_seconds=0.05,
                    required_artifact_types=A7_SPECIALIST_ARTIFACT_TYPES,
                )
            )
            assert receipt["scc_design_artifact_persisted"] is True
            assert receipt["scc_design_artifact_readback_verified"] is True
            assert receipt["approval_granted"] is False
            assert receipt["snapshot_created"] is False
            assert receipt["execution_authorized"] is False

            for entry in plan.entries:
                stored_task = asyncio.run(app.task_store.load_task(entry.assignment.task_id))
                assert stored_task.status is TaskStatus.COMPLETED
                assert stored_task.result["agent_id"] == entry.agent_id
                contribution = stored_task.result["contribution"]
                assert contribution["contributor_agent_id"] == entry.agent_id
                assert contribution["artifact_type"] == entry.section_id.removeprefix("a7.").upper()
                assert contribution["artifact_payload"]
                assert stored_task.result["manifest_digest_sha256"] == entry.manifest.digest_sha256

            from opc_agents.scc_dispatch import SCCDispatchClient
            scc_client = SCCDispatchClient.from_environment()
            requirements_artifact = asyncio.run(
                scc_client.get_design_artifact(receipt["scc_design_artifact_id"])
            )
            specialist_artifacts = extract_a7_specialist_artifacts_from_requirements_artifact(
                requirements_artifact
            )
            assert set(specialist_artifacts) == set(A7_SPECIALIST_ARTIFACT_TYPES)
            proposals = assemble_a7_design_package_proposals(
                project_id=project_id, request_id=request_id,
                requirements_artifact=requirements_artifact,
                specialist_artifacts=specialist_artifacts,
                review_context={"context_digest_sha256": "a7e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2e2"},
            )
            package_receipt = asyncio.run(
                publish_design_package_artifacts_from_scc(
                    project_id=project_id, request_id=request_id, route="A",
                    artifact_proposals=proposals,
                    evidence_refs=requirements_artifact["evidence_refs"],
                    scc_design_client=scc_client,
                )
            )
            assert package_receipt["artifact_count"] == 11
            assert package_receipt["publication_status"] == "DRAFT_COMPLETE_PENDING_INDEPENDENT_REVIEW"
            assert package_receipt["approval_granted"] is False
            assert package_receipt["snapshot_created"] is False
            assert package_receipt["execution_authorized"] is False
            recovered_types = set()
            for item in package_receipt["artifacts"]:
                artifact = asyncio.run(scc_client.get_design_artifact(item["artifact_id"]))
                assert artifact["project_id"] == project_id
                assert artifact["artifact_type"] == item["artifact_type"]
                assert artifact["review_status"] == "DRAFT"
                assert artifact["content_digest_sha256"] == item["content_digest_sha256"]
                recovered_types.add(artifact["artifact_type"])
            assert len(recovered_types) == 11
        finally:
            asyncio.run(app.aclose())
        assert worker.poll() is None

    with sqlite3.connect(scc_database) as connection:
        artifact_count = connection.execute(
            "SELECT COUNT(*) FROM design_artifacts "
            "WHERE project_id=? AND artifact_type='REQUIREMENTS_SPECIFICATION'",
            (project_id,),
        ).fetchone()[0]
    assert artifact_count == 1


def test_contribution_task_captures_trusted_trace_and_replay_ignores_trace_metadata(monkeypatch):
    import operations.specification_tasks as task_module

    values = iter((
        "00-11111111111111111111111111111111-2222222222222222-01",
        "00-11111111111111111111111111111111-3333333333333333-01",
    ))
    monkeypatch.setattr(task_module, "capture_current_traceparent", lambda: next(values))

    section = SpecificationSectionRequest(
        section_id="requirements", title="Functional requirements",
        description="Define verifiable requirements.",
        agent_id="sdlc.business_analyst",
        deliverables=("typed requirements",),
        acceptance_criteria=("requirements are testable",),
        source_refs=("evidence:intake-001",),
    )
    plan = compile_specification_prompt_plan(
        _context(), "A", (section,),
        model_profile_ref="model-profile:trace-test",
        policy_ref="scc-policy:specification",
        tools_ref="cayu-tools:specification",
    )
    entry = plan.entries[0]

    async def exercise():
        app = build_app(task_store=InMemoryTaskStore())
        try:
            first = await create_specification_contribution_task(
                app, route="A", section_id=entry.section_id, agent_id=entry.agent_id,
                prompt_manifest=asdict(entry.manifest), assignment=asdict(entry.assignment),
            )
            replay = await create_specification_contribution_task(
                app, route="A", section_id=entry.section_id, agent_id=entry.agent_id,
                prompt_manifest=asdict(entry.manifest), assignment=asdict(entry.assignment),
            )
            assert first.id == replay.id
            assert first.input["traceparent"].endswith("-2222222222222222-01")
            assert replay.input["traceparent"] == first.input["traceparent"]
        finally:
            await app.aclose()

    asyncio.run(exercise())


def test_specification_contribution_worker_multiprocess_exports_otlp_parent_context(tmp_path, monkeypatch):
    """Prove native contribution worker exports its producer parent over OTLP."""
    import json
    import os
    import threading
    import time
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    from opentelemetry import context as otel_context, propagate
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest

    from e2e_support.orchestrator import ThreeProcessHarness
    from e2e_support.runtime import build_app as build_e2e_app
    from cayu.tasks import TaskStatus

    database = tmp_path / "contribution.sqlite3"
    data_root = tmp_path / "contribution-data"
    ready_file = tmp_path / "contribution-worker.ready"
    metrics_port = _reserve_test_port()
    otlp_requests = []
    otlp_lock = threading.Lock()

    class Receiver(BaseHTTPRequestHandler):
        def do_POST(self):
            request = ExportTraceServiceRequest()
            request.ParseFromString(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
            with otlp_lock:
                otlp_requests.append(request)
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *_args):
            pass

    receiver = ThreadingHTTPServer(("127.0.0.1", 0), Receiver)
    receiver_thread = threading.Thread(target=receiver.serve_forever, daemon=True)
    receiver_thread.start()

    monkeypatch.setenv("CAYU_DATABASE_URL", f"sqlite:///{database}")
    monkeypatch.setenv("SCC_CAYU_E2E_DATA_DIR", str(data_root))
    environment = os.environ.copy()
    environment.update({
        "CAYU_DATABASE_URL": f"sqlite:///{database}",
        "SCC_CAYU_E2E_DATA_DIR": str(data_root),
        "SCC_CAYU_E2E_SPECIFICATION_WORKER_READY_FILE": str(ready_file),
        "CAYU_SPECIFICATION_WORKER_METRICS_PORT": str(metrics_port),
        "OTEL_EXPORTER_OTLP_ENDPOINT": f"http://127.0.0.1:{receiver.server_port}",
        "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
        "OTEL_TRACES_EXPORTER": "otlp",
        "OTEL_METRICS_EXPORTER": "none",
    })

    expected_trace_id = "4bf92f3577b34da6a3ce929d0e0e4736"
    expected_parent_span_id = "00f067aa0ba902b7"
    app = build_e2e_app()
    try:
        section = SpecificationSectionRequest(
            section_id="requirements", title="Functional requirements",
            description="Define functional requirements with traceable evidence.",
            agent_id="sdlc.business_analyst",
            deliverables=("typed functional requirements", "evidence register"),
            acceptance_criteria=("each requirement has evidence and a testable criterion",),
            source_refs=("evidence:intake-001",),
        )
        plan = compile_specification_prompt_plan(
            _context(), "A", (section,), model_profile_ref="model-profile:e2e",
            policy_ref="scc-policy:specification", tools_ref="cayu-tools:specification",
        )
        entry = plan.entries[0]
        remote = propagate.extract({
            "traceparent": f"00-{expected_trace_id}-{expected_parent_span_id}-01"
        })
        token = otel_context.attach(remote)
        try:
            task = asyncio.run(create_specification_contribution_task(
                app, route="A", section_id=entry.section_id, agent_id=entry.agent_id,
                prompt_manifest=asdict(entry.manifest), assignment=asdict(entry.assignment),
            ))
        finally:
            otel_context.detach(token)

        with ThreeProcessHarness(environment=environment) as harness:
            worker = harness.start_specification_worker()
            deadline = time.monotonic() + 45
            stored = None
            while time.monotonic() < deadline:
                stored = asyncio.run(app.task_store.load_task(task.id))
                if stored is not None and stored.status in {
                    TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED
                }:
                    break
                time.sleep(0.1)
            assert stored is not None and stored.status is TaskStatus.COMPLETED, (
                f"native contribution worker did not complete: {stored!r}"
            )
            assert stored.result["contribution"]["contract"] == "scc.specification.contribution.v1"
            assert stored.result["traceparent"] == f"00-{expected_trace_id}-{expected_parent_span_id}-01"
            assert worker.poll() is None
            from urllib.request import urlopen
            with urlopen(f"http://127.0.0.1:{metrics_port}/metrics", timeout=3) as response:
                metrics = response.read().decode("utf-8")
            assert 'scc_cayu_worker_task_attempts_total{outcome="completed"} 1.0' in metrics
            assert "scc_cayu_worker_task_handler_duration_seconds_count 1.0" in metrics

        exported_spans = []
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            with otlp_lock:
                exported_spans = [
                    span for request in otlp_requests
                    for resource in request.resource_spans
                    for scope in resource.scope_spans
                    for span in scope.spans
                ]
            if exported_spans:
                break
            time.sleep(0.05)
        assert exported_spans, "contribution worker did not export OTLP spans"
        assert any(
            span.trace_id == bytes.fromhex(expected_trace_id)
            and span.parent_span_id == bytes.fromhex(expected_parent_span_id)
            for span in exported_spans
        ), "contribution worker OTLP span lost producer trace context"
    finally:
        asyncio.run(app.aclose())
        receiver.shutdown()
        receiver.server_close()
        receiver_thread.join(timeout=5)


def _reserve_test_port() -> int:
    import socket
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])



def test_specification_worker_classifies_validation_failures_with_bounded_metric_labels():
    from types import SimpleNamespace

    from opc_agents.telemetry.metrics import (
        cayu_worker_task_failures_total,
        cayu_worker_tasks_total,
    )
    from operations.specification_worker import specification_task_handler

    async def exercise():
        failure_before = cayu_worker_task_failures_total.labels(
            failure_class="validation_error"
        )._value.get()
        outcome_before = cayu_worker_tasks_total.labels(outcome="failed")._value.get()
        app = SimpleNamespace(task_store=object())
        task = SimpleNamespace(
            id="specification-invalid-type",
            type="unsupported.specification.task",
            input={},
            lease_expires_at=None,
            worker_id=None,
            claim_generation=0,
        )
        handler = specification_task_handler(app)
        try:
            await handler(app, task, "worker-validation-test")
        except ValueError as exc:
            assert "unsupported specification task type" in str(exc)
        else:
            raise AssertionError("unsupported task type must fail validation")

        assert cayu_worker_task_failures_total.labels(
            failure_class="validation_error"
        )._value.get() == failure_before + 1
        assert cayu_worker_tasks_total.labels(
            outcome="failed"
        )._value.get() == outcome_before + 1

    asyncio.run(exercise())
