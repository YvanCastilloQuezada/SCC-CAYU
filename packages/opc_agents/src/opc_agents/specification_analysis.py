"""Deterministic structural, impact, compatibility and regression analysis.

Impact analysis consumes an SCC-authorized, request-scoped baseline. It does not
invent AS-IS components, interfaces, dependencies or tests. Missing baseline data
is reported as a blocker; unknown compatibility is never represented as compatible.

Every affected existing component and interface requires its own passing baseline
regression coverage. Dependency removals require an explicit migration declaration;
an empty TO-BE dependency set is meaningful only when explicitly declared.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Any
from collections.abc import Mapping

from .specification_contribution import (
    SpecificationBundle,
    verify_specification_bundle,
)


class SpecificationAnalysisError(ValueError):
    """Raised when a bundle cannot be analyzed safely."""


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()


def _valid_digest(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _required(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be non-empty")
    return value.strip()


@dataclass(frozen=True, slots=True)
class SpecificationFinding:
    finding_id: str
    severity: str
    code: str
    requirement_ids: tuple[str, ...]
    message: str


@dataclass(frozen=True, slots=True)
class SpecificationBaseline:
    """Verified read-only view of an SCC-approved project/dossier baseline."""

    project_id: str
    request_id: str
    route: str
    source_type: str
    source_status: str
    source_ref: str
    source_digest_sha256: str
    context_digest_sha256: str
    approval_ref: str
    approval_digest_sha256: str
    components: tuple[Mapping[str, Any], ...] = ()
    interfaces: tuple[Mapping[str, Any], ...] = ()
    tests: tuple[Mapping[str, Any], ...] = ()
    workstreams: tuple[Mapping[str, Any], ...] = ()

    CONTRACT = "scc.specification.baseline.v1"

    def __post_init__(self) -> None:
        for field in ("project_id", "request_id", "source_ref", "approval_ref"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        expected = {
            "A": ("PROJECT_PROFILE", "APPROVED"),
            "B": ("ROUTE_B_DOSSIER", "ACCEPTED"),
            "C": ("ROUTE_C_DOSSIER", "ACCEPTED"),
        }
        if self.route not in expected or (self.source_type, self.source_status) != expected[self.route]:
            raise ValueError("baseline source type/status does not match route")
        for field in ("source_digest_sha256", "context_digest_sha256", "approval_digest_sha256"):
            if not _valid_digest(getattr(self, field)):
                raise ValueError(f"{field} must be a SHA-256 digest")
        for field in ("components", "interfaces", "tests", "workstreams"):
            records = tuple(dict(item) for item in getattr(self, field))
            object.__setattr__(self, field, records)
        component_ids = [item.get("component_ref") for item in self.components]
        interface_ids = [item.get("interface_ref") for item in self.interfaces]
        test_ids = [item.get("test_ref") for item in self.tests]
        if len(component_ids) != len(set(component_ids)) or any(not item for item in component_ids):
            raise ValueError("baseline component refs must be present and unique")
        if len(interface_ids) != len(set(interface_ids)) or any(not item for item in interface_ids):
            raise ValueError("baseline interface refs must be present and unique")
        if len(test_ids) != len(set(test_ids)) or any(not item for item in test_ids):
            raise ValueError("baseline test refs must be present and unique")
        if self.route in {"B", "C"} and not self.components:
            raise ValueError("Route B/C baseline requires existing component records")
        known_components, known_interfaces = set(component_ids), set(interface_ids)
        for item in self.components:
            for field in ("version", "source_ref"):
                _required(item.get(field), f"component.{field}")
            if not _valid_digest(item.get("source_digest_sha256")):
                raise ValueError("component source digest must be SHA-256")
            for field in ("asset_refs", "dependency_refs", "interface_refs"):
                values = tuple(item.get(field, ()))
                if any(not isinstance(value, str) or not value.strip() for value in values):
                    raise ValueError(f"component.{field} contains an invalid reference")
                if len(values) != len(set(values)):
                    raise ValueError(f"component.{field} contains duplicates")
                item[field] = values
            if set(item["interface_refs"]) - known_interfaces:
                raise ValueError("baseline component references an unknown interface")
        for item in self.interfaces:
            _required(item.get("provider_component_ref"), "interface.provider_component_ref")
            _required(item.get("source_ref"), "interface.source_ref")
            if not _valid_digest(item.get("source_digest_sha256")):
                raise ValueError("interface source digest must be SHA-256")
            if item["provider_component_ref"] not in known_components:
                raise ValueError("interface provider is absent from baseline")
            consumers = tuple(item.get("consumer_component_refs", ()))
            if set(consumers) - known_components:
                raise ValueError("interface consumer is absent from baseline")
            item["consumer_component_refs"] = consumers
        for item in self.tests:
            _required(item.get("source_ref"), "test.source_ref")
            if not _valid_digest(item.get("source_digest_sha256")):
                raise ValueError("test source digest must be SHA-256")
            if set(item.get("component_refs", ())) - known_components:
                raise ValueError("baseline test references an unknown component")
            if set(item.get("interface_refs", ())) - known_interfaces:
                raise ValueError("baseline test references an unknown interface")
            item["status"] = str(item.get("status", "UNKNOWN")).upper()
            if item["status"] not in {"PASS", "FAIL", "NOT_RUN", "UNKNOWN"}:
                raise ValueError("baseline test status is invalid")
        if self.route == "C":
            if len(self.workstreams) != 3:
                raise ValueError("Route C baseline must preserve exactly NEW, EXISTING and SHARED workstreams")
            kinds = {str(item.get("kind", "")).upper() for item in self.workstreams}
            ids = [item.get("workstream_id") for item in self.workstreams]
            if kinds != {"NEW", "EXISTING", "SHARED"} or len(set(ids)) != 3 or any(not item for item in ids):
                raise ValueError("Route C baseline workstream identities are incomplete or duplicated")
            for item in self.workstreams:
                for field in ("owner", "scope"):
                    _required(item.get(field), f"workstream.{field}")
                kind = str(item["kind"]).upper()
                if kind in {"EXISTING", "SHARED"}:
                    _required(item.get("existing_asset_id"), f"workstream.{kind}.existing_asset_id")
                if kind == "SHARED":
                    _required(item.get("provider_owner"), "workstream.SHARED.provider_owner")
                    _required(item.get("consumer_owner"), "workstream.SHARED.consumer_owner")
        elif self.workstreams:
            raise ValueError("only Route C baseline may contain workstreams")

    def canonical_payload(self) -> dict[str, Any]:
        return {
            "contract": self.CONTRACT,
            "project_id": self.project_id,
            "request_id": self.request_id,
            "route": self.route,
            "source_type": self.source_type,
            "source_status": self.source_status,
            "source_ref": self.source_ref,
            "source_digest_sha256": self.source_digest_sha256,
            "context_digest_sha256": self.context_digest_sha256,
            "approval_ref": self.approval_ref,
            "approval_digest_sha256": self.approval_digest_sha256,
            "components": list(self.components),
            "interfaces": list(self.interfaces),
            "tests": list(self.tests),
            "workstreams": list(self.workstreams),
        }

    @property
    def digest_sha256(self) -> str:
        return _digest(self.canonical_payload())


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
    impact_status: str = "BLOCKED_BASELINE_MISSING"
    baseline_ref: str = ""
    baseline_digest_sha256: str = ""
    change_intent: str = "UNSPECIFIED"
    impact_items: tuple[Mapping[str, Any], ...] = ()
    compatibility_findings: tuple[Mapping[str, Any], ...] = ()
    regression_cases: tuple[Mapping[str, Any], ...] = ()
    impact_findings: tuple[SpecificationFinding, ...] = ()

    @property
    def can_converge(self) -> bool:
        return (
            self.status == "CONSISTENT"
            and self.impact_status == "READY_FOR_SCC_REVIEW"
            and not any(item.severity == "BLOCKER" for item in self.findings)
            and not any(item.severity == "BLOCKER" for item in self.impact_findings)
        )


def _normalized_statement(value: str) -> str:
    return re.sub(r"\s+", " ", value.casefold()).strip(" .;:")


def _finding(bundle_digest: str, severity: str, code: str,
             requirement_ids: tuple[str, ...], message: str) -> SpecificationFinding:
    identity = {
        "bundle_digest_sha256": bundle_digest,
        "severity": severity,
        "code": code,
        "requirement_ids": list(requirement_ids),
        "message": message,
    }
    finding_id = "SIMP-" + _digest(identity)[:16]
    return SpecificationFinding(finding_id, severity, code, requirement_ids, message)


def analyze_specification_bundle(
    bundle: SpecificationBundle,
    *,
    baseline: SpecificationBaseline | None = None,
    change_intent: str | None = None,
) -> SpecificationAnalysis:
    """Analyze structural consistency and compare TO-BE references with SCC AS-IS."""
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
            findings.append(_finding(
                bundle.digest_sha256, "REVIEW", "POSSIBLE_DUPLICATE_REQUIREMENT",
                tuple(sorted(ids)),
                "Distinct requirement IDs have identical normalized statements; independent review is required.",
            ))
    for contribution in bundle.contributions:
        ids = tuple(sorted(item.requirement_id for item in contribution.requirements))
        if contribution.assumptions:
            findings.append(_finding(
                bundle.digest_sha256, "REVIEW", "ASSUMPTIONS_REQUIRE_VALIDATION", ids,
                f"Contribution {contribution.contribution_id} declares {len(contribution.assumptions)} assumption(s).",
            ))
        if contribution.unknowns:
            findings.append(_finding(
                bundle.digest_sha256, "REVIEW", "UNRESOLVED_SPECIFICATION_UNKNOWNS", ids,
                f"Contribution {contribution.contribution_id} declares {len(contribution.unknowns)} unresolved unknown(s).",
            ))

    visiting: list[str] = []
    visited: set[str] = set()
    cycles: set[tuple[str, ...]] = set()

    def visit(requirement_id: str) -> None:
        if requirement_id in visiting:
            cycles.add(tuple(sorted(set(visiting[visiting.index(requirement_id):]))))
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
        findings.append(_finding(
            bundle.digest_sha256, "BLOCKER", "REQUIREMENT_DEPENDENCY_CYCLE", cycle,
            "Requirement dependency graph contains a cycle; convergence is blocked.",
        ))

    structural_status = "BLOCKED" if any(item.severity == "BLOCKER" for item in findings) else (
        "REVIEW_REQUIRED" if findings else "CONSISTENT"
    )

    intent = (change_intent or "").strip().upper()
    if not intent and bundle.route == "A":
        intent = "FEATURE"
    if not intent:
        intent = "UNSPECIFIED"

    impact_items: list[dict[str, Any]] = []
    compatibility: list[dict[str, Any]] = []
    regression_cases: list[dict[str, Any]] = []
    impact_findings: list[SpecificationFinding] = []
    baseline_ref = ""
    baseline_digest = ""
    impact_status = "BLOCKED_BASELINE_MISSING"

    def impact_blocker(code: str, message: str, req_id: str = "") -> None:
        impact_findings.append(_finding(
            bundle.digest_sha256, "BLOCKER", code, (req_id,) if req_id else (), message,
        ))

    if baseline is None:
        impact_blocker(
            "BASELINE_MISSING",
            "SCC-authorized, request-scoped AS-IS baseline is required; no impact or compatibility claim is permitted.",
        )
    elif not isinstance(baseline, SpecificationBaseline):
        impact_status = "BLOCKED_BASELINE_INVALID"
        impact_blocker("BASELINE_INVALID", "Baseline must use scc.specification.baseline.v1.")
    elif (
        baseline.project_id != bundle.project_id
        or baseline.request_id != bundle.request_id
        or baseline.route != bundle.route
    ):
        impact_status = "BLOCKED_BASELINE_INVALID"
        impact_blocker(
            "BASELINE_SCOPE_MISMATCH",
            "Baseline project, request and route must exactly match the specification bundle.",
        )
    elif intent not in {"FEATURE", "BUGFIX", "REFACTOR", "HOTFIX", "DEPRECATE"}:
        impact_status = "BLOCKED"
        impact_blocker(
            "CHANGE_INTENT_UNSPECIFIED",
            "An explicit SCC-authorized change intent is required; the analyzer will not infer one.",
        )
    else:
        baseline_ref = baseline.source_ref
        baseline_digest = baseline.digest_sha256
        components = {item["component_ref"]: item for item in baseline.components}
        assets = {asset: item for item in baseline.components for asset in item.get("asset_refs", ())}
        asset_components = {asset: item["component_ref"] for asset, item in assets.items()}
        interfaces = {item["interface_ref"]: item for item in baseline.interfaces}
        workstreams = {item["workstream_id"]: item for item in baseline.workstreams}
        declared_target_components = {
            ref for item in bundle.contributions for requirement in item.requirements
            for ref in requirement.component_refs
        }
        kinds = {item.workstream_kind for item in bundle.contributions if item.workstream_kind}
        if bundle.route == "C" and kinds != {"NEW", "EXISTING", "SHARED"}:
            impact_blocker(
                "ROUTE_C_WORKSTREAM_PARTITION_INCOMPLETE",
                "Route C specification must preserve NEW, EXISTING and SHARED as distinct workstreams.",
            )

        unknown_compatibility = False
        for contribution in bundle.contributions:
            existing_asset_component = None
            if bundle.route == "B":
                existing_asset_component = asset_components.get(contribution.existing_asset_id)
                if existing_asset_component is None:
                    impact_blocker(
                        "EXISTING_ASSET_NOT_IN_BASELINE",
                        "Route B existing_asset_id does not resolve to one SCC-baselined component.",
                    )
            if bundle.route == "C":
                workstream = workstreams.get(contribution.workstream_id)
                if (
                    workstream is None
                    or str(workstream.get("kind", "")).upper() != contribution.workstream_kind
                ):
                    impact_blocker(
                        "WORKSTREAM_BASELINE_MISMATCH",
                        "Contribution workstream identity does not match the approved Route C baseline.",
                    )
                elif contribution.workstream_kind in {"EXISTING", "SHARED"}:
                    if contribution.existing_asset_id != workstream.get("existing_asset_id"):
                        impact_blocker(
                            "WORKSTREAM_ASSET_MISMATCH",
                            "Existing/shared asset differs from the approved Route C baseline.",
                        )
                    else:
                        existing_asset_component = asset_components.get(contribution.existing_asset_id)
                        if existing_asset_component is None:
                            impact_blocker(
                                "WORKSTREAM_ASSET_NOT_IN_BASELINE",
                                "Existing/shared workstream asset does not resolve to one baseline component.",
                            )

            for requirement in contribution.requirements:
                requirement_components = set(requirement.component_refs)
                if existing_asset_component:
                    requirement_components.add(existing_asset_component)
                existing_components_for_requirement: set[str] = set()
                interface_refs = set(getattr(requirement, "interface_refs", ()))

                for component_ref in sorted(requirement_components):
                    component = components.get(component_ref)
                    is_new = bundle.route == "A" or (
                        bundle.route == "C" and contribution.workstream_kind == "NEW"
                    )
                    if component is None and not is_new:
                        impact_blocker(
                            "COMPONENT_NOT_IN_BASELINE",
                            f"Component {component_ref} is absent from the approved AS-IS baseline.",
                            requirement.requirement_id,
                        )
                        continue

                    baseline_dependencies = set(component.get("dependency_refs", ())) if component else set()
                    target_dependencies = set(getattr(requirement, "component_dependency_refs", ()))
                    dependency_set_declared = bool(
                        getattr(requirement, "component_dependency_set_declared", False)
                        or target_dependencies
                    )
                    if dependency_set_declared:
                        unresolved_dependencies = target_dependencies - (set(components) | declared_target_components)
                        if unresolved_dependencies:
                            impact_blocker(
                                "TARGET_DEPENDENCY_NOT_DECLARED",
                                f"TO-BE dependencies for {component_ref} reference components absent from the baseline and target bundle: {sorted(unresolved_dependencies)}.",
                                requirement.requirement_id,
                            )

                    if component is not None:
                        existing_components_for_requirement.add(component_ref)
                        interface_refs.update(component.get("interface_refs", ()))
                    impact_items.append({
                        "requirement_id": requirement.requirement_id,
                        "component_ref": component_ref,
                        "impact_type": "MODIFY" if component else "ADD",
                        "workstream_id": contribution.workstream_id,
                        "workstream_kind": contribution.workstream_kind,
                        "baseline_source_ref": component.get("source_ref", "") if component else "",
                        "baseline_source_digest_sha256": component.get("source_digest_sha256", "") if component else "",
                        "as_is": None if component is None else {
                            "version": component["version"],
                            "dependency_refs": sorted(baseline_dependencies),
                            "interface_refs": sorted(component.get("interface_refs", ())),
                        },
                        "to_be": {
                            "component_dependency_refs": sorted(target_dependencies) if dependency_set_declared else None,
                            "interface_refs": sorted(requirement.interface_refs),
                            "migration_steps": list(requirement.migration_steps),
                            "rollback_steps": list(requirement.rollback_steps),
                        },
                        "evidence_refs": list(requirement.source_refs),
                    })

                    if component is not None:
                        if dependency_set_declared:
                            added_dependencies = target_dependencies - baseline_dependencies
                            removed_dependencies = baseline_dependencies - target_dependencies
                            impact_items.append({
                                "requirement_id": requirement.requirement_id,
                                "component_ref": component_ref,
                                "impact_type": "DEPENDENCY_DELTA",
                                "added_dependencies": sorted(added_dependencies),
                                "removed_dependencies": sorted(removed_dependencies),
                            })
                            if removed_dependencies and not requirement.migration_steps:
                                impact_blocker(
                                    "DEPENDENCY_REMOVAL_MIGRATION_MISSING",
                                    f"Removing dependencies from {component_ref} requires explicit migration steps.",
                                    requirement.requirement_id,
                                )
                        elif baseline_dependencies:
                            impact_findings.append(_finding(
                                bundle.digest_sha256, "REVIEW", "DEPENDENCY_TARGET_UNSPECIFIED",
                                (requirement.requirement_id,),
                                f"TO-BE component dependencies are not declared for {component_ref}; AS-IS dependencies cannot be assumed unchanged.",
                            ))

                for interface_ref in sorted(interface_refs):
                    interface = interfaces.get(interface_ref)
                    if interface is None:
                        is_new_interface = bundle.route == "A" or (
                            bundle.route == "C" and contribution.workstream_kind == "NEW"
                        )
                        if is_new_interface:
                            impact_items.append({
                                "requirement_id": requirement.requirement_id,
                                "interface_ref": interface_ref,
                                "impact_type": "ADD_INTERFACE",
                                "evidence_refs": list(requirement.source_refs),
                            })
                            continue
                        impact_blocker(
                            "INTERFACE_NOT_IN_BASELINE",
                            f"Interface {interface_ref} is absent from the approved AS-IS baseline.",
                            requirement.requirement_id,
                        )
                        continue
                    unknown_compatibility = True
                    compatibility.append({
                        "requirement_id": requirement.requirement_id,
                        "interface_ref": interface_ref,
                        "provider_component_ref": interface["provider_component_ref"],
                        "consumer_component_refs": list(interface.get("consumer_component_refs", ())),
                        "status": "UNKNOWN",
                        "reason": "The contribution supplies no target interface contract; backward compatibility is not claimed.",
                        "baseline_source_ref": interface["source_ref"],
                        "baseline_source_digest_sha256": interface["source_digest_sha256"],
                    })

                for dependency in requirement.depends_on:
                    impact_items.append({
                        "requirement_id": requirement.requirement_id,
                        "impact_type": "REQUIREMENT_DEPENDENCY",
                        "depends_on_requirement_id": dependency,
                    })

                existing_interface_refs = interface_refs & set(interfaces)
                required_regression_targets = existing_components_for_requirement | existing_interface_refs
                matching_tests = [
                    item for item in baseline.tests
                    if (
                        set(item.get("component_refs", ())) & existing_components_for_requirement
                        or set(item.get("interface_refs", ())) & existing_interface_refs
                    )
                ]
                covered_regression_targets: set[str] = set()
                for test in matching_tests:
                    regression_cases.append({
                        "requirement_id": requirement.requirement_id,
                        "test_ref": test["test_ref"],
                        "status": test.get("status", "UNKNOWN"),
                        "component_refs": list(test.get("component_refs", ())),
                        "interface_refs": list(test.get("interface_refs", ())),
                        "source_ref": test["source_ref"],
                        "source_digest_sha256": test["source_digest_sha256"],
                    })
                    if test.get("status", "UNKNOWN") != "PASS":
                        impact_blocker(
                            "REGRESSION_BASELINE_NOT_PASSING",
                            f"Baseline regression test {test['test_ref']} is not PASS.",
                            requirement.requirement_id,
                        )
                        continue
                    covered_regression_targets.update(
                        set(test.get("component_refs", ())) & existing_components_for_requirement
                    )
                    covered_regression_targets.update(
                        set(test.get("interface_refs", ())) & existing_interface_refs
                    )

                missing_regression_targets = required_regression_targets - covered_regression_targets
                if required_regression_targets and not matching_tests:
                    impact_blocker(
                        "REGRESSION_COVERAGE_MISSING",
                        "Every changed existing component or interface requires passing baseline regression evidence.",
                        requirement.requirement_id,
                    )
                elif missing_regression_targets:
                    impact_blocker(
                        "REGRESSION_COVERAGE_INCOMPLETE",
                        f"Baseline regression evidence does not cover every affected component/interface: {sorted(missing_regression_targets)}.",
                        requirement.requirement_id,
                    )
                if intent == "HOTFIX" and existing_components_for_requirement and not requirement.rollback_steps:
                    impact_blocker(
                        "HOTFIX_ROLLBACK_MISSING",
                        "HOTFIX requires explicit rollback steps for affected existing components.",
                        requirement.requirement_id,
                    )
                if intent == "DEPRECATE" and existing_interface_refs and not requirement.migration_steps:
                    impact_blocker(
                        "DEPRECATION_MIGRATION_MISSING",
                        "DEPRECATE requires explicit migration steps for affected interfaces.",
                        requirement.requirement_id,
                    )
                if intent == "REFACTOR" and existing_interface_refs:
                    impact_blocker(
                        "REFACTOR_COMPATIBILITY_UNPROVEN",
                        "REFACTOR cannot converge without verified target interface contracts.",
                        requirement.requirement_id,
                    )

        if any(item.severity == "BLOCKER" for item in impact_findings):
            impact_status = "BLOCKED"
        elif unknown_compatibility or any(item.severity == "REVIEW" for item in impact_findings):
            impact_status = "REVIEW_REQUIRED"
        else:
            impact_status = "READY_FOR_SCC_REVIEW"

    body = {
        "contract": "scc.specification.analysis.v1",
        "project_id": bundle.project_id,
        "request_id": bundle.request_id,
        "route": bundle.route,
        "bundle_digest_sha256": bundle.digest_sha256,
        "status": structural_status,
        "findings": [asdict(item) for item in findings],
        "impact_status": impact_status,
        "baseline_ref": baseline_ref,
        "baseline_digest_sha256": baseline_digest,
        "change_intent": intent,
        "impact_items": impact_items,
        "compatibility_findings": compatibility,
        "regression_cases": regression_cases,
        "impact_findings": [asdict(item) for item in impact_findings],
    }
    return SpecificationAnalysis(
        contract=body["contract"],
        project_id=bundle.project_id,
        request_id=bundle.request_id,
        route=bundle.route,
        bundle_digest_sha256=bundle.digest_sha256,
        status=structural_status,
        findings=tuple(findings),
        digest_sha256=_digest(body),
        impact_status=impact_status,
        baseline_ref=baseline_ref,
        baseline_digest_sha256=baseline_digest,
        change_intent=intent,
        impact_items=tuple(impact_items),
        compatibility_findings=tuple(compatibility),
        regression_cases=tuple(regression_cases),
        impact_findings=tuple(impact_findings),
    )


__all__ = [
    "SpecificationAnalysis",
    "SpecificationAnalysisError",
    "SpecificationBaseline",
    "SpecificationFinding",
    "analyze_specification_bundle",
]
