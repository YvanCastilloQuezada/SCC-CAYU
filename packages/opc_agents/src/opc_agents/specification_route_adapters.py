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
from .specification_contribution import SpecificationBundle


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
    if not isinstance(bundle, SpecificationBundle) or bundle.route != "A":
        raise SpecificationRouteAdapterError("Route A requires a validated A specification bundle")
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


__all__ = ["SpecificationRouteAdapterError", "adapt_route_a_blueprint", "adapt_route_b_dossier"]
