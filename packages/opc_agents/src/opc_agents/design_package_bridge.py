"""Bridge specialist specification outputs into the existing SCC Design Package.

This module is a pure adapter: it does not persist, approve, review, freeze a
baseline, authorize execution, or create a parallel lifecycle.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import re

from .specification_analysis import SpecificationAnalysis, analyze_specification_bundle
from .specification_contribution import SpecificationBundle, verify_specification_bundle
from .specification_test_cases import SpecificationTestCase


class DesignPackageBridgeError(ValueError):
    """Raised when specialist outputs cannot safely enter the SCC Design Package."""


_SHA256 = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True, slots=True)
class DesignPackageArtifactPayload:
    artifact_type: str
    content: dict
    evidence_refs: tuple[str, ...]

    def api_body(self, project_id: str) -> dict:
        """Return the exact body accepted by SCC's authenticated artifact endpoint."""
        return {
            "project_id": project_id,
            "artifact_type": self.artifact_type,
            "content": self.content,
            "evidence_refs": list(self.evidence_refs),
        }


def build_requirements_artifact_payload(
    bundle: SpecificationBundle,
    analysis: SpecificationAnalysis,
    test_cases: tuple[SpecificationTestCase, ...],
    *,
    specification_plan_digest_sha256: str,
) -> DesignPackageArtifactPayload:
    """Build a body for the existing authenticated /v1/design/artifacts endpoint.

    Review-required analyses remain reviewable; blocker analyses are rejected.
    Test cases are represented as planned verification cases, never as executed
    evidence. Only source evidence references already present in contributions
    are carried as evidence_refs.
    """
    if not verify_specification_bundle(bundle):
        raise DesignPackageBridgeError("specification bundle digest or metadata is invalid")
    if not isinstance(analysis, SpecificationAnalysis):
        raise DesignPackageBridgeError("analysis must use the canonical SpecificationAnalysis contract")
    expected_analysis = analyze_specification_bundle(bundle)
    if analysis != expected_analysis:
        raise DesignPackageBridgeError("analysis does not match the exact specification bundle")
    if analysis.status == "BLOCKED":
        raise DesignPackageBridgeError("blocked specification bundle cannot enter the requirements artifact")
    if (
        not isinstance(specification_plan_digest_sha256, str)
        or not re.fullmatch(r"[0-9a-f]{64}", specification_plan_digest_sha256)
    ):
        raise DesignPackageBridgeError("a lowercase specification plan SHA-256 is required")
    if not isinstance(test_cases, tuple) or not test_cases:
        raise DesignPackageBridgeError("planned verification cases are required")

    requirements = {
        item.requirement_id: item
        for contribution in bundle.contributions
        for item in contribution.requirements
    }
    expected_cases = {
        (requirement.requirement_id, criterion, requirement.verification_method,
         contribution.digest_sha256)
        for contribution in bundle.contributions
        for requirement in contribution.requirements
        for criterion in requirement.acceptance_criteria
    }
    actual_cases = set()
    for case in test_cases:
        if not isinstance(case, SpecificationTestCase):
            raise DesignPackageBridgeError("test_cases must contain typed SpecificationTestCase records")
        if (case.project_id, case.request_id, case.route) != (
            bundle.project_id, bundle.request_id, bundle.route
        ):
            raise DesignPackageBridgeError("test case project, request or route does not match bundle")
        requirement = requirements.get(case.requirement_id)
        if requirement is None:
            raise DesignPackageBridgeError("test case references a requirement outside the bundle")
        contribution = next(
            item for item in bundle.contributions
            if requirement in item.requirements
        )
        if case.contribution_digest_sha256 != contribution.digest_sha256:
            raise DesignPackageBridgeError("test case contribution digest mismatch")
        actual_cases.add((
            case.requirement_id, case.acceptance_criterion,
            case.verification_method, case.contribution_digest_sha256,
        ))
    if actual_cases != expected_cases or len(test_cases) != len(expected_cases):
        raise DesignPackageBridgeError("planned cases must cover every acceptance criterion exactly once")

    evidence_refs = tuple(sorted({
        ref for contribution in bundle.contributions for ref in contribution.evidence_refs
    }))
    content = {
        "contract": "scc.design-package.requirements-from-opc.v1",
        "project_id": bundle.project_id,
        "request_id": bundle.request_id,
        "route": bundle.route,
        "source_bundle_digest_sha256": bundle.digest_sha256,
        "specification_plan_digest_sha256": specification_plan_digest_sha256,
        "analysis": asdict(analysis),
        "contributions": [
            item.canonical_payload() for item in bundle.contributions
        ],
        "planned_verification_cases": [asdict(item) for item in test_cases],
        "verification_status": "PLANNED_NOT_EXECUTED",
    }
    return DesignPackageArtifactPayload(
        artifact_type="REQUIREMENTS_SPECIFICATION",
        content=content,
        evidence_refs=evidence_refs,
    )


__all__ = [
    "DesignPackageArtifactPayload",
    "DesignPackageBridgeError",
    "build_requirements_artifact_payload",
]
