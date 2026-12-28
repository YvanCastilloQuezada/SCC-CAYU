"""CAYU-native multi-agent orchestration for Specification Engineering.

Specialist contribution tasks are not implementation work packages. This
coordinator assembles a requirements specification and publishes it as DRAFT
to SCC; it never approves, snapshots, authorizes or dispatches implementation.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Any, Iterable

from opc_agents.specification_analysis import (
    SpecificationBaseline,
    analyze_specification_bundle,
)
from opc_agents.specification_contribution import (
    SpecificationContribution,
    SpecificationRequirement,
    assemble_specification_bundle,
)
from opc_agents.specification_test_cases import derive_specification_test_cases


class SpecificationCoordinationError(RuntimeError):
    """Raised when the specification workflow cannot complete safely."""


# Backwards-compatible spelling retained for callers introduced in the current increment.
SpecificationCoordinatorError = SpecificationCoordinationError


def _typed_contribution(raw: dict[str, Any]) -> SpecificationContribution:
    requirements = tuple(
        item if isinstance(item, SpecificationRequirement)
        else SpecificationRequirement(**dict(item))
        for item in raw.get("requirements", ())
    )
    payload = dict(raw)
    payload["requirements"] = requirements
    return SpecificationContribution(**payload)


def _bundle_payload(
    bundle: Any,
    plan: Any,
    *,
    baseline: SpecificationBaseline | None = None,
    change_intent: str | None = None,
) -> dict[str, Any]:
    analysis = analyze_specification_bundle(
        bundle, baseline=baseline, change_intent=change_intent,
    )
    if analysis.status == "BLOCKED":
        raise SpecificationCoordinationError(
            "Specification bundle has blocking consistency findings."
        )
    return {
        "contract": "scc.requirements-specification.artifact.v1",
        "project_id": bundle.project_id,
        "request_id": bundle.request_id,
        "route": bundle.route,
        "bundle_digest_sha256": bundle.digest_sha256,
        "plan_digest_sha256": plan.digest_sha256,
        "consistency_status": analysis.status,
        "consistency_digest_sha256": analysis.digest_sha256,
        "consistency_analysis": asdict(analysis),
        "impact_analysis_status": analysis.impact_status,
        "impact_analysis_blockers": [asdict(item) for item in analysis.impact_findings],
        "baseline_ref": analysis.baseline_ref,
        "baseline_digest_sha256": analysis.baseline_digest_sha256,
        "change_intent": analysis.change_intent,
        "verification_cases": [
            asdict(item) for item in derive_specification_test_cases(bundle)
        ],
        "contributions": [
            item.canonical_payload() for item in bundle.contributions
        ],
        "governance_status": "DRAFT",
        "approval_authority": "SCC_HUMAN_REVIEW",
        "snapshot_created": False,
        "execution_authorized": False,
    }


def execute_specification_plan(
    plan: Any,
    *,
    contribution_executor: Any,
    artifact_store: Any,
    scc_design_client: Any,
    baseline: SpecificationBaseline | None = None,
    change_intent: str | None = None,
) -> dict[str, Any]:
    """Execute specialist contributions, converge, persist and publish one DRAFT."""
    if not plan.entries:
        raise SpecificationCoordinationError("Specification plan has no specialist entries.")
    contributions: list[SpecificationContribution] = []
    task_receipts: list[dict[str, Any]] = []
    for entry in plan.entries:
        receipt = contribution_executor.execute(entry)
        if not isinstance(receipt, dict) or receipt.get("status") != "SUCCEEDED":
            raise SpecificationCoordinationError(
                f"Specialist contribution failed for {entry.agent_id}."
            )
        task_receipts.append(receipt)
        raw = receipt.get("contribution")
        if not isinstance(raw, dict):
            raise SpecificationCoordinationError(
                f"Specialist {entry.agent_id} returned no structured contribution."
            )
        contribution = _typed_contribution(raw)
        if (
            contribution.project_id != plan.project_id
            or contribution.request_id != plan.request_id
            or contribution.route != plan.route
            or contribution.contributor_agent_id != entry.agent_id
        ):
            raise SpecificationCoordinationError(
                f"Specialist contribution identity mismatch for {entry.agent_id}."
            )
        contributions.append(contribution)

    bundle = assemble_specification_bundle(contributions)
    payload = _bundle_payload(
        bundle, plan, baseline=baseline, change_intent=change_intent,
    )
    artifact = artifact_store.put(payload)
    if not artifact or not artifact.get("artifact_ref") or not artifact.get("digest_sha256"):
        raise SpecificationCoordinationError("ArtifactStore did not return a durable artifact receipt.")
    published = scc_design_client.submit_requirements_specification(
        project_id=bundle.project_id,
        request_id=bundle.request_id,
        route=bundle.route,
        artifact_ref=artifact["artifact_ref"],
        artifact_digest_sha256=artifact["digest_sha256"],
        bundle_digest_sha256=bundle.digest_sha256,
        status="DRAFT",
    )
    if not isinstance(published, dict) or not published.get("design_package_id"):
        raise SpecificationCoordinationError("SCC did not return a Design Package identity.")
    readback = scc_design_client.get_design_package(published["design_package_id"])
    if not isinstance(readback, dict):
        raise SpecificationCoordinationError("SCC Design Package readback failed.")
    if (
        readback.get("status") != "DRAFT"
        or readback.get("artifact_digest_sha256") != artifact["digest_sha256"]
        or readback.get("bundle_digest_sha256") != bundle.digest_sha256
    ):
        raise SpecificationCoordinationError("SCC Design Package readback differs from the submitted artifact.")
    return {
        "status": "SUCCEEDED",
        "project_id": bundle.project_id,
        "request_id": bundle.request_id,
        "route": bundle.route,
        "bundle_digest_sha256": bundle.digest_sha256,
        "artifact_ref": artifact["artifact_ref"],
        "artifact_digest_sha256": artifact["digest_sha256"],
        "design_package_id": published["design_package_id"],
        "consistency_status": payload["consistency_status"],
        "consistency_digest_sha256": payload["consistency_digest_sha256"],
        "impact_analysis_status": payload["impact_analysis_status"],
        "impact_analysis_blockers": payload["impact_analysis_blockers"],
        "baseline_digest_sha256": payload["baseline_digest_sha256"],
        "task_receipts": task_receipts,
        "governance_status": "DRAFT",
        "readback_verified": True,
        "snapshot_created": False,
        "execution_authorized": False,
    }


__all__ = [
    "SpecificationCoordinationError",
    "SpecificationCoordinatorError",
    "execute_specification_plan",
]
