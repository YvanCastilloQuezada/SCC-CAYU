"""Native route adapters for validated specialist specification bundles.

Adapters preserve the native route constructors as final authorities. They only
translate typed requirement records; they do not synthesize missing gate evidence.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any

from .product_blueprint import (
    BlueprintInput,
    ProductRequirement,
    ProductBlueprint,
    build_product_blueprint,
)
from .specification_contribution import SpecificationBundle, verify_specification_bundle


class SpecificationRouteAdapterError(ValueError):
    """A bundle cannot be safely translated into the native route contract."""


_PRIORITY_MAP = {
    "P0": "MUST",
    "P1": "MUST",
    "P2": "SHOULD",
    "P3": "COULD",
    "MUST": "MUST",
    "SHOULD": "SHOULD",
    "COULD": "COULD",
    "WONT": "WONT",
}


def adapt_route_a_blueprint(
    bundle: SpecificationBundle,
    native_input: BlueprintInput,
) -> ProductBlueprint:
    """Apply Route A specialist requirements, then invoke the native A builder.

    The caller must supply the actual approved pre-investment dossier/review,
    viability assessment, product scope, users, architecture and other context.
    Native Route A validation remains authoritative.
    """
    if not isinstance(bundle, SpecificationBundle) or bundle.route != "A" or not verify_specification_bundle(bundle):
        raise SpecificationRouteAdapterError("Route A requires an intact, validated A specification bundle")
    if not isinstance(native_input, BlueprintInput):
        raise SpecificationRouteAdapterError("native_input must be BlueprintInput")
    if (bundle.project_id, bundle.request_id) != (
        native_input.project_id, native_input.request_id
    ):
        raise SpecificationRouteAdapterError("bundle and native Route A project/request identity differ")

    source_requirements = tuple(
        item
        for contribution in bundle.contributions
        for item in contribution.requirements
    )
    if any(item.requirement_type.upper() not in {"FUNCTIONAL", "NON_FUNCTIONAL", "FR", "NFR"}
           for item in source_requirements):
        raise SpecificationRouteAdapterError("Route A requirement_type must be FUNCTIONAL or NON_FUNCTIONAL")
    if any(item.priority.upper() not in _PRIORITY_MAP for item in source_requirements):
        raise SpecificationRouteAdapterError("Route A requirement priority cannot be mapped without loss")

    requirements = tuple(
        ProductRequirement(
            requirement_id=item.requirement_id,
            description=item.statement,
            priority=_PRIORITY_MAP.get(item.priority.upper(), "MUST"),
            rationale="Specialist-authored requirement; source evidence is retained by reference.",
            acceptance_criteria=item.acceptance_criteria,
            requirement_type=(
                "FUNCTIONAL" if item.requirement_type.upper() in {"FUNCTIONAL", "FR"}
                else "NON_FUNCTIONAL"
            ),
            evidence_refs=item.source_refs,
            verification_method=item.verification_method,
            component_refs=item.component_refs,
            depends_on=item.depends_on,
        )
        for item in source_requirements
    )
    evidence_refs = tuple(sorted({
        *native_input.evidence_refs,
        *(ref for contribution in bundle.contributions for ref in contribution.evidence_refs),
    }))
    translated = replace(native_input, requirements=requirements, evidence_refs=evidence_refs)
    try:
        return build_product_blueprint(translated)
    except Exception as exc:
        raise SpecificationRouteAdapterError(
            f"native Route A blueprint validation rejected adapted requirements: {exc}"
        ) from exc



def adapt_route_b_dossier(
    bundle: SpecificationBundle,
    native_input: Any,
) -> Any:
    """Apply specialist requirements to native Route B B4 and invoke its builder.

    B4 is the only supported Route B stage: the shared bundle does not contain
    the source-specific inputs required to construct B1-B3 or B5-B7.
    Evidence references must already be present in the native B4 evidence
    register. This adapter never creates evidence or grants execution rights.
    """
    from dataclasses import replace
    import json

    from .route_b import (
        RouteBInput,
        build_route_b_dossier,
    )

    if not isinstance(bundle, SpecificationBundle) or bundle.route != "B" or not verify_specification_bundle(bundle):
        raise SpecificationRouteAdapterError(
            "Route B requires an intact, validated B specification bundle"
        )
    if not isinstance(native_input, RouteBInput) or native_input.stage != 4:
        raise SpecificationRouteAdapterError(
            "Route B specification adapter only supports B4"
        )
    if (bundle.project_id, bundle.request_id) != (
        native_input.project_id, native_input.request_id
    ):
        raise SpecificationRouteAdapterError(
            "bundle and native Route B project/request identity differ"
        )

    contributions = tuple(bundle.contributions)
    asset_ids = {item.existing_asset_id for item in contributions if item.existing_asset_id}
    if asset_ids != {native_input.product_id}:
        raise SpecificationRouteAdapterError(
            "bundle and native Route B existing asset identity differ"
        )

    source_refs = {
        ref
        for contribution in contributions
        for ref in (
            *contribution.evidence_refs,
            *(ref for requirement in contribution.requirements for ref in requirement.source_refs),
        )
    }
    registered_refs = {
        item.source_ref for item in native_input.evidence
        if isinstance(item.source_ref, str) and item.source_ref.strip()
    }
    missing = source_refs - registered_refs
    if missing:
        raise SpecificationRouteAdapterError(
            "bundle evidence is absent from the native evidence register: "
            + ", ".join(sorted(missing))
        )

    serialized = [
        {
            "requirement_id": item.requirement_id,
            "statement": item.statement,
            "requirement_type": item.requirement_type,
            "priority": item.priority,
            "source_refs": list(item.source_refs),
            "acceptance_criteria": list(item.acceptance_criteria),
            "verification_method": item.verification_method,
            "component_refs": list(item.component_refs),
            "depends_on": list(item.depends_on),
        }
        for contribution in contributions
        for item in contribution.requirements
    ]
    deliverables = dict(native_input.deliverables)
    deliverables["requirements_baseline"] = json.dumps(
        serialized, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    evidence_refs = {
        key: tuple(value)
        for key, value in native_input.deliverable_evidence_refs.items()
    }
    evidence_refs["requirements_baseline"] = tuple(sorted(
        set(evidence_refs.get("requirements_baseline", ())) | source_refs
    ))
    adapted = replace(
        native_input,
        deliverables=deliverables,
        deliverable_evidence_refs=evidence_refs,
    )
    try:
        return build_route_b_dossier(adapted)
    except Exception as exc:
        raise SpecificationRouteAdapterError(
            f"native Route B B4 validation rejected adapted requirements: {exc}"
        ) from exc



def adapt_route_c_stage7(
    bundle: SpecificationBundle,
    native_input: Any,
) -> Any:
    """Apply specialist requirements to native Route C C7 requirements traceability.

    C7 is intentionally narrow: C1-C6 must already exist as a valid, SCC-accepted
    native chain. Workstream IDs, kinds and existing asset IDs are checked against
    the native partition before the native builder validates the dossier.
    """
    from dataclasses import replace
    import json

    from .route_c import (
        RouteCStageInput,
        build_route_c_dossier,
    )

    if not isinstance(bundle, SpecificationBundle) or bundle.route != "C" or not verify_specification_bundle(bundle):
        raise SpecificationRouteAdapterError(
            "Route C requires an intact, validated C specification bundle"
        )
    if not isinstance(native_input, RouteCStageInput) or native_input.stage != 7:
        raise SpecificationRouteAdapterError(
            "Route C specification adapter only supports C7"
        )
    if (bundle.project_id, bundle.request_id) != (
        native_input.project_id, native_input.request_id
    ):
        raise SpecificationRouteAdapterError(
            "bundle and native Route C project/request identity differ"
        )

    native_workstreams = {item.workstream_id: item for item in native_input.workstreams}
    for contribution in bundle.contributions:
        workstream = native_workstreams.get(contribution.workstream_id)
        if workstream is None or workstream.kind != contribution.workstream_kind:
            raise SpecificationRouteAdapterError(
                "bundle workstream identity or kind differs from native C partition"
            )
        if contribution.existing_asset_id != workstream.existing_asset_id:
            raise SpecificationRouteAdapterError(
                "bundle existing asset identity differs from native C workstream"
            )

    source_refs = {
        ref
        for contribution in bundle.contributions
        for ref in (
            *contribution.evidence_refs,
            *(ref for requirement in contribution.requirements for ref in requirement.source_refs),
        )
    }
    registered_refs = {
        ref for refs in native_input.evidence_refs.values() for ref in refs
    }
    missing = source_refs - registered_refs
    if missing:
        raise SpecificationRouteAdapterError(
            "bundle evidence is absent from the native C evidence references: "
            + ", ".join(sorted(missing))
        )

    requirements = [
        {
            "workstream_id": contribution.workstream_id,
            "workstream_kind": contribution.workstream_kind,
            "existing_asset_id": contribution.existing_asset_id,
            "contribution_id": contribution.contribution_id,
            "contribution_digest_sha256": contribution.digest_sha256,
            "requirement_id": item.requirement_id,
            "statement": item.statement,
            "requirement_type": item.requirement_type,
            "priority": item.priority,
            "source_refs": list(item.source_refs),
            "acceptance_criteria": list(item.acceptance_criteria),
            "verification_method": item.verification_method,
            "component_refs": list(item.component_refs),
            "depends_on": list(item.depends_on),
        }
        for contribution in bundle.contributions
        for item in contribution.requirements
    ]
    deliverables = dict(native_input.deliverables)
    deliverables["requirements_traceability"] = json.dumps(
        {"bundle_digest_sha256": bundle.digest_sha256, "requirements": requirements},
        ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )
    evidence_refs = {key: tuple(value) for key, value in native_input.evidence_refs.items()}
    evidence_refs["requirements_traceability"] = tuple(sorted(
        set(evidence_refs.get("requirements_traceability", ())) | source_refs
    ))
    adapted = replace(
        native_input,
        deliverables=deliverables,
        evidence_refs=evidence_refs,
    )
    try:
        return build_route_c_dossier(adapted)
    except Exception as exc:
        raise SpecificationRouteAdapterError(
            f"native Route C C7 validation rejected adapted requirements: {exc}"
        ) from exc


__all__ = ["SpecificationRouteAdapterError", "adapt_route_a_blueprint", "adapt_route_b_dossier", "adapt_route_c_stage7"]
