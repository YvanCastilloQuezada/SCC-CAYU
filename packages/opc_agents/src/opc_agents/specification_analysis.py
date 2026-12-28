"""Structural specification analysis for OPC Agents.

This module derives an analysis record from a validated specification
contribution and a baseline AS-IS. It does not invoke models, does not
dispatch to CAYU, and does not create a second analyzer. It is the
contract that the route adapters will consume once the convergence
pipeline is wired.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

from .specification_contribution import Contribution, validate_contribution


class SpecificationAnalysisError(ValueError):
    """Raised when an analysis record is inconsistent."""


@dataclass(frozen=True)
class Component:
    component_id: str
    name: str
    kind: str
    version: str
    source_ref: str


@dataclass(frozen=True)
class Dependency:
    from_component: str
    to_component: str
    kind: str
    contract: str


@dataclass(frozen=True)
class Interface:
    interface_id: str
    from_component: str
    to_component: str
    contract: str


@dataclass(frozen=True)
class CompatibilityAssessment:
    compatible: bool
    breaking_changes: tuple[str, ...] = ()
    notes: str = ""


@dataclass(frozen=True)
class MigrationStep:
    step_id: str
    description: str
    component: str
    rollback_step_id: str


@dataclass(frozen=True)
class RollbackStep:
    step_id: str
    description: str
    component: str
    verifies_after: tuple[str, ...] = ()


@dataclass(frozen=True)
class RegressionCase:
    case_id: str
    description: str
    affected_component: str
    verification_method: str
    requirement_id: str


@dataclass(frozen=True)
class ImpactTrace:
    requirement_id: str
    component_id: str
    test_case_id: str
    evidence_ref: str


@dataclass(frozen=True)
class SpecificationAnalysis:
    analysis_id: str
    project_id: str
    request_id: str
    route: str
    baseline_id: str
    as_is_components: tuple[Component, ...]
    to_be_components: tuple[Component, ...]
    affected_components: tuple[str, ...]
    dependencies: tuple[Dependency, ...]
    interfaces: tuple[Interface, ...]
    backward_compatibility: CompatibilityAssessment
    migration_plan: tuple[MigrationStep, ...]
    rollback_plan: tuple[RollbackStep, ...]
    regression_derivation: tuple[RegressionCase, ...]
    impact_traceability: tuple[ImpactTrace, ...]
    digest_sha256: str = field(default="")


def canonical_json(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    )


def canonical_digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def _analysis_body(analysis: SpecificationAnalysis) -> dict[str, Any]:
    return {
        "analysis_id": analysis.analysis_id,
        "project_id": analysis.project_id,
        "request_id": analysis.request_id,
        "route": analysis.route,
        "baseline_id": analysis.baseline_id,
        "as_is_components": [c.__dict__ for c in analysis.as_is_components],
        "to_be_components": [c.__dict__ for c in analysis.to_be_components],
        "affected_components": list(analysis.affected_components),
        "dependencies": [d.__dict__ for d in analysis.dependencies],
        "interfaces": [i.__dict__ for i in analysis.interfaces],
        "backward_compatibility": {
            "compatible": analysis.backward_compatibility.compatible,
            "breaking_changes": list(analysis.backward_compatibility.breaking_changes),
            "notes": analysis.backward_compatibility.notes,
        },
        "migration_plan": [m.__dict__ for m in analysis.migration_plan],
        "rollback_plan": [r.__dict__ for r in analysis.rollback_plan],
        "regression_derivation": [c.__dict__ for c in analysis.regression_derivation],
        "impact_traceability": [t.__dict__ for t in analysis.impact_traceability],
    }


def analysis_digest(analysis: SpecificationAnalysis) -> str:
    return canonical_digest(_analysis_body(analysis))


def analyze_specification_contribution(
    *,
    contribution: Contribution,
    baseline_id: str,
    as_is_components: tuple[Component, ...],
) -> SpecificationAnalysis:
    """Derive a structural analysis from a validated contribution.

    The contribution's requirements become to-be components at the requirement
    level; the AS-IS baseline is provided by the caller. The affected
    components are the names that appear in both the AS-IS and the TO-BE,
    plus the new ones introduced by the contribution.
    """
    validated = validate_contribution(contribution)
    as_is_ids = {c.component_id for c in as_is_components}
    to_be_components = tuple(
        Component(
            component_id=f"req:{req.requirement_id}",
            name=req.text,
            kind="requirement",
            version="1",
            source_ref=req.source_ref,
        )
        for req in validated.requirements
    )
    to_be_ids = {c.component_id for c in to_be_components}
    affected = tuple(sorted(as_is_ids | to_be_ids))
    dependencies = tuple(
        Dependency(
            from_component=f"req:{req.requirement_id}",
            to_component=f"req:{dependency}",
            kind="requirement_dependency",
            contract="specification.contribution.v1",
        )
        for req in validated.requirements
        for dependency in req.depends_on
    )
    interfaces = tuple(
        Interface(
            interface_id=f"if:{d.from_component}->{d.to_component}",
            from_component=d.from_component,
            to_component=d.to_component,
            contract=d.contract,
        )
        for d in dependencies
    )
    migration_plan = tuple(
        MigrationStep(
            step_id=f"mig:{req.requirement_id}",
            description=f"Implement requirement {req.requirement_id}",
            component=f"req:{req.requirement_id}",
            rollback_step_id=f"roll:{req.requirement_id}",
        )
        for req in validated.requirements
    )
    rollback_plan = tuple(
        RollbackStep(
            step_id=f"roll:{req.requirement_id}",
            description=f"Roll back requirement {req.requirement_id}",
            component=f"req:{req.requirement_id}",
            verifies_after=(f"req:{req.requirement_id}",),
        )
        for req in validated.requirements
    )
    regression_derivation = tuple(
        RegressionCase(
            case_id=f"reg:{req.requirement_id}",
            description=f"Verify {req.requirement_id}",
            affected_component=f"req:{req.requirement_id}",
            verification_method=req.verification_method,
            requirement_id=req.requirement_id,
        )
        for req in validated.requirements
    )
    impact_traceability = tuple(
        ImpactTrace(
            requirement_id=req.requirement_id,
            component_id=f"req:{req.requirement_id}",
            test_case_id=f"reg:{req.requirement_id}",
            evidence_ref=req.source_ref,
        )
        for req in validated.requirements
    )
    analysis = SpecificationAnalysis(
        analysis_id=f"analysis:{validated.contribution_id}",
        project_id=validated.project_id,
        request_id=validated.request_id,
        route=validated.route,
        baseline_id=baseline_id,
        as_is_components=as_is_components,
        to_be_components=to_be_components,
        affected_components=affected,
        dependencies=dependencies,
        interfaces=interfaces,
        backward_compatibility=CompatibilityAssessment(
            compatible=True,
            breaking_changes=(),
            notes="Structural analysis derived from contribution requirements.",
        ),
        migration_plan=migration_plan,
        rollback_plan=rollback_plan,
        regression_derivation=regression_derivation,
        impact_traceability=impact_traceability,
    )
    return validate_analysis(analysis)


def validate_analysis(analysis: SpecificationAnalysis) -> SpecificationAnalysis:
    if analysis.route not in {"A", "B", "C"}:
        raise SpecificationAnalysisError("route must be A, B or C")
    requirement_ids = {c.component_id for c in analysis.to_be_components}
    for req in analysis.requirement_ids if hasattr(analysis, "requirement_ids") else []:
        pass
    traced = {t.requirement_id for t in analysis.impact_traceability}
    for c in analysis.to_be_components:
        if c.component_id.startswith("req:"):
            req_id = c.component_id.removeprefix("req:")
            if req_id not in traced:
                raise SpecificationAnalysisError(
                    f"requirement {req_id!r} is not covered by impact_traceability"
                )
    rollback_ids = {r.step_id for r in analysis.rollback_plan}
    for m in analysis.migration_plan:
        if m.rollback_step_id not in rollback_ids:
            raise SpecificationAnalysisError(
                f"migration step {m.step_id!r} references missing rollback {m.rollback_step_id!r}"
            )
    if analysis.backward_compatibility.breaking_changes and analysis.backward_compatibility.compatible:
        raise SpecificationAnalysisError(
            "backward_compatibility.compatible cannot be True when breaking_changes is non-empty"
        )
    digest = analysis_digest(analysis)
    if analysis.digest_sha256 and analysis.digest_sha256 != digest:
        raise SpecificationAnalysisError("analysis digest_sha256 does not match its content")
    return SpecificationAnalysis(
        analysis_id=analysis.analysis_id,
        project_id=analysis.project_id,
        request_id=analysis.request_id,
        route=analysis.route,
        baseline_id=analysis.baseline_id,
        as_is_components=analysis.as_is_components,
        to_be_components=analysis.to_be_components,
        affected_components=analysis.affected_components,
        dependencies=analysis.dependencies,
        interfaces=analysis.interfaces,
        backward_compatibility=analysis.backward_compatibility,
        migration_plan=analysis.migration_plan,
        rollback_plan=analysis.rollback_plan,
        regression_derivation=analysis.regression_derivation,
        impact_traceability=analysis.impact_traceability,
        digest_sha256=digest,
    )


__all__ = [
    "CompatibilityAssessment",
    "Component",
    "Dependency",
    "ImpactTrace",
    "Interface",
    "MigrationStep",
    "RegressionCase",
    "RollbackStep",
    "SpecificationAnalysis",
    "SpecificationAnalysisError",
    "analysis_digest",
    "analyze_specification_contribution",
    "canonical_digest",
    "canonical_json",
    "validate_analysis",
]
