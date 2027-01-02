"""Deterministic impact assessment over an explicitly versioned project baseline.

This is a pure analysis capability. It consumes asset/dependency/change facts,
does not mutate Route B/C dossiers, does not verify evidence bytes, and never
authorizes execution or external effects.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any
from collections.abc import Mapping


class ImpactAssessmentError(ValueError):
    """Invalid baseline, dependency graph, or proposed change set."""


_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_CRITICALITY = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}


@dataclass(frozen=True)
class ImpactAsset:
    asset_id: str
    asset_type: str
    version: str
    criticality: str
    depends_on: tuple[str, ...] = ()
    owner_ref: str = ""
    evidence_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class ImpactChange:
    change_id: str
    description: str
    target_asset_ids: tuple[str, ...]
    change_type: str
    evidence_refs: tuple[str, ...] = ()
    external_effect: bool = False


@dataclass(frozen=True)
class ImpactAssessmentInput:
    project_id: str
    request_id: str
    baseline_version: str
    baseline_digest_sha256: str
    assets: tuple[ImpactAsset, ...]
    changes: tuple[ImpactChange, ...]
    snapshot_id: str = ""
    snapshot_digest_sha256: str = ""


@dataclass(frozen=True)
class ImpactAssessment:
    contract: str
    contract_version: str
    project_id: str
    request_id: str
    baseline_version: str
    baseline_digest_sha256: str
    snapshot_id: str
    snapshot_digest_sha256: str
    direct_asset_ids: tuple[str, ...]
    impacted_asset_ids: tuple[str, ...]
    change_impacts: tuple[dict[str, Any], ...]
    dependency_edges: tuple[tuple[str, str], ...]
    evidence_refs: tuple[str, ...]
    evidence_status: str
    risk_level: str
    risk_flags: tuple[str, ...]
    human_review_required: bool
    execution_authorized: bool
    funding_authorized: bool
    external_actions_authorized: bool
    digest_sha256: str


def _required(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 2048:
        raise ImpactAssessmentError(f"{field} must be a non-empty bounded string")
    return value.strip()


def _unique_strings(values: Any, field: str, *, required: bool = False) -> tuple[str, ...]:
    if not isinstance(values, (tuple, list)) or isinstance(values, (str, bytes)):
        raise ImpactAssessmentError(f"{field} must be a sequence of strings")
    result = tuple(_required(item, f"{field}[]") for item in values)
    if len(result) != len(set(result)):
        raise ImpactAssessmentError(f"{field} contains duplicates")
    if required and not result:
        raise ImpactAssessmentError(f"{field} cannot be empty")
    return result


def _canonical_digest(payload: Mapping[str, Any]) -> str:
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _asset_closure(
    asset_ids: set[str], dependencies: Mapping[str, tuple[str, ...]], roots: set[str]
) -> set[str]:
    reverse: dict[str, set[str]] = {asset_id: set() for asset_id in asset_ids}
    for asset_id, required_assets in dependencies.items():
        for dependency in required_assets:
            reverse[dependency].add(asset_id)
    impacted = set(roots)
    pending = list(roots)
    while pending:
        current = pending.pop()
        for dependent in reverse[current]:
            if dependent not in impacted:
                impacted.add(dependent)
                pending.append(dependent)
    return impacted


def _validate_acyclic(dependencies: Mapping[str, tuple[str, ...]]) -> None:
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(asset_id: str) -> None:
        if asset_id in visiting:
            raise ImpactAssessmentError("baseline dependency graph contains a cycle")
        if asset_id in visited:
            return
        visiting.add(asset_id)
        for dependency in dependencies[asset_id]:
            visit(dependency)
        visiting.remove(asset_id)
        visited.add(asset_id)

    for asset_id in dependencies:
        visit(asset_id)


def build_impact_assessment(data: ImpactAssessmentInput) -> ImpactAssessment:
    """Build a stable impact report; evidence references remain unverified."""
    if not isinstance(data, ImpactAssessmentInput):
        raise TypeError("data must be ImpactAssessmentInput")
    project_id = _required(data.project_id, "project_id")
    request_id = _required(data.request_id, "request_id")
    baseline_version = _required(data.baseline_version, "baseline_version")
    baseline_digest = _required(data.baseline_digest_sha256, "baseline_digest_sha256")
    if not _SHA256.fullmatch(baseline_digest):
        raise ImpactAssessmentError("baseline_digest_sha256 must be lowercase SHA-256")
    if data.snapshot_id:
        _required(data.snapshot_id, "snapshot_id")
        if not _SHA256.fullmatch(data.snapshot_digest_sha256):
            raise ImpactAssessmentError("snapshot digest must be lowercase SHA-256 when snapshot_id is supplied")
    elif data.snapshot_digest_sha256:
        raise ImpactAssessmentError("snapshot digest cannot be supplied without snapshot_id")
    if not isinstance(data.assets, (tuple, list)) or not data.assets:
        raise ImpactAssessmentError("assets must be a non-empty sequence")
    if not isinstance(data.changes, (tuple, list)) or not data.changes:
        raise ImpactAssessmentError("changes must be a non-empty sequence")

    normalized_assets: dict[str, ImpactAsset] = {}
    dependencies: dict[str, tuple[str, ...]] = {}
    for asset in data.assets:
        if not isinstance(asset, ImpactAsset):
            raise ImpactAssessmentError("assets must contain ImpactAsset records")
        asset_id = _required(asset.asset_id, "asset_id")
        if asset_id in normalized_assets:
            raise ImpactAssessmentError("asset IDs must be unique")
        criticality = _required(asset.criticality, f"{asset_id}.criticality").upper()
        if criticality not in _CRITICALITY:
            raise ImpactAssessmentError(f"{asset_id}.criticality is invalid")
        deps = _unique_strings(asset.depends_on, f"{asset_id}.depends_on")
        normalized_assets[asset_id] = asset
        dependencies[asset_id] = deps
    known_assets = set(normalized_assets)
    for asset_id, deps in dependencies.items():
        if set(deps) - known_assets:
            raise ImpactAssessmentError(f"{asset_id} references unknown dependencies")
    _validate_acyclic(dependencies)

    change_ids: set[str] = set()
    direct_assets: set[str] = set()
    normalized_changes: list[tuple[ImpactChange, tuple[str, ...], tuple[str, ...]]] = []
    for change in data.changes:
        if not isinstance(change, ImpactChange):
            raise ImpactAssessmentError("changes must contain ImpactChange records")
        change_id = _required(change.change_id, "change_id")
        if change_id in change_ids:
            raise ImpactAssessmentError("change IDs must be unique")
        change_ids.add(change_id)
        targets = _unique_strings(change.target_asset_ids, f"{change_id}.target_asset_ids", required=True)
        if set(targets) - known_assets:
            raise ImpactAssessmentError(f"{change_id} targets assets absent from the baseline")
        evidence = _unique_strings(change.evidence_refs, f"{change_id}.evidence_refs")
        direct_assets.update(targets)
        normalized_changes.append((change, targets, evidence))

    impacted = _asset_closure(known_assets, dependencies, direct_assets)
    change_impacts: list[dict[str, Any]] = []
    all_evidence: set[str] = set()
    risk_flags: set[str] = set()
    max_criticality = 0
    for asset_id in impacted:
        asset = normalized_assets[asset_id]
        max_criticality = max(max_criticality, _CRITICALITY[asset.criticality.upper()])
        all_evidence.update(_unique_strings(asset.evidence_refs, f"{asset_id}.evidence_refs"))
    for change, targets, evidence in normalized_changes:
        closure = _asset_closure(known_assets, dependencies, set(targets))
        change_impacts.append({
            "change_id": change.change_id,
            "target_asset_ids": list(targets),
            "impacted_asset_ids": sorted(closure),
            "change_type": _required(change.change_type, f"{change.change_id}.change_type"),
            "external_effect": bool(change.external_effect),
            "evidence_refs": list(evidence),
        })
        all_evidence.update(evidence)
        if change.external_effect:
            risk_flags.add("EXTERNAL_EFFECT_PROPOSED")
    if max_criticality >= _CRITICALITY["HIGH"]:
        risk_flags.add("HIGH_OR_CRITICAL_ASSET_IN_SCOPE")
    if len(impacted) > len(direct_assets):
        risk_flags.add("TRANSITIVE_DEPENDENCY_IMPACT")
    risk_level = ("CRITICAL" if max_criticality == 3 else
                  "HIGH" if max_criticality == 2 else
                  "MEDIUM" if max_criticality == 1 else "LOW")
    if "EXTERNAL_EFFECT_PROPOSED" in risk_flags and _CRITICALITY[risk_level] < _CRITICALITY["HIGH"]:
        risk_level = "HIGH"

    body = {
        "contract": "scc.impact_assessment",
        "contract_version": "1.0",
        "project_id": project_id,
        "request_id": request_id,
        "baseline_version": baseline_version,
        "baseline_digest_sha256": baseline_digest,
        "snapshot_id": data.snapshot_id.strip(),
        "snapshot_digest_sha256": data.snapshot_digest_sha256.strip(),
        "direct_asset_ids": tuple(sorted(direct_assets)),
        "impacted_asset_ids": tuple(sorted(impacted)),
        "change_impacts": tuple(sorted(change_impacts, key=lambda item: item["change_id"])),
        "dependency_edges": sorted((asset_id, dependency)
                                   for asset_id, deps in dependencies.items()
                                   for dependency in deps),
        "evidence_refs": tuple(sorted(all_evidence)),
        "evidence_status": "REFERENCED_NOT_VERIFIED",
        "risk_level": risk_level,
        "risk_flags": tuple(sorted(risk_flags)),
        "human_review_required": True,
        "execution_authorized": False,
        "funding_authorized": False,
        "external_actions_authorized": False,
    }
    return ImpactAssessment(**body, digest_sha256=_canonical_digest(body))


def verify_impact_assessment(assessment: ImpactAssessment) -> bool:
    """Verify report structure and digest; this does not verify referenced evidence."""
    if not isinstance(assessment, ImpactAssessment):
        return False
    body = {
        key: value for key, value in assessment.__dict__.items()
        if key != "digest_sha256"
    }
    try:
        return _SHA256.fullmatch(assessment.digest_sha256) is not None and (
            _canonical_digest(body) == assessment.digest_sha256
        )
    except (TypeError, ValueError):
        return False
