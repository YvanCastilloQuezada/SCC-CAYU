"""Durable ArtifactStore publication for verified opportunity dossiers."""
from __future__ import annotations

import hashlib
import json
from typing import Any
from collections.abc import Mapping

from cayu.artifacts import ArtifactScope

from .opportunity_contract import CONTRACT_ID, OpportunityContractError, verify_opportunity_dossier


class OpportunityArtifactError(RuntimeError):
    """Raised when a verified dossier cannot be durably published."""


async def persist_opportunity_dossier(
    artifact_store: Any, dossier: Mapping[str, Any], *, environment_name: str
) -> dict[str, Any]:
    """Publish immutable canonical bytes and verify a complete read-back.

    The artifact identity is stable for project/plan/SCC task/request. Repeating
    an identical publication is idempotent; changing content for that identity conflicts.
    """
    if artifact_store is None:
        raise OpportunityArtifactError("ArtifactStore is required for SCC handoff")
    if not isinstance(environment_name, str) or not environment_name.strip():
        raise ValueError("environment_name must be a non-empty string")
    verify_opportunity_dossier(dossier)
    if dossier.get("contract") != CONTRACT_ID:
        raise OpportunityContractError("unexpected opportunity contract")

    content = json.dumps(
        dossier, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    content_digest = hashlib.sha256(content).hexdigest()
    identity = (
        f"{dossier['project_id']}:{dossier['plan_id']}:"
        f"{dossier['scc_task_id']}:{dossier['request_id']}"
    ).encode()
    artifact_id = "art_" + hashlib.sha256(identity).hexdigest()[:32]

    metadata = await artifact_store.put_bytes(
        content,
        artifact_id=artifact_id,
        filename="opportunity-dossier.json",
        content_type="application/json",
        scope=ArtifactScope.ENVIRONMENT,
        environment_name=environment_name,
        agent_name="scc-opportunity-evaluation",
        metadata={
            "contract": CONTRACT_ID,
            "project_id": dossier["project_id"],
            "plan_id": dossier["plan_id"],
            "scc_task_id": dossier["scc_task_id"],
            "request_id": dossier["request_id"],
            "snapshot_id": dossier["snapshot_id"],
            "snapshot_digest": dossier["snapshot_digest"],
            "dossier_digest_sha256": dossier["digest_sha256"],
            "content_digest_sha256": content_digest,
            "verification_status": "VERIFIED",
            "human_decision_required": True,
        },
    )
    if metadata.id != artifact_id or metadata.size_bytes != len(content):
        raise OpportunityArtifactError("ArtifactStore returned inconsistent metadata")

    readback = await artifact_store.read_bytes(artifact_id, max_bytes=len(content) + 1)
    if readback.truncated or readback.content != content:
        raise OpportunityArtifactError("ArtifactStore read-back does not match published dossier")
    if hashlib.sha256(readback.content).hexdigest() != content_digest:
        raise OpportunityArtifactError("ArtifactStore read-back digest mismatch")
    if readback.metadata.id != artifact_id:
        raise OpportunityArtifactError("ArtifactStore read-back identity mismatch")
    if readback.metadata.metadata.get("dossier_digest_sha256") != dossier["digest_sha256"]:
        raise OpportunityArtifactError("ArtifactStore metadata does not bind dossier digest")

    return {
        "artifact_id": artifact_id,
        "store_id": artifact_store.id,
        "storage_kind": getattr(artifact_store, "storage_kind", "unknown"),
        "filename": metadata.filename,
        "content_type": metadata.content_type,
        "size_bytes": metadata.size_bytes,
        "content_digest_sha256": content_digest,
        "dossier_digest_sha256": dossier["digest_sha256"],
        "snapshot_id": dossier["snapshot_id"],
        "snapshot_digest": dossier["snapshot_digest"],
        "scope": ArtifactScope.ENVIRONMENT.value,
        "environment_name": environment_name,
        "readback_verified": True,
    }
