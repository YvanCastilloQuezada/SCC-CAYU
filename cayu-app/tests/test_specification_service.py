from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from operations import specification_service


def test_application_entrypoint_uses_environment_workload_client_and_existing_coordinator(monkeypatch):
    async def fake_readback(artifact_id):
        return {
            "artifact_id": artifact_id,
            "project_id": "project-01",
            "artifact_type": "REQUIREMENTS_SPECIFICATION",
            "content": {"requirements": []},
            "content_digest_sha256": "a" * 64,
            "evidence_refs": ["evidence:bundle:01"],
            "review_status": "DRAFT",
        }
    client = object()
    captured = {}

    monkeypatch.setattr(
        specification_service.SCCDispatchClient,
        "get_design_artifact",
        lambda self, artifact_id: fake_readback(artifact_id),
    )

    monkeypatch.setattr(
        specification_service.SCCDispatchClient,
        "from_environment",
        classmethod(lambda cls: client),
    )

    async def fake_execute(app, plan, **kwargs):
        captured.update(app=app, plan=plan, kwargs=kwargs)
        return {
            "contract": "scc.specification.publication-receipt.v1",
            "scc_design_artifact_id": "design-artifact-01",
            "scc_design_artifact_persisted": True,
            "project_id": "project-01",
            "scc_design_artifact_content_digest_sha256": "a" * 64,
            "scc_design_artifact_evidence_refs": ["evidence:bundle:01"],
            "approval_granted": False,
            "snapshot_created": False,
            "execution_authorized": False,
        }

    monkeypatch.setattr(specification_service, "execute_specification_plan", fake_execute)
    app, plan = object(), SimpleNamespace(contract="scc.specification.prompt_plan.v1")

    receipt = asyncio.run(
        specification_service.execute_specification_engineering(
            app, plan, timeout_seconds=17, poll_interval_seconds=0.5
        )
    )

    assert captured["app"] is app
    assert captured["plan"] is plan
    assert captured["kwargs"]["scc_design_client"] is client
    assert captured["kwargs"]["timeout_seconds"] == 17
    assert captured["kwargs"]["poll_interval_seconds"] == 0.5
    assert receipt["scc_design_artifact_id"] == "design-artifact-01"


def test_application_entrypoint_accepts_explicit_client_without_constructing_credentials(monkeypatch):
    async def fake_readback(artifact_id):
        return {
            "artifact_id": artifact_id,
            "project_id": "project-01",
            "artifact_type": "REQUIREMENTS_SPECIFICATION",
            "content": {"requirements": []},
            "content_digest_sha256": "a" * 64,
            "evidence_refs": ["evidence:bundle:01"],
            "review_status": "DRAFT",
        }
    client = SimpleNamespace(get_design_artifact=fake_readback)
    captured = {}

    def forbidden_environment_client(cls):
        raise AssertionError("injected client must bypass environment construction")

    monkeypatch.setattr(
        specification_service.SCCDispatchClient,
        "from_environment",
        classmethod(forbidden_environment_client),
    )

    async def fake_execute(app, plan, **kwargs):
        captured.update(kwargs)
        return {
            "scc_design_artifact_id": "design-artifact-02",
            "scc_design_artifact_persisted": True,
            "project_id": "project-01",
            "scc_design_artifact_content_digest_sha256": "a" * 64,
            "scc_design_artifact_evidence_refs": ["evidence:bundle:01"],
            "approval_granted": False,
            "snapshot_created": False,
            "execution_authorized": False,
        }

    monkeypatch.setattr(specification_service, "execute_specification_plan", fake_execute)
    asyncio.run(
        specification_service.execute_specification_engineering(
            object(), object(), scc_design_client=client
        )
    )
    assert captured["scc_design_client"] is client


@pytest.mark.parametrize(
    "receipt",
    [
        {
            "scc_design_artifact_id": None,
            "scc_design_artifact_persisted": False,
            "approval_granted": False,
            "snapshot_created": False,
            "execution_authorized": False,
        },
        {
            "scc_design_artifact_id": "design-artifact-03",
            "scc_design_artifact_persisted": True,
            "approval_granted": True,
            "snapshot_created": False,
            "execution_authorized": False,
        },
    ],
)
def test_application_entrypoint_fails_closed_when_scc_persistence_or_governance_boundary_is_invalid(
    monkeypatch, receipt
):
    async def fake_execute(app, plan, **kwargs):
        return receipt

    monkeypatch.setattr(specification_service, "execute_specification_plan", fake_execute)
    monkeypatch.setattr(
        specification_service.SCCDispatchClient,
        "from_environment",
        classmethod(lambda cls: object()),
    )

    with pytest.raises(specification_service.SpecificationCoordinationError):
        asyncio.run(
            specification_service.execute_specification_engineering(object(), object())
        )



def test_project_director_handoff_compiles_then_executes_the_exact_plan(monkeypatch):
    context = object()
    sections = (object(),)
    director = object()
    plan = object()
    app = object()
    client = object()
    calls = {}

    def fake_compile(actual_context, route, actual_sections, **kwargs):
        calls["compile"] = (actual_context, route, actual_sections, kwargs)
        return plan

    async def fake_execute(actual_app, actual_plan, **kwargs):
        calls["execute"] = (actual_app, actual_plan, kwargs)
        return {"artifact_id": "bundle-01"}

    monkeypatch.setattr(
        specification_service, "compile_specification_prompt_plan", fake_compile
    )
    monkeypatch.setattr(
        specification_service, "execute_specification_engineering", fake_execute
    )

    receipt = asyncio.run(
        specification_service.compile_and_execute_specification_engineering(
            app,
            context=context,
            route="B",
            sections=sections,
            model_profile_ref="model-profile:v1",
            policy_ref="policy:v1",
            tools_ref="tools:v1",
            director=director,
            scc_design_client=client,
            environment_name="local",
            timeout_seconds=91,
            poll_interval_seconds=0.75,
        )
    )

    compiled = calls["compile"]
    assert compiled[0] is context
    assert compiled[1] == "B"
    assert compiled[2] is sections
    assert compiled[3] == {
        "model_profile_ref": "model-profile:v1",
        "policy_ref": "policy:v1",
        "tools_ref": "tools:v1",
        "director": director,
    }
    executed = calls["execute"]
    assert executed[0] is app
    assert executed[1] is plan
    assert executed[2] == {
        "scc_design_client": client,
        "environment_name": "local",
        "timeout_seconds": 91,
        "poll_interval_seconds": 0.75,
    }
    assert receipt == {"artifact_id": "bundle-01"}
