"""Deterministic structural consistency analysis for specification bundles.

This module detects auditable structural defects and review candidates. It does
not use an LLM, approve requirements, infer product facts, or make SCC decisions.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

from .specification_contribution import (
    SpecificationBundle,
    SpecificationContributionError,
    verify_specification_bundle,
)


class SpecificationAnalysisError(ValueError):
    """Raised when a bundle cannot be analyzed safely."""


@dataclass(frozen=True, slots=True)
class SpecificationFinding:
    finding_id: str
    severity: str
    code: str
    requirement_ids: tuple[str, ...]
    message: str


@dataclass(frozen=True, slots=True)
class SpecificationAnalysis:
    contract: str
    project_id: str
    request_id: str
    route: str
    bundle_digest_sha256: str
    status: str
    findings: tuple[SpecificationFinding, ...]
    digest_sha256: str

    @property
    def can_converge(self) -> bool:
        return self.status == "CONSISTENT" and not any(
            item.severity == "BLOCKER" for item in self.findings
        )


def _normalized_statement(value: str) -> str:
    return re.sub(r"\s+", " ", value.casefold()).strip(" .;:")


def analyze_specification_bundle(
    bundle: SpecificationBundle,
) -> SpecificationAnalysis:
    """Check dependency cycles and duplicate normalized requirement statements."""
    if not isinstance(bundle, SpecificationBundle):
        raise SpecificationAnalysisError("bundle must be a validated SpecificationBundle")
    if not verify_specification_bundle(bundle):
        raise SpecificationAnalysisError("bundle content or metadata does not match its canonical digest")

    requirements = {
        requirement.requirement_id: requirement
        for contribution in bundle.contributions
        for requirement in contribution.requirements
    }
    findings: list[SpecificationFinding] = []

    normalized: dict[str, list[str]] = {}
    for requirement_id, requirement in requirements.items():
        normalized.setdefault(_normalized_statement(requirement.statement), []).append(requirement_id)
    for statement, ids in sorted(normalized.items()):
        if statement and len(ids) > 1:
            findings.append(SpecificationFinding(
                finding_id="",
                severity="REVIEW",
                code="POSSIBLE_DUPLICATE_REQUIREMENT",
                requirement_ids=tuple(sorted(ids)),
                message="Distinct requirement IDs have identical normalized statements; independent review is required.",
            ))

    # Explicit assumptions and unknowns are part of the contribution contract.
    # Ignoring them would let an apparently clean bundle converge while material
    # discovery gaps remain visible only in raw contributor payloads.
    for contribution in bundle.contributions:
        requirement_ids_for_contribution = tuple(sorted(
            item.requirement_id for item in contribution.requirements
        ))
        if contribution.assumptions:
            findings.append(SpecificationFinding(
                finding_id="",
                severity="REVIEW",
                code="ASSUMPTIONS_REQUIRE_VALIDATION",
                requirement_ids=requirement_ids_for_contribution,
                message=(
                    f"Contribution {contribution.contribution_id} declares "
                    f"{len(contribution.assumptions)} assumption(s); validate them "
                    "against evidence before convergence."
                ),
            ))
        if contribution.unknowns:
            findings.append(SpecificationFinding(
                finding_id="",
                severity="REVIEW",
                code="UNRESOLVED_SPECIFICATION_UNKNOWNS",
                requirement_ids=requirement_ids_for_contribution,
                message=(
                    f"Contribution {contribution.contribution_id} declares "
                    f"{len(contribution.unknowns)} unresolved unknown(s); clarify "
                    "their impact before convergence."
                ),
            ))

    visiting: list[str] = []
    visited: set[str] = set()
    cycles: set[tuple[str, ...]] = set()

    def visit(requirement_id: str) -> None:
        if requirement_id in visiting:
            cycle = visiting[visiting.index(requirement_id):]
            canonical = tuple(sorted(set(cycle)))
            cycles.add(canonical)
            return
        if requirement_id in visited:
            return
        visiting.append(requirement_id)
        for dependency in sorted(requirements[requirement_id].depends_on):
            if dependency in requirements:
                visit(dependency)
        visiting.pop()
        visited.add(requirement_id)

    for requirement_id in sorted(requirements):
        visit(requirement_id)

    for cycle in sorted(cycles):
        findings.append(SpecificationFinding(
            finding_id="",
            severity="BLOCKER",
            code="REQUIREMENT_DEPENDENCY_CYCLE",
            requirement_ids=cycle,
            message="Requirement dependency graph contains a cycle; convergence is blocked.",
        ))

    finalized: list[SpecificationFinding] = []
    for finding in findings:
        identity = {
            "bundle_digest_sha256": bundle.digest_sha256,
            "severity": finding.severity,
            "code": finding.code,
            "requirement_ids": list(finding.requirement_ids),
            "message": finding.message,
        }
        finding_id = "SANA-" + hashlib.sha256(
            json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:16]
        finalized.append(SpecificationFinding(
            finding_id=finding_id,
            severity=finding.severity,
            code=finding.code,
            requirement_ids=finding.requirement_ids,
            message=finding.message,
        ))

    status = "BLOCKED" if any(item.severity == "BLOCKER" for item in finalized) else (
        "REVIEW_REQUIRED" if finalized else "CONSISTENT"
    )
    body = {
        "contract": "scc.specification.analysis.v1",
        "project_id": bundle.project_id,
        "request_id": bundle.request_id,
        "route": bundle.route,
        "bundle_digest_sha256": bundle.digest_sha256,
        "status": status,
        "findings": [asdict(item) for item in finalized],
    }
    digest = hashlib.sha256(
        json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return SpecificationAnalysis(
        contract=body["contract"],
        project_id=bundle.project_id,
        request_id=bundle.request_id,
        route=bundle.route,
        bundle_digest_sha256=bundle.digest_sha256,
        status=status,
        findings=tuple(finalized),
        digest_sha256=digest,
    )


__all__ = [
    "SpecificationAnalysis",
    "SpecificationAnalysisError",
    "SpecificationFinding",
    "analyze_specification_bundle",
]
