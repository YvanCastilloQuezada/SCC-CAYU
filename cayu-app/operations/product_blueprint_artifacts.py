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
