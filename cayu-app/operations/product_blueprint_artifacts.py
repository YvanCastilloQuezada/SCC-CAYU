"""Durable ArtifactStore publication and readback for native Route A blueprints."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from cayu.artifacts import ArtifactScope
from opc_agents.product_blueprint import (
    ProductBlueprint,
    blueprint_to_dict,
    verify_product_blueprint,
    verify_product_blueprint_payload,
)


class ProductBlueprintArtifactError(RuntimeError):
    """A blueprint could not be durably published or verified after readback."""


async def publish_product_blueprint(
    app: Any,
    blueprint: ProductBlueprint,
    *,
    environment_name: str = "local",
    specification_bundle_digest_sha256: str | None = None,
) -> dict[str, Any]:
    """Publish one immutable blueprint to the existing CAYU environment ArtifactStore."""
    if not verify_product_blueprint(blueprint):
        raise ProductBlueprintArtifactError("blueprint digest is invalid")
    if specification_bundle_digest_sha256 is not None and (
        not isinstance(specification_bundle_digest_sha256, str)
        or len(specification_bundle_digest_sha256) != 64
        or any(char not in "0123456789abcdef" for char in specification_bundle_digest_sha256)
    ):
        raise ProductBlueprintArtifactError("specification bundle digest must be a lowercase SHA-256")
    try:
        environment = app.get_environment(environment_name).environment
        artifact_store = environment.artifact_store
    except Exception as exc:
        raise ProductBlueprintArtifactError(
            f"CAYU environment {environment_name!r} has no accessible ArtifactStore"
        ) from exc
    if artifact_store is None:
        raise ProductBlueprintArtifactError(
            f"CAYU environment {environment_name!r} has no ArtifactStore"
        )

    payload = blueprint_to_dict(blueprint)
    content = json.dumps(
        payload, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    content_digest = hashlib.sha256(content).hexdigest()
    artifact_id = "art_" + hashlib.sha256(
        f"{blueprint.project_id}:{blueprint.request_id}:{blueprint.digest_sha256}".encode("utf-8")
    ).hexdigest()[:32]
    metadata_values = {
        "contract": blueprint.contract,
        "project_id": blueprint.project_id,
        "request_id": blueprint.request_id,
        "blueprint_digest_sha256": blueprint.digest_sha256,
        "content_digest_sha256": content_digest,
    }
    if specification_bundle_digest_sha256 is not None:
        metadata_values["specification_bundle_digest_sha256"] = specification_bundle_digest_sha256
    try:
        metadata = await artifact_store.put_bytes(
            content,
            artifact_id=artifact_id,
            filename="product-blueprint.json",
            content_type="application/json",
            scope=ArtifactScope.ENVIRONMENT,
            environment_name=environment_name,
            agent_name="scc-product-blueprint-publisher",
            metadata=metadata_values,
        )
        if metadata.id != artifact_id or metadata.size_bytes != len(content):
            raise ProductBlueprintArtifactError("ArtifactStore returned inconsistent blueprint metadata")
        readback = await artifact_store.read_bytes(artifact_id, max_bytes=len(content) + 1)
        if readback.truncated or readback.content != content:
            raise ProductBlueprintArtifactError("blueprint ArtifactStore readback bytes differ")
        if hashlib.sha256(readback.content).hexdigest() != content_digest:
            raise ProductBlueprintArtifactError("blueprint ArtifactStore content digest differs")
        decoded = json.loads(readback.content)
        if not isinstance(decoded, Mapping) or not verify_product_blueprint_payload(decoded):
            raise ProductBlueprintArtifactError("readback blueprint payload digest is invalid")
        stored = readback.metadata.metadata
        if (
            readback.metadata.id != artifact_id
            or stored.get("contract") != blueprint.contract
            or stored.get("project_id") != blueprint.project_id
            or stored.get("request_id") != blueprint.request_id
            or stored.get("blueprint_digest_sha256") != blueprint.digest_sha256
            or stored.get("content_digest_sha256") != content_digest
            or (
                specification_bundle_digest_sha256 is not None
                and stored.get("specification_bundle_digest_sha256") != specification_bundle_digest_sha256
            )
        ):
            raise ProductBlueprintArtifactError("blueprint readback identity metadata differs")
    except ProductBlueprintArtifactError:
        raise
    except Exception as exc:
        raise ProductBlueprintArtifactError(
            f"durable blueprint publication/readback failed: {exc}"
        ) from exc

    return {
        "contract": "scc.product-blueprint.publication-receipt.v1",
        "project_id": blueprint.project_id,
        "request_id": blueprint.request_id,
        "blueprint_digest_sha256": blueprint.digest_sha256,
        "artifact_id": artifact_id,
        "artifact_store_id": artifact_store.id,
        "content_digest_sha256": content_digest,
        "specification_bundle_digest_sha256": specification_bundle_digest_sha256,
        "readback_verified": True,
        "approval_granted": False,
        "snapshot_created": False,
        "execution_authorized": False,
    }



async def adapt_and_publish_route_a_blueprint(
    app: Any,
    bundle: Any,
    native_input: Any,
    *,
    environment_name: str = "local",
) -> dict[str, Any]:
    """Adapt a validated Route A bundle, then publish its native blueprint durably.

    The caller must provide the actual native BlueprintInput, including the
    approved Stage 2 dossier/review and viability evidence. This operation does
    not synthesize missing context, perform SCC Stage 3 review, create a
    Snapshot, or authorize execution.
    """
    from opc_agents.specification_route_adapters import (
        SpecificationRouteAdapterError,
        adapt_route_a_blueprint,
    )

    try:
        blueprint = adapt_route_a_blueprint(bundle, native_input)
    except SpecificationRouteAdapterError as exc:
        raise ProductBlueprintArtifactError(
            f"Route A specification adaptation failed: {exc}"
        ) from exc
    return await publish_product_blueprint(
        app,
        blueprint,
        environment_name=environment_name,
        specification_bundle_digest_sha256=bundle.digest_sha256,
    )



async def adapt_and_publish_route_a_blueprint_from_artifact(
    app: Any,
    *,
    bundle_artifact_id: str,
    expected_bundle_digest_sha256: str,
    native_input: Any,
    expected_content_digest_sha256: str | None = None,
    environment_name: str = "local",
) -> dict[str, Any]:
    """Resolve and verify the exact durable Route A bundle before blueprint adaptation.

    The artifact ID and digest must come from the coordinator publication receipt.
    The native BlueprintInput remains caller-supplied and must contain the actual
    SCC-approved Stage 2 dossier, review and matching viability assessment.
    """
    from opc_agents.specification_contribution import (
        SpecificationContribution,
        SpecificationRequirement,
        assemble_specification_bundle,
    )

    if not isinstance(bundle_artifact_id, str) or not bundle_artifact_id.strip():
        raise ProductBlueprintArtifactError("durable specification bundle artifact_id is required")
    if expected_content_digest_sha256 is not None and (
        not isinstance(expected_content_digest_sha256, str)
        or len(expected_content_digest_sha256) != 64
        or any(char not in "0123456789abcdef" for char in expected_content_digest_sha256)
    ):
        raise ProductBlueprintArtifactError("expected bundle content digest must be a lowercase SHA-256")
    if (
        not isinstance(expected_bundle_digest_sha256, str)
        or len(expected_bundle_digest_sha256) != 64
        or any(char not in "0123456789abcdef" for char in expected_bundle_digest_sha256)
    ):
        raise ProductBlueprintArtifactError("expected bundle digest must be a lowercase SHA-256")

    try:
        environment = app.get_environment(environment_name).environment
        artifact_store = environment.artifact_store
        if artifact_store is None:
            raise ProductBlueprintArtifactError("CAYU ArtifactStore is unavailable")
        readback = await artifact_store.read_bytes(bundle_artifact_id, max_bytes=8 * 1024 * 1024)
        if readback.truncated:
            raise ProductBlueprintArtifactError("durable specification bundle exceeds the read limit")
        content = readback.content
        content_digest = hashlib.sha256(content).hexdigest()
        payload = json.loads(content)
        metadata = readback.metadata.metadata
    except ProductBlueprintArtifactError:
        raise
    except Exception as exc:
        raise ProductBlueprintArtifactError(
            f"durable specification bundle could not be resolved: {exc}"
        ) from exc

    if not isinstance(payload, Mapping) or payload.get("contract") != "scc.specification.bundle.v1":
        raise ProductBlueprintArtifactError("durable artifact is not a supported specification bundle")
    if (
        readback.metadata.id != bundle_artifact_id
        or metadata.get("contract") != payload.get("contract")
        or metadata.get("project_id") != payload.get("project_id")
        or metadata.get("request_id") != payload.get("request_id")
        or metadata.get("route") != "A"
        or payload.get("route") != "A"
        or metadata.get("content_digest_sha256") != content_digest
        or (expected_content_digest_sha256 is not None and content_digest != expected_content_digest_sha256)
        or metadata.get("bundle_digest_sha256") != expected_bundle_digest_sha256
        or payload.get("bundle_digest_sha256") != expected_bundle_digest_sha256
        or payload.get("governance_status") != "PENDING_SCC_REVIEW"
        or payload.get("approval_granted") is not False
        or payload.get("snapshot_created") is not False
        or payload.get("execution_authorized") is not False
    ):
        raise ProductBlueprintArtifactError("durable specification bundle identity, digest or governance state differs")

    try:
        contributions = []
        for raw in payload["contributions"]:
            if not isinstance(raw, Mapping):
                raise ValueError("contribution must be an object")
            requirements = tuple(
                SpecificationRequirement(**dict(item))
                for item in raw["requirements"]
            )
            contributions.append(SpecificationContribution(
                contract=raw["contract"],
                project_id=raw["project_id"],
                request_id=raw["request_id"],
                route=raw["route"],
                contributor_agent_id=raw["contributor_agent_id"],
                contribution_id=raw["contribution_id"],
                scope=raw["scope"],
                requirements=requirements,
                evidence_refs=tuple(raw["evidence_refs"]),
                dependencies=tuple(raw.get("dependencies", ())),
                workstream_id=raw.get("workstream_id", ""),
                workstream_kind=raw.get("workstream_kind", ""),
                existing_asset_id=raw.get("existing_asset_id", ""),
                assumptions=tuple(raw.get("assumptions", ())),
                unknowns=tuple(raw.get("unknowns", ())),
                version=raw.get("version", "1.0.0"),
            ))
        bundle = assemble_specification_bundle(tuple(contributions))
    except Exception as exc:
        raise ProductBlueprintArtifactError(
            f"durable specification bundle violates its typed contract: {exc}"
        ) from exc

    if (
        bundle.route != "A"
        or bundle.project_id != payload.get("project_id")
        or bundle.request_id != payload.get("request_id")
        or bundle.digest_sha256 != expected_bundle_digest_sha256
        or list(bundle.requirement_ids) != payload.get("requirement_ids")
    ):
        raise ProductBlueprintArtifactError("reconstructed specification bundle digest or identity differs")

    return await adapt_and_publish_route_a_blueprint(
        app,
        bundle,
        native_input,
        environment_name=environment_name,
    )



async def publish_route_a_blueprint_from_specification_receipt(
    app: Any,
    *,
    specification_receipt: Mapping[str, Any],
    native_input: Any,
    environment_name: str = "local",
) -> dict[str, Any]:
    """Compose the coordinator receipt with durable resolution and blueprint publication.

    This is the Route A composition seam: it accepts only the coordinator's
    publication receipt, resolves the referenced durable bundle, and delegates
    to the verified adapter. It deliberately does not construct Stage 2 input,
    perform the SCC Stage 3 review, or authorize later lifecycle transitions.
    """
    if not isinstance(specification_receipt, Mapping):
        raise ProductBlueprintArtifactError("specification coordinator receipt is required")
    required = {
        "contract", "project_id", "request_id", "route",
        "bundle_digest_sha256", "artifact_id", "artifact_store_id",
        "content_digest_sha256", "readback_verified", "governance_status",
        "approval_granted", "snapshot_created", "execution_authorized",
    }
    if not required.issubset(specification_receipt):
        raise ProductBlueprintArtifactError("specification coordinator receipt is incomplete")
    if (
        specification_receipt.get("contract") != "scc.specification.publication-receipt.v1"
        or specification_receipt.get("route") != "A"
        or specification_receipt.get("readback_verified") is not True
        or specification_receipt.get("governance_status") != "PENDING_SCC_REVIEW"
        or specification_receipt.get("approval_granted") is not False
        or specification_receipt.get("snapshot_created") is not False
        or specification_receipt.get("execution_authorized") is not False
    ):
        raise ProductBlueprintArtifactError("specification coordinator receipt is not an eligible pending Route A publication")

    if (
        not isinstance(native_input, object)
        or getattr(native_input, "project_id", None) != specification_receipt.get("project_id")
        or getattr(native_input, "request_id", None) != specification_receipt.get("request_id")
    ):
        raise ProductBlueprintArtifactError("native Stage 2 BlueprintInput identity differs from the coordinator receipt")

    try:
        artifact_store = app.get_environment(environment_name).environment.artifact_store
    except Exception as exc:
        raise ProductBlueprintArtifactError("CAYU ArtifactStore is unavailable") from exc
    if artifact_store is None or artifact_store.id != specification_receipt.get("artifact_store_id"):
        raise ProductBlueprintArtifactError("coordinator receipt refers to a different ArtifactStore")

    receipt = await adapt_and_publish_route_a_blueprint_from_artifact(
        app,
        bundle_artifact_id=specification_receipt["artifact_id"],
        expected_bundle_digest_sha256=specification_receipt["bundle_digest_sha256"],
        expected_content_digest_sha256=specification_receipt["content_digest_sha256"],
        native_input=native_input,
        environment_name=environment_name,
    )
    if (
        receipt.get("project_id") != specification_receipt.get("project_id")
        or receipt.get("request_id") != specification_receipt.get("request_id")
        or receipt.get("specification_bundle_digest_sha256")
        != specification_receipt.get("bundle_digest_sha256")
    ):
        raise ProductBlueprintArtifactError("published blueprint does not bind to the exact coordinator receipt")
    return receipt
