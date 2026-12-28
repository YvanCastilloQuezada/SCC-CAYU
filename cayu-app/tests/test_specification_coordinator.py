from __future__ import annotations

import asyncio
import hashlib
from dataclasses import asdict
from types import SimpleNamespace

from opc_agents.agent_director import ProjectContext
from opc_agents.specification_prompt_plan import (
    SpecificationSectionRequest,
    compile_specification_prompt_plan,
)
from operations.specification_coordinator import (
    SpecificationCoordinationError,
    execute_specification_plan,
)


def _plan():
    context = ProjectContext(
        project_id="PROJECT-COORD-01",
        request_id="REQUEST-COORD-01",
        domain="software",
        software_kind="web application",
        product_typology="service platform",
        industry="general",
        jurisdiction="PE",
        project_phase="SPECIFICATION",
        objectives=("produce an integrated specification",),
        constraints=("no external side effects",),
        unknowns=("deployment not selected",),
        authoritative_sources=("evidence:intake-01",),
    )
    sections = tuple(
        SpecificationSectionRequest(
            section_id=section,
            title=f"Section {section}",
            description=f"Specify {section}.",
            agent_id="sdlc.business_analyst",
            deliverables=(f"{section} requirements",),
            acceptance_criteria=(f"{section} requirements are testable",),
            source_refs=("evidence:intake-01",),
        )
        for section in ("functional", "quality")
    )
    return compile_specification_prompt_plan(
        context, "A", sections,
        model_profile_ref="model-profile:test",
        policy_ref="scc-policy:test",
        tools_ref="cayu-tools:test",
    )


class _ArtifactStore:
    id = "artifact-store-test"

    def __init__(self):
        self.records = {}

    async def put_bytes(self, content, *, artifact_id, filename, content_type,
                        scope, environment_name, agent_name, metadata):
        existing = self.records.get(artifact_id)
        if existing is not None and existing[0] != content:
            raise ValueError("immutable artifact identity conflict")
        self.records[artifact_id] = (content, dict(metadata))
        return SimpleNamespace(id=artifact_id, size_bytes=len(content),
                               filename=filename, content_type=content_type)

    async def read_bytes(self, artifact_id, *, max_bytes):
        content, metadata = self.records[artifact_id]
        return SimpleNamespace(
            truncated=len(content) > max_bytes,
            content=content,
            metadata=SimpleNamespace(id=artifact_id, metadata=metadata),
        )


class _TaskStore:
    def __init__(self):
        self.tasks = {}

    async def load_task(self, task_id):
        return self.tasks.get(task_id)


class _App:
    def __init__(self, *, failed=False):
        self.task_store = _TaskStore()
        self.artifacts = _ArtifactStore()
        self.failed = failed

    async def create_task(self, task_create):
        data = task_create.input
        task_id = task_create.task_id
        contribution = {
            "contract": "scc.specification.contribution.v1",
            "project_id": data["project_id"],
            "request_id": data["request_id"],
            "route": data["route"],
            "contributor_agent_id": data["agent_id"],
            "contribution_id": f"contribution:{data['section_id']}",
            "scope": f"Scope {data['section_id']}",
            "requirements": [{
                "requirement_id": "FR-101" if data["section_id"] == "functional" else "NFR-101",
                "statement": f"Requirement for {data['section_id']}",
                "requirement_type": "FUNCTIONAL" if data["section_id"] == "functional" else "QUALITY",
                "priority": "MUST",
                "source_refs": ["evidence:intake-01"],
                "acceptance_criteria": [f"Verify {data['section_id']}"],
                "verification_method": "Automated test",
                "component_refs": [],
                "depends_on": [],
            }],
            "evidence_refs": ["evidence:intake-01"],
            "dependencies": [],
            "workstream_id": "",
            "workstream_kind": "",
            "existing_asset_id": "",
            "assumptions": [],
            "unknowns": [],
            "version": "1.0.0",
        }
        assignment = data["assignment"]
        result = {
            "contract": "scc.specification.execution-result.v1",
            "project_id": data["project_id"],
            "request_id": data["request_id"],
            "route": data["route"],
            "section_id": data["section_id"],
            "agent_id": data["agent_id"],
            "assignment_task_id": task_id,
            "executor_id": "test-worker",
            "claim_generation": 1,
            "manifest_id": data["prompt_manifest"]["manifest_id"],
            "manifest_digest_sha256": data["prompt_manifest"]["digest_sha256"],
            "contribution": contribution,
        }
        task = SimpleNamespace(
            id=task_id,
            type="scc.specification.contribute",
            input=data,
            status="failed" if self.failed else "completed",
            result=result,
        )
        self.task_store.tasks[task_id] = task
        return task

    def get_environment(self, _name):
        return SimpleNamespace(environment=SimpleNamespace(artifact_store=self.artifacts))


def test_multi_agent_plan_is_assembled_and_published_with_verified_readback():
    async def exercise():
        app = _App()
        receipt = await execute_specification_plan(app, _plan(), timeout_seconds=1)
        assert receipt["contribution_count"] == 2
        assert receipt["requirement_count"] == 2
        assert receipt["verification_case_count"] == 2
        assert receipt["verification_plan_contract"] == "scc.specification.verification-plan.v1"
        assert receipt["consistency_status"] == "CONSISTENT"
        assert len(receipt["consistency_digest_sha256"]) == 64
        artifact_id = receipt["artifact_id"]
        stored_content, stored_metadata = app.artifacts.records[artifact_id]
        published = __import__("json").loads(stored_content)
        assert published["verification_case_count"] == 2
        artifact_request = published["scc_design_artifact_request"]
        assert artifact_request["project_id"] == "PROJECT-COORD-01"
        assert artifact_request["artifact_type"] == "REQUIREMENTS_SPECIFICATION"
        assert artifact_request["evidence_refs"] == ["evidence:intake-01"]
        assert artifact_request["content"]["source_bundle_digest_sha256"] == published["bundle_digest_sha256"]
        assert artifact_request["content"]["verification_status"] == "PLANNED_NOT_EXECUTED"
        assert set(artifact_request) == {"project_id", "artifact_type", "content", "evidence_refs"}
        assert {case["requirement_id"] for case in published["verification_cases"]} == {
            "FR-101", "NFR-101"
        }
        assert all(
            case["contribution_digest_sha256"]
            and case["test_case_id"].startswith("SPEC-")
            for case in published["verification_cases"]
        )
        assert receipt["readback_verified"] is True
        assert receipt["approval_granted"] is False
        assert len(app.artifacts.records) == 1
        return receipt
    receipt = asyncio.run(exercise())
    assert receipt["contract"] == "scc.specification.publication-receipt.v1"


def test_failed_specialist_task_blocks_bundle_publication():
    async def exercise():
        app = _App(failed=True)
        try:
            await execute_specification_plan(app, _plan(), timeout_seconds=1)
        except SpecificationCoordinationError as exc:
            assert "ended with status failed" in str(exc)
        else:
            raise AssertionError("failed specialist assignment must block publication")
        assert not app.artifacts.records
    asyncio.run(exercise())


def test_publication_identity_is_stable_for_exact_plan_replay():
    async def exercise():
        app = _App()
        plan = _plan()
        first = await execute_specification_plan(app, plan, timeout_seconds=1)
        second = await execute_specification_plan(app, plan, timeout_seconds=1)
        assert first["artifact_id"] == second["artifact_id"]
        assert first["artifact_id"].startswith("art_")
        assert first["bundle_digest_sha256"] == second["bundle_digest_sha256"]
        assert len(app.artifacts.records) == 1
    asyncio.run(exercise())


def test_verified_bundle_can_be_persisted_through_authenticated_scc_design_client():
    class _SCCDesignClient:
        def __init__(self):
            self.payloads = []

        async def record_design_artifact(self, payload):
            self.payloads.append(payload)
            return {"artifact_id": "design_artifact_test_01"}

    async def exercise():
        app = _App()
        client = _SCCDesignClient()
        receipt = await execute_specification_plan(
            app, _plan(), timeout_seconds=1, scc_design_client=client
        )
        assert len(client.payloads) == 1
        submitted = client.payloads[0]
        assert submitted["project_id"] == "PROJECT-COORD-01"
        assert submitted["artifact_type"] == "REQUIREMENTS_SPECIFICATION"
        assert submitted["content"]["source_bundle_digest_sha256"] == receipt["bundle_digest_sha256"]
        assert receipt["scc_design_artifact_id"] == "design_artifact_test_01"
        assert receipt["scc_design_artifact_persisted"] is True
        assert receipt["approval_granted"] is False
        assert receipt["execution_authorized"] is False

    asyncio.run(exercise())
