from __future__ import annotations

import asyncio
import pytest

import operations.specification_service as service
from opc_agents.specification_test_cases import SpecificationTestCase, service_contract_runner_id


def _artifact_fixture():
    case = SpecificationTestCase(
        test_case_id="case-FR-101-001",
        project_id="project-verify",
        request_id="request-verify",
        route="A",
        requirement_id="FR-101",
        contribution_digest_sha256="c" * 64,
        acceptance_criterion="The endpoint returns the required result.",
        verification_method="Automated service-contract probe",
        section_id="requirements_specification",
    )
    content = {
        "contract": "scc.design-package.requirements-from-opc.v1",
        "project_id": case.project_id,
        "request_id": case.request_id,
        "route": case.route,
        "source_bundle_digest_sha256": "a" * 64,
        "specification_plan_digest_sha256": "b" * 64,
        "planned_verification_cases": [case.canonical_payload()],
    }
    artifact = {
        "artifact_id": "artifact-verify-001",
        "project_id": case.project_id,
        "artifact_type": "REQUIREMENTS_SPECIFICATION",
        "content": content,
        "content_digest_sha256": service._canonical_digest(content),
        "evidence_refs": ["discovery:source-001"],
        "review_status": "DRAFT",
    }
    return case, artifact


class FakeSCCArtifactClient:
    def __init__(self, artifact):
        self.artifact = artifact
        self.read_ids = []

    async def get_design_artifact(self, artifact_id):
        self.read_ids.append(artifact_id)
        return self.artifact


def test_load_publication_receipt_uses_authenticated_scc_artifact_readback():
    case, artifact = _artifact_fixture()
    client = FakeSCCArtifactClient(artifact)
    receipt = asyncio.run(
        service.load_specification_publication_receipt_from_scc(
            client,
            specification_artifact_id=artifact["artifact_id"],
            project_id=case.project_id,
            request_id=case.request_id,
            route=case.route,
        )
    )
    assert client.read_ids == [artifact["artifact_id"]]
    assert receipt["contract"] == "scc.specification.publication-receipt.v1"
    assert receipt["scc_design_artifact_readback_verified"] is True
    assert receipt["scc_design_artifact_content_digest_sha256"] == artifact["content_digest_sha256"]
    assert receipt["planned_verification_cases"] == artifact["content"]["planned_verification_cases"]
    assert receipt["runner_assignments"] == {
        case.test_case_id: service_contract_runner_id(case.test_case_id)
    }


def test_load_publication_receipt_rejects_digest_mismatch():
    case, artifact = _artifact_fixture()
    artifact["content_digest_sha256"] = "0" * 64
    client = FakeSCCArtifactClient(artifact)
    with pytest.raises(service.SpecificationCoordinationError, match="content digest is invalid"):
        asyncio.run(
            service.load_specification_publication_receipt_from_scc(
                client,
                specification_artifact_id=artifact["artifact_id"],
                project_id=case.project_id,
                request_id=case.request_id,
                route=case.route,
            )
        )


def test_load_publication_receipt_rejects_cross_request_artifact():
    case, artifact = _artifact_fixture()
    client = FakeSCCArtifactClient(artifact)
    with pytest.raises(service.SpecificationCoordinationError, match="exact planned verification scope"):
        asyncio.run(
            service.load_specification_publication_receipt_from_scc(
                client,
                specification_artifact_id=artifact["artifact_id"],
                project_id=case.project_id,
                request_id="different-request",
                route=case.route,
            )
        )


def test_from_scc_service_preflights_real_runner_then_delegates(monkeypatch):
    case, artifact = _artifact_fixture()
    client = FakeSCCArtifactClient(artifact)
    resolved = []

    class Registry:
        def resolve(self, runner_id):
            resolved.append(runner_id)
            return object()

    monkeypatch.setattr(service, "build_service_contract_runner_registry_from_environment", Registry)
    calls = {}

    async def fake_execute(app, planned_cases, **kwargs):
        calls["app"] = app
        calls["cases"] = planned_cases
        calls["kwargs"] = kwargs
        return {"receipt": {"status": "PERSISTED"}}

    monkeypatch.setattr(service, "execute_planned_specification_verifications", fake_execute)
    app = object()
    result = asyncio.run(
        service.execute_and_reconcile_specification_verifications_from_scc(
            app,
            project_id=case.project_id,
            request_id=case.request_id,
            route=case.route,
            specification_artifact_id=artifact["artifact_id"],
            scc_client=client,
        )
    )
    assert result["receipt"]["status"] == "PERSISTED"
    assert resolved == [service_contract_runner_id(case.test_case_id)]
    assert calls["app"] is app
    assert calls["cases"][0] == case
    assert calls["kwargs"]["publication_receipt"]["scc_design_artifact_readback_verified"] is True
    assert calls["kwargs"]["scc_client"] is client


def test_from_scc_service_fails_before_enqueue_when_real_probe_config_is_missing(monkeypatch):
    case, artifact = _artifact_fixture()
    client = FakeSCCArtifactClient(artifact)

    def missing_registry():
        raise ValueError("SCC_SPECIFICATION_VERIFICATION_PROBES_JSON is absent")

    monkeypatch.setattr(service, "build_service_contract_runner_registry_from_environment", missing_registry)

    async def must_not_enqueue(*args, **kwargs):
        raise AssertionError("verification tasks must not be enqueued without real probes")

    monkeypatch.setattr(service, "execute_planned_specification_verifications", must_not_enqueue)
    with pytest.raises(service.SpecificationVerificationConfigurationError, match="no verification tasks were enqueued"):
        asyncio.run(
            service.execute_and_reconcile_specification_verifications_from_scc(
                object(),
                project_id=case.project_id,
                request_id=case.request_id,
                route=case.route,
                specification_artifact_id=artifact["artifact_id"],
                scc_client=client,
            )
        )
