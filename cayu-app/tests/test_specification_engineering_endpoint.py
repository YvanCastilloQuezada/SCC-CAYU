"""Boundary tests for the SCC specification-engineering dispatch endpoint."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from integrations.http.specification_engineering import (
    handle_scc_specification_engineering,
    handle_scc_specification_verification_execution,
)


def _request(token):
    headers = {} if token is None else {"authorization": token}
    return SimpleNamespace(headers=headers)


def _payload(**overrides):
    base = {
        "project_id": "project-001",
        "request_id": "request-001",
        "objective_id": "objective-001",
        "plan_id": "plan-001",
        "task_id": "task-001",
        "target_phase_id": "A6",
        "sections": [{"section_id": "FR-001"}],
        "model_profile_ref": "profile-001",
        "policy_ref": "policy-001",
        "tools_ref": "tools-001",
    }
    base.update(overrides)
    return base


def test_missing_token_fails_closed(monkeypatch):
    monkeypatch.delenv("CAYU_SCC_DISPATCH_TOKEN", raising=False)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(handle_scc_specification_engineering(
            object(), _payload(), _request("Bearer whatever")))
    assert exc.value.status_code == 503


def test_wrong_token_unauthorized(monkeypatch):
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "secret-token")
    with pytest.raises(HTTPException) as exc:
        asyncio.run(handle_scc_specification_engineering(
            object(), _payload(), _request("Bearer wrong")))
    assert exc.value.status_code == 401


def test_missing_required_field_rejected(monkeypatch):
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "secret-token")
    payload = _payload()
    del payload["project_id"]
    with pytest.raises(HTTPException) as exc:
        asyncio.run(handle_scc_specification_engineering(
            object(), payload, _request("Bearer secret-token")))
    assert exc.value.status_code == 422
    assert "project_id" in exc.value.detail


def test_unsupported_field_rejected(monkeypatch):
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "secret-token")
    with pytest.raises(HTTPException) as exc:
        asyncio.run(handle_scc_specification_engineering(
            object(), _payload(bogus_field="x"), _request("Bearer secret-token")))
    assert exc.value.status_code == 422
    assert "bogus_field" in exc.value.detail


def test_empty_sections_rejected(monkeypatch):
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "secret-token")
    with pytest.raises(HTTPException) as exc:
        asyncio.run(handle_scc_specification_engineering(
            object(), _payload(sections=[]), _request("Bearer secret-token")))
    assert exc.value.status_code == 422


def test_invalid_section_rejected(monkeypatch):
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "secret-token")
    with pytest.raises(HTTPException) as exc:
        asyncio.run(handle_scc_specification_engineering(
            object(), _payload(sections=[{"totally_unknown": 1}]),
            _request("Bearer secret-token")))
    assert exc.value.status_code == 422


def test_happy_path_delegates_and_keeps_governance(monkeypatch):
    import operations.specification_service as svc
    import opc_agents.specification_prompt_plan as spp

    class FakeSection:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    calls = {}

    async def fake_execute(app, **kwargs):
        calls["kwargs"] = kwargs
        return {
            "scc_design_artifact_persisted": True,
            "approval_granted": False,
            "snapshot_created": False,
            "execution_authorized": False,
            "scc_review_status": "PENDING_SCC_REVIEW",
        }

    monkeypatch.setattr(spp, "SpecificationSectionRequest", FakeSection)
    monkeypatch.setattr(
        svc, "compile_and_execute_specification_engineering_from_scc", fake_execute)
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "secret-token")

    result = asyncio.run(handle_scc_specification_engineering(
        object(), _payload(), _request("Bearer secret-token")))
    assert result["approval_granted"] is False
    assert result["snapshot_created"] is False
    assert result["execution_authorized"] is False
    assert result["scc_review_status"] == "PENDING_SCC_REVIEW"
    assert isinstance(calls["kwargs"]["sections"][0], FakeSection)


def _verification_payload(**overrides):
    base = {
        "project_id": "project-001",
        "request_id": "request-001",
        "route": "A",
        "specification_artifact_id": "artifact-001",
    }
    base.update(overrides)
    return base


def test_verification_execution_endpoint_requires_machine_token(monkeypatch):
    monkeypatch.delenv("CAYU_SCC_DISPATCH_TOKEN", raising=False)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(handle_scc_specification_verification_execution(
            object(), _verification_payload(), _request("Bearer whatever")))
    assert exc.value.status_code == 503


def test_verification_execution_endpoint_rejects_wrong_machine_token(monkeypatch):
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "secret-token")
    with pytest.raises(HTTPException) as exc:
        asyncio.run(handle_scc_specification_verification_execution(
            object(), _verification_payload(), _request("Bearer wrong")))
    assert exc.value.status_code == 401


def test_verification_execution_endpoint_rejects_client_supplied_plan(monkeypatch):
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "secret-token")
    with pytest.raises(HTTPException) as exc:
        asyncio.run(handle_scc_specification_verification_execution(
            object(),
            _verification_payload(planned_verification_cases=[{"test_case_id": "forged"}]),
            _request("Bearer secret-token"),
        ))
    assert exc.value.status_code == 422
    assert "planned_verification_cases" in exc.value.detail


def test_verification_execution_endpoint_delegates_using_scc_artifact_identity(monkeypatch):
    import operations.specification_service as svc
    import opc_agents.scc_dispatch as dispatch

    fake_client = object()
    calls = {}

    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "secret-token")
    monkeypatch.setattr(
        dispatch.SCCDispatchClient,
        "from_environment",
        classmethod(lambda cls: fake_client),
    )

    async def fake_execute(app, **kwargs):
        calls["app"] = app
        calls["kwargs"] = kwargs
        return {"receipt": {"contract": "scc.specification.verification-execution-receipt.v1"}}

    monkeypatch.setattr(
        svc, "execute_and_reconcile_specification_verifications_from_scc", fake_execute
    )
    app = object()
    result = asyncio.run(handle_scc_specification_verification_execution(
        app,
        _verification_payload(timeout_seconds=90, poll_interval_seconds=0.5),
        _request("Bearer secret-token"),
    ))
    assert result["receipt"]["contract"] == "scc.specification.verification-execution-receipt.v1"
    assert calls["app"] is app
    assert calls["kwargs"]["project_id"] == "project-001"
    assert calls["kwargs"]["request_id"] == "request-001"
    assert calls["kwargs"]["route"] == "A"
    assert calls["kwargs"]["specification_artifact_id"] == "artifact-001"
    assert calls["kwargs"]["scc_client"] is fake_client
    assert calls["kwargs"]["timeout_seconds"] == 90.0
    assert calls["kwargs"]["poll_interval_seconds"] == 0.5


def test_verification_execution_endpoint_maps_missing_real_probe_configuration_to_503(monkeypatch):
    import operations.specification_service as svc
    import opc_agents.scc_dispatch as dispatch

    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "secret-token")
    monkeypatch.setattr(
        dispatch.SCCDispatchClient,
        "from_environment",
        classmethod(lambda cls: object()),
    )

    async def missing_probe_config(*args, **kwargs):
        raise svc.SpecificationVerificationConfigurationError(
            "real SCC_SPECIFICATION_VERIFICATION_PROBES_JSON configuration is required"
        )

    monkeypatch.setattr(
        svc, "execute_and_reconcile_specification_verifications_from_scc",
        missing_probe_config,
    )
    with pytest.raises(HTTPException) as exc:
        asyncio.run(handle_scc_specification_verification_execution(
            object(), _verification_payload(), _request("Bearer secret-token")))
    assert exc.value.status_code == 503



def _design_package_payload(**overrides):
    payload = {
        "project_id": "project-001",
        "request_id": "request-001",
        "route": "A",
        "artifact_proposals": {"stub": {"content": "must be rejected by the service"}},
        "evidence_refs": ["evidence:design-package:001"],
    }
    payload.update(overrides)
    return payload


def test_design_package_publication_endpoint_requires_machine_token(monkeypatch):
    from integrations.http.specification_engineering import handle_scc_design_package_publication
    monkeypatch.delenv("CAYU_SCC_DISPATCH_TOKEN", raising=False)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(handle_scc_design_package_publication(
            object(), _design_package_payload(), _request("Bearer x")))
    assert exc.value.status_code == 503


def test_design_package_publication_endpoint_rejects_unsupported_payload_fields(monkeypatch):
    from integrations.http.specification_engineering import handle_scc_design_package_publication
    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "secret-token")
    with pytest.raises(HTTPException) as exc:
        asyncio.run(handle_scc_design_package_publication(
            object(), _design_package_payload(extra="not-allowed"), _request("Bearer secret-token")))
    assert exc.value.status_code == 422
    assert "extra" in exc.value.detail


def test_design_package_publication_endpoint_delegates_to_canonical_service(monkeypatch):
    import operations.specification_service as service
    import opc_agents.scc_dispatch as dispatch
    from integrations.http.specification_engineering import handle_scc_design_package_publication

    monkeypatch.setenv("CAYU_SCC_DISPATCH_TOKEN", "secret-token")
    fake_client = object()
    monkeypatch.setattr(
        dispatch.SCCDispatchClient, "from_environment",
        classmethod(lambda cls: fake_client),
    )
    calls = {}
    async def fake_publish(**kwargs):
        calls.update(kwargs)
        return {
            "contract": "cayu.specification.design-package-manifest.v1",
            "artifact_count": 11,
            "publication_status": "DRAFT_COMPLETE_PENDING_INDEPENDENT_REVIEW",
            "approval_granted": False,
            "snapshot_created": False,
            "execution_authorized": False,
        }
    monkeypatch.setattr(service, "publish_design_package_artifacts_from_scc", fake_publish)
    app = object()
    payload = _design_package_payload()
    result = asyncio.run(handle_scc_design_package_publication(
        app, payload, _request("Bearer secret-token")))
    assert result["artifact_count"] == 11
    assert calls["project_id"] == payload["project_id"]
    assert calls["request_id"] == payload["request_id"]
    assert calls["route"] == "A"
    assert calls["artifact_proposals"] is payload["artifact_proposals"]
    assert calls["evidence_refs"] is payload["evidence_refs"]
    assert calls["scc_design_client"] is fake_client
