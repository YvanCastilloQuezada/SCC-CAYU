from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from operations import specification_service


def test_application_entrypoint_uses_environment_workload_client_and_existing_coordinator(monkeypatch):
    client = object()
    captured = {}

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
    client = object()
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
