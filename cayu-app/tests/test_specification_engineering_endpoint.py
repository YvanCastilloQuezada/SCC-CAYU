"""Boundary tests for the SCC specification-engineering dispatch endpoint."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from integrations.http.specification_engineering import (
    handle_scc_specification_engineering,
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
