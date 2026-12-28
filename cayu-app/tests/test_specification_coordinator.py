from __future__ import annotations

from dataclasses import dataclass

import pytest

from cayu_app.operations.specification_coordinator import (
    SpecificationCoordinatorError,
    execute_specification_plan,
)


@dataclass(frozen=True)
class Entry:
    agent_id: str
    section_id: str


@dataclass(frozen=True)
class Plan:
    project_id: str
    request_id: str
    route: str
    digest_sha256: str
    entries: tuple[Entry, ...]


class ContributionExecutor:
    def execute(self, entry):
        return {
            "status": "SUCCEEDED",
            "contribution": {
                "contract": "scc.specification.contribution.v1",
                "project_id": "project-1",
                "request_id": "request-1",
                "route": "A",
                "contributor_agent_id": entry.agent_id,
                "contribution_id": f"contrib-{entry.agent_id}",
                "scope": "Product requirements.",
                "requirements": [{
                    "requirement_id": f"FR-{101 if entry.agent_id.endswith('a') else 102}",
                    "statement": f"Capability from {entry.agent_id}.",
                    "requirement_type": "FUNCTIONAL",
                    "priority": "P1",
                    "source_refs": ["evidence:source"],
                    "acceptance_criteria": ["Behavior is verified."],
                    "verification_method": "Automated test",
                }],
                "evidence_refs": ["evidence:source"],
            },
        }


class ArtifactStore:
    def put(self, payload):
        self.payload = payload
        return {"artifact_ref": "artifact:spec-1", "digest_sha256": "a" * 64}


class SCCDesignClient:
    def submit_requirements_specification(self, **kwargs):
        self.submitted = kwargs
        return {"design_package_id": "design-package-1"}

    def get_design_package(self, design_package_id):
        return {
            "design_package_id": design_package_id,
            "status": "DRAFT",
            "artifact_digest_sha256": self.submitted["artifact_digest_sha256"],
            "bundle_digest_sha256": self.submitted["bundle_digest_sha256"],
        }


def test_multi_agent_plan_is_assembled_persisted_and_published_as_draft():
    plan = Plan(
        project_id="project-1",
        request_id="request-1",
        route="A",
        digest_sha256="b" * 64,
        entries=(Entry("specialist-a", "requirements"), Entry("specialist-b", "architecture")),
    )
    artifacts = ArtifactStore()
    scc = SCCDesignClient()
    receipt = execute_specification_plan(
        plan,
        contribution_executor=ContributionExecutor(),
        artifact_store=artifacts,
        scc_design_client=scc,
    )
    assert receipt["status"] == "SUCCEEDED"
    assert receipt["governance_status"] == "DRAFT"
    assert receipt["readback_verified"] is True
    assert receipt["snapshot_created"] is False
    assert receipt["execution_authorized"] is False
    assert receipt["impact_analysis_status"] == "BLOCKED_BASELINE_MISSING"
    assert artifacts.payload["consistency_status"] == "CONSISTENT"
    assert artifacts.payload["impact_analysis_status"] == "BLOCKED_BASELINE_MISSING"
    assert scc.submitted["status"] == "DRAFT"


def test_failed_specialist_prevents_bundle_publication():
    class FailedExecutor:
        def execute(self, entry):
            return {"status": "FAILED"}

    plan = Plan("project-1", "request-1", "A", "b" * 64, (Entry("specialist-a", "requirements"),))
    with pytest.raises(SpecificationCoordinatorError, match="contribution failed"):
        execute_specification_plan(
            plan,
            contribution_executor=FailedExecutor(),
            artifact_store=ArtifactStore(),
            scc_design_client=SCCDesignClient(),
        )


def test_design_package_readback_mismatch_prevents_success():
    class BadReadbackClient(SCCDesignClient):
        def get_design_package(self, design_package_id):
            return {
                "design_package_id": design_package_id,
                "status": "DRAFT",
                "artifact_digest_sha256": "f" * 64,
                "bundle_digest_sha256": "e" * 64,
            }

    plan = Plan("project-1", "request-1", "A", "b" * 64, (Entry("specialist-a", "requirements"),))
    with pytest.raises(SpecificationCoordinatorError, match="readback differs"):
        execute_specification_plan(
            plan,
            contribution_executor=ContributionExecutor(),
            artifact_store=ArtifactStore(),
            scc_design_client=BadReadbackClient(),
        )
