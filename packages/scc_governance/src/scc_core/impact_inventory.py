"""Validated P3 asset inventory embedded in SCC's approved project baseline.

The inventory is content-addressed by the enclosing BaselineRevision digest.
This module creates no independent persistence or approval mechanism.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from .errors import ValidationError
from .project_director import BaselineRevision, ProjectDirectorStore

IMPACT_INVENTORY_CONTRACT = "scc.project.impact_inventory"
IMPACT_INVENTORY_VERSION = 1
_ALLOWED_CRITICALITY = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}


@dataclass(frozen=True, slots=True)
class ApprovedImpactInventory:
    """Inventory extracted from one exact, SCC-approved baseline revision."""

    project_id: str
    baseline_id: str
    baseline_revision: int
    baseline_digest_sha256: str
    approval_ref: str
    approved_by: str
    approved_at: str
    assets: tuple[dict[str, Any], ...]


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"impact inventory {field} must be non-empty text")
    return value.strip()


def _string_refs(value: Any, field: str) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)) or isinstance(value, (str, bytes, bytearray)):
        raise ValidationError(f"impact inventory {field} must be an array")
    refs = tuple(_required_text(item, f"{field}[]") for item in value)
    if len(refs) != len(set(refs)):
        raise ValidationError(f"impact inventory {field} contains duplicates")
    return refs


def validate_impact_inventory(value: Any) -> tuple[dict[str, Any], ...]:
    """Validate an explicit inventory without inferring assets or relationships."""
    if not isinstance(value, Mapping):
        raise ValidationError("approved baseline impact_inventory must be an object")
    if value.get("contract") != IMPACT_INVENTORY_CONTRACT:
        raise ValidationError("impact inventory contract is missing or unsupported")
    if type(value.get("version")) is not int or value["version"] != IMPACT_INVENTORY_VERSION:
        raise ValidationError("impact inventory version is unsupported")
    raw_assets = value.get("assets")
    if not isinstance(raw_assets, (list, tuple)) or not raw_assets:
        raise ValidationError("impact inventory requires a non-empty assets array")

    normalized: list[dict[str, Any]] = []
    identifiers: set[str] = set()
    for index, raw in enumerate(raw_assets):
        field = f"assets[{index}]"
        if not isinstance(raw, Mapping):
            raise ValidationError(f"{field} must be an object")
        asset_id = _required_text(raw.get("asset_id"), f"{field}.asset_id")
        if asset_id in identifiers:
            raise ValidationError("impact inventory asset IDs must be unique")
        identifiers.add(asset_id)
        asset_type = _required_text(raw.get("asset_type"), f"{field}.asset_type")
        asset_version = _required_text(raw.get("version"), f"{field}.version")
        criticality = _required_text(raw.get("criticality"), f"{field}.criticality").upper()
        if criticality not in _ALLOWED_CRITICALITY:
            raise ValidationError(f"{field}.criticality is unsupported")
        owner_ref = _required_text(raw.get("owner_ref"), f"{field}.owner_ref")
        dependencies = _string_refs(raw.get("dependency_asset_ids", []), f"{field}.dependency_asset_ids")
        evidence_refs = _string_refs(raw.get("evidence_refs", []), f"{field}.evidence_refs")
        if asset_id in dependencies:
            raise ValidationError(f"{field} cannot depend on itself")
        normalized.append({
            "asset_id": asset_id,
            "asset_type": asset_type,
            "version": asset_version,
            "criticality": criticality,
            "dependency_asset_ids": dependencies,
            "owner_ref": owner_ref,
            "evidence_refs": evidence_refs,
        })

    for asset in normalized:
        unknown = set(asset["dependency_asset_ids"]) - identifiers
        if unknown:
            raise ValidationError(
                f"impact inventory asset {asset['asset_id']} references unknown dependencies: {sorted(unknown)}"
            )
    return tuple(normalized)


def get_approved_impact_inventory(
    director: ProjectDirectorStore, *, project_id: str, baseline_id: str,
) -> ApprovedImpactInventory:
    """Resolve P3 inventory only from an approved, digest-verified SCC baseline."""
    if not isinstance(director, ProjectDirectorStore):
        raise TypeError("director must be ProjectDirectorStore")
    baseline: BaselineRevision = director.get_approved_baseline(
        project_id=project_id, baseline_id=baseline_id,
    )
    inventory = validate_impact_inventory(baseline.content.get("impact_inventory"))
    if not baseline.approval_ref or not baseline.approved_by or not baseline.approved_at:
        raise ValidationError("approved baseline is missing its approval lineage")
    return ApprovedImpactInventory(
        project_id=baseline.project_id,
        baseline_id=baseline.baseline_id,
        baseline_revision=baseline.revision,
        baseline_digest_sha256=baseline.content_digest,
        approval_ref=baseline.approval_ref,
        approved_by=baseline.approved_by,
        approved_at=baseline.approved_at,
        assets=inventory,
    )


__all__ = [
    "ApprovedImpactInventory",
    "IMPACT_INVENTORY_CONTRACT",
    "IMPACT_INVENTORY_VERSION",
    "get_approved_impact_inventory",
    "validate_impact_inventory",
]
