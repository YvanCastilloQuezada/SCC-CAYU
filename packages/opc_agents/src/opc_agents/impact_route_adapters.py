"""Fail-closed adapters from governed Route B/C dossiers to P3 impact input.

The adapter never infers baseline assets or dependency edges from prose/workstreams.
The caller must supply an explicit, versioned baseline asset inventory.
"""
from __future__ import annotations

from typing import Any
from collections.abc import Iterable

from scc_core.errors import SCCError
from scc_core.project_context_snapshot import verify_snapshot_digest

from .impact_analysis import (
    ImpactAsset, ImpactChange, ImpactAssessmentInput, ImpactAssessmentError,
)
from .route_b import RouteBDossier, RouteBReview, verify_route_b_dossier, verify_route_b_review
from .route_c import RouteCStageDossier, RouteCStageReview, verify_route_c_dossier, verify_route_c_review


def _baseline(
    *, project_id: str, request_id: str, baseline_version: str,
    baseline_digest_sha256: str, assets: Iterable[ImpactAsset],
) -> tuple[ImpactAsset, ...]:
    if not isinstance(assets, (tuple, list)) or not assets:
        raise ImpactAssessmentError("an explicit non-empty baseline asset inventory is required")
    normalized = tuple(assets)
    if any(not isinstance(item, ImpactAsset) for item in normalized):
        raise ImpactAssessmentError("baseline inventory must contain ImpactAsset records")
    if len({item.asset_id for item in normalized}) != len(normalized):
        raise ImpactAssessmentError("baseline asset IDs must be unique")
    if not isinstance(baseline_version, str) or not baseline_version.strip():
        raise ImpactAssessmentError("baseline_version is required")
    if not isinstance(baseline_digest_sha256, str) or len(baseline_digest_sha256) != 64:
        raise ImpactAssessmentError("baseline digest must be lowercase SHA-256")
    if any(ch not in "0123456789abcdef" for ch in baseline_digest_sha256):
        raise ImpactAssessmentError("baseline digest must be lowercase SHA-256")
    return normalized


def _snapshot_binding(
    *, project_id: str, request_id: str, snapshot: dict[str, Any] | None,
) -> tuple[str, str]:
    if snapshot is None:
        return "", ""
    if not isinstance(snapshot, dict) or not verify_snapshot_digest(snapshot):
        raise ImpactAssessmentError("Project Context Snapshot digest is invalid")
    project = snapshot.get("project")
    request = snapshot.get("request")
    if not isinstance(project, dict) or not isinstance(request, dict):
        raise ImpactAssessmentError("Project Context Snapshot scope is invalid")
    if project.get("project_id") != project_id or request.get("project_id") != project_id:
        raise ImpactAssessmentError("Snapshot project does not match the dossier")
    if request.get("request_id") != request_id:
        raise ImpactAssessmentError("Snapshot request does not match the dossier")
    digest = snapshot.get("snapshot_digest")
    if not isinstance(digest, str) or not digest.startswith("sha256:"):
        raise ImpactAssessmentError("Snapshot digest format is invalid")
    raw_digest = digest.removeprefix("sha256:")
    if len(raw_digest) != 64 or any(ch not in "0123456789abcdef" for ch in raw_digest):
        raise ImpactAssessmentError("Snapshot digest format is invalid")
    return snapshot["snapshot_id"], raw_digest


def impact_input_from_route_b(
    dossier: RouteBDossier, review: RouteBReview, *,
    baseline_version: str, baseline_digest_sha256: str,
    baseline_assets: Iterable[ImpactAsset],
    snapshot: dict[str, Any] | None = None,
) -> ImpactAssessmentInput:
    """Map only an exact, SCC-accepted B5 change dossier."""
    if not verify_route_b_dossier(dossier) or dossier.stage != 5:
        raise ImpactAssessmentError("a valid Route B stage 5 dossier is required")
    if not verify_route_b_review(review, dossier) or review.decision != "ACCEPTED":
        raise ImpactAssessmentError("an exact SCC ACCEPTED review of the B5 dossier is required")
    assets = _baseline(
        project_id=dossier.project_id, request_id=dossier.request_id,
        baseline_version=baseline_version, baseline_digest_sha256=baseline_digest_sha256,
        assets=baseline_assets,
    )
    known = {item.asset_id for item in assets}
    changes: list[ImpactChange] = []
    for item in dossier.changes:
        targets = tuple(item["affected_assets"])
        missing = set(targets) - known
        if missing:
            raise ImpactAssessmentError(
                f"Route B change {item['change_id']} targets assets absent from the supplied baseline: {sorted(missing)}"
            )
        changes.append(ImpactChange(
            change_id=item["change_id"], description=item["description"],
            target_asset_ids=targets, change_type="ROUTE_B_CHANGE",
            evidence_refs=tuple(item["test_evidence_refs"]),
            external_effect=item["external_effect"],
        ))
    snapshot_id, snapshot_digest = _snapshot_binding(
        project_id=dossier.project_id, request_id=dossier.request_id, snapshot=snapshot,
    )
    return ImpactAssessmentInput(
        project_id=dossier.project_id, request_id=dossier.request_id,
        baseline_version=baseline_version, baseline_digest_sha256=baseline_digest_sha256,
        assets=assets, changes=tuple(changes),
        snapshot_id=snapshot_id, snapshot_digest_sha256=snapshot_digest,
    )


def impact_input_from_route_c(
    dossier: RouteCStageDossier, review: RouteCStageReview, *,
    baseline_version: str, baseline_digest_sha256: str,
    baseline_assets: Iterable[ImpactAsset],
    snapshot: dict[str, Any] | None = None,
) -> ImpactAssessmentInput:
    """Map existing/shared asset references only; workstream edges are not asset edges."""
    if not verify_route_c_dossier(dossier):
        raise ImpactAssessmentError("a valid Route C dossier is required")
    if not verify_route_c_review(review, dossier) or review.decision != "ACCEPTED":
        raise ImpactAssessmentError("an exact SCC ACCEPTED review of the Route C dossier is required")
    assets = _baseline(
        project_id=dossier.project_id, request_id=dossier.request_id,
        baseline_version=baseline_version, baseline_digest_sha256=baseline_digest_sha256,
        assets=baseline_assets,
    )
    known = {item.asset_id for item in assets}
    changes: list[ImpactChange] = []
    for workstream in dossier.workstreams:
        if workstream["kind"] == "NEW":
            continue
        asset_id = workstream.get("existing_asset_id")
        if not isinstance(asset_id, str) or not asset_id.strip():
            raise ImpactAssessmentError(
                f"Route C workstream {workstream['workstream_id']} has no existing asset identity"
            )
        if asset_id not in known:
            raise ImpactAssessmentError(
                f"Route C workstream {workstream['workstream_id']} references an asset absent from the supplied baseline: {asset_id}"
            )
        changes.append(ImpactChange(
            change_id=f"route-c:{workstream['workstream_id']}",
            description=f"Route C {workstream['kind']} workstream: {workstream['scope']}",
            target_asset_ids=(asset_id,), change_type=f"ROUTE_C_{workstream['kind']}",
            evidence_refs=tuple(sorted({
                ref for refs in dossier.evidence_refs.values() for ref in refs
            })),
            external_effect=False,
        ))
    if not changes:
        raise ImpactAssessmentError("Route C dossier contains no existing/shared assets to assess")
    snapshot_id, snapshot_digest = _snapshot_binding(
        project_id=dossier.project_id, request_id=dossier.request_id, snapshot=snapshot,
    )
    return ImpactAssessmentInput(
        project_id=dossier.project_id, request_id=dossier.request_id,
        baseline_version=baseline_version, baseline_digest_sha256=baseline_digest_sha256,
        assets=assets, changes=tuple(changes),
        snapshot_id=snapshot_id, snapshot_digest_sha256=snapshot_digest,
    )

def _approved_baseline_input(
    *, director: Any, project_id: str, baseline_id: str,
    request_id: str, snapshot: dict[str, Any] | None,
) -> tuple[str, str, tuple[ImpactAsset, ...]]:
    """Resolve asset facts from SCC's approved baseline, never caller inventory."""
    from scc_core.impact_inventory import get_approved_impact_inventory
    from scc_core.project_director import ProjectDirectorStore

    if not isinstance(director, ProjectDirectorStore):
        raise ImpactAssessmentError("an SCC ProjectDirectorStore is required")
    try:
        approved = get_approved_impact_inventory(
            director, project_id=project_id, baseline_id=baseline_id,
        )
    except (SCCError, ValueError, TypeError) as exc:
        raise ImpactAssessmentError(f"SCC approved impact baseline is invalid: {exc}") from None

    assets = tuple(ImpactAsset(
        asset_id=item["asset_id"],
        asset_type=item["asset_type"],
        version=item["version"],
        criticality=item["criticality"],
        depends_on=tuple(item["dependency_asset_ids"]),
        owner_ref=item["owner_ref"],
        evidence_refs=tuple(item["evidence_refs"]),
    ) for item in approved.assets)

    if snapshot is not None:
        snapshot_id, _ = _snapshot_binding(
            project_id=project_id, request_id=request_id, snapshot=snapshot,
        )
        project = snapshot["project"]
        if (
            project.get("baseline_id") != approved.baseline_id
            or project.get("baseline_revision") != approved.baseline_revision
            or project.get("baseline_digest") != approved.baseline_digest_sha256
        ):
            raise ImpactAssessmentError("Snapshot baseline identity/revision/digest does not match the approved P3 inventory")
    return f"{approved.baseline_id}:{approved.baseline_revision}", approved.baseline_digest_sha256, assets


def impact_input_from_approved_route_b(
    dossier: RouteBDossier, review: RouteBReview, *,
    director: Any, baseline_id: str,
    snapshot: dict[str, Any] | None = None,
) -> ImpactAssessmentInput:
    """Build Route B impact input using only SCC's exact approved baseline."""
    if not verify_route_b_dossier(dossier) or dossier.stage != 5:
        raise ImpactAssessmentError("a valid Route B stage 5 dossier is required")
    version, digest, assets = _approved_baseline_input(
        director=director, project_id=dossier.project_id, baseline_id=baseline_id,
        request_id=dossier.request_id, snapshot=snapshot,
    )
    return impact_input_from_route_b(
        dossier, review, baseline_version=version,
        baseline_digest_sha256=digest, baseline_assets=assets, snapshot=snapshot,
    )


def impact_input_from_approved_route_c(
    dossier: RouteCStageDossier, review: RouteCStageReview, *,
    director: Any, baseline_id: str,
    snapshot: dict[str, Any] | None = None,
) -> ImpactAssessmentInput:
    """Build Route C impact input using only SCC's exact approved baseline."""
    if not verify_route_c_dossier(dossier):
        raise ImpactAssessmentError("a valid Route C dossier is required")
    version, digest, assets = _approved_baseline_input(
        director=director, project_id=dossier.project_id, baseline_id=baseline_id,
        request_id=dossier.request_id, snapshot=snapshot,
    )
    return impact_input_from_route_c(
        dossier, review, baseline_version=version,
        baseline_digest_sha256=digest, baseline_assets=assets, snapshot=snapshot,
    )

