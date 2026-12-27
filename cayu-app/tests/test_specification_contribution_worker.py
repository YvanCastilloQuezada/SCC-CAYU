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

    # Mirrors the fields CAYU's ModelRequest exposes to ModelProvider.stream().
    # The prompt/messages deliberately contain no agent or contract markers.
    def request(agent_id):
        return SimpleNamespace(
            messages=[],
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

    business_result = _structured_result(request("sdlc.business_analyst"))
    assert business_result["contract"] == "scc.specification.contribution.v1"
    assert business_result["contributor_agent_id"] == "sdlc.business_analyst"
    assert business_result["requirements"][0]["requirement_id"] == "E2E-BA-001"

    architecture_result = _structured_result(request("sdlc.solution_architect"))
    assert architecture_result["contributor_agent_id"] == "sdlc.solution_architect"
    assert architecture_result["requirements"][0]["requirement_id"] == "E2E-SA-001"

    # Missing or unknown identity must fail closed; never silently impersonate BA.
    with pytest.raises(ValueError, match="unsupported E2E specialist identity"):
        _structured_result(request("sdlc.unassigned_agent"))


def test_specification_worker_executes_task_in_independent_process_and_reopens_sqlite(tmp_path, monkeypatch):
    import os
    from dataclasses import asdict

    from e2e_support.orchestrator import ThreeProcessHarness
    from e2e_support.runtime import build_app as build_e2e_app
    from operations.specification_coordinator import execute_specification_plan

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
            receipt = asyncio.run(execute_specification_plan(
                app, plan, timeout_seconds=30, poll_interval_seconds=0.05,
            ))
            assert receipt["readback_verified"] is True
            assert receipt["contribution_count"] == 2
            assert receipt["requirement_count"] == 2
            assert receipt["governance_status"] == "PENDING_SCC_REVIEW"
            assert receipt["approval_granted"] is False
            assert receipt["snapshot_created"] is False
            assert receipt["execution_authorized"] is False
            for entry in plan.entries:
                stored = asyncio.run(app.task_store.load_task(entry.assignment.task_id))
                assert stored.status is TaskStatus.COMPLETED
                assert stored.result["executor_id"].startswith("scc-specification-")
                assert stored.result["agent_id"] == entry.agent_id
                assert stored.result["contribution"]["contributor_agent_id"] == entry.agent_id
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
