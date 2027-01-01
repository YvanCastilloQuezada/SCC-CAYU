"""Durable ArtifactStore publication and exact read-back for P3 reports.

The ArtifactStore remains CAYU-owned. This adapter creates no SCC database,
artifact registry, or alternate persistence layer.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any


from .impact_analysis import ImpactAssessment, ImpactAssessmentError, verify_impact_assessment


class ImpactArtifactError(RuntimeError):
    """Raised when a P3 report cannot be durably published or verified."""


async def persist_impact_assessment(
    artifact_store: Any,
    assessment: ImpactAssessment,
    *,
    environment_name: str,
) -> dict[str, Any]:
    """Publish one deterministic P3 report and verify exact ArtifactStore read-back.

    Artifact identity is stable for project/request/baseline. A changed report
    for that identity must conflict rather than overwrite the prior evidence.
    """
    if artifact_store is None:
        raise ImpactArtifactError("CAYU ArtifactStore is required")
    try:
        from cayu.artifacts import ArtifactScope
    except ImportError as exc:
        raise ImpactArtifactError("CAYU ArtifactStore dependency is unavailable") from exc
    if not isinstance(environment_name, str) or not environment_name.strip():
        raise ValueError("environment_name must be a non-empty string")
    if not verify_impact_assessment(assessment):
        raise ImpactAssessmentError("impact assessment digest or structure is invalid")

    payload = {
        "contract": assessment.contract,
        "contract_version": assessment.contract_version,
        "project_id": assessment.project_id,
        "request_id": assessment.request_id,
        "baseline_version": assessment.baseline_version,
        "baseline_digest_sha256": assessment.baseline_digest_sha256,
        "snapshot_id": assessment.snapshot_id,
        "snapshot_digest_sha256": assessment.snapshot_digest_sha256,
        "direct_asset_ids": list(assessment.direct_asset_ids),
        "impacted_asset_ids": list(assessment.impacted_asset_ids),
        "change_impacts": list(assessment.change_impacts),
        "dependency_edges": [list(edge) for edge in assessment.dependency_edges],
        "evidence_refs": list(assessment.evidence_refs),
        "evidence_status": assessment.evidence_status,
        "risk_level": assessment.risk_level,
        "risk_flags": list(assessment.risk_flags),
        "human_review_required": assessment.human_review_required,
        "execution_authorized": assessment.execution_authorized,
        "funding_authorized": assessment.funding_authorized,
        "external_actions_authorized": assessment.external_actions_authorized,
        "digest_sha256": assessment.digest_sha256,
    }
    content = json.dumps(
        payload, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    content_digest = hashlib.sha256(content).hexdigest()
    identity = (
        f"{assessment.project_id}:{assessment.request_id}:"
        f"{assessment.baseline_version}:{assessment.baseline_digest_sha256}"
    ).encode()
    artifact_id = "art_" + hashlib.sha256(identity).hexdigest()[:32]

    # Idempotencia: verificar si ya existe con digest diferente antes de sobrescribir
    try:
        existing = await artifact_store.read_bytes(
            artifact_id, max_bytes=1024,
            scope=ArtifactScope.ENVIRONMENT, environment_name=environment_name
        )
        meta = getattr(existing, 'metadata', None)
        stored_digest = None
        if meta is not None:
            inner_meta = getattr(meta, 'metadata', None)
            if inner_meta is not None:
                # Agnóstico al tipo: funciona con dict, FrozenJsonDict, o objetos
                if hasattr(inner_meta, 'get'):
                    stored_digest = inner_meta.get('impact_digest_sha256')
                else:
                    stored_digest = getattr(inner_meta, 'impact_digest_sha256', None)

        print(f"DEBUG: stored_digest={stored_digest}, expected={assessment.digest_sha256}")
        print(f"DEBUG: stored_digest={stored_digest}, expected={assessment.digest_sha256}")
        if stored_digest and stored_digest != assessment.digest_sha256:
            raise ImpactArtifactError(
                f'Artifact {artifact_id} already exists with different impact digest'
            )
    except ImpactArtifactError:
        raise
    except Exception:
        pass  # Artifact no existe o no legible, es seguro crear


    # Idempotencia: rechazar si existe con digest diferente
    try:
        existing = await artifact_store.read_bytes(artifact_id, max_bytes=1)
        if existing.metadata.metadata.get('impact_digest_sha256') != assessment.digest_sha256:
            raise ImpactArtifactError(
                f'Artifact {artifact_id} already exists with different impact digest'
            )
    except ImpactArtifactError:
        raise
    except Exception:
        pass  # artifact no existe, continuar
    metadata = await artifact_store.put_bytes(
        content,
        artifact_id=artifact_id,
        filename="impact-assessment.json",
        content_type="application/json",
        scope=ArtifactScope.ENVIRONMENT,
        environment_name=environment_name,
        agent_name="scc-native-impact-assessment",
        metadata={
            "contract": assessment.contract,
            "project_id": assessment.project_id,
            "request_id": assessment.request_id,
            "baseline_version": assessment.baseline_version,
            "baseline_digest_sha256": assessment.baseline_digest_sha256,
            "snapshot_id": assessment.snapshot_id,
            "snapshot_digest_sha256": assessment.snapshot_digest_sha256,
            "impact_digest_sha256": assessment.digest_sha256,
            "content_digest_sha256": content_digest,
            "evidence_status": assessment.evidence_status,
            "human_review_required": True,
            "execution_authorized": False,
            "funding_authorized": False,
            "external_actions_authorized": False,
        },
    )
    if metadata.id != artifact_id or metadata.size_bytes != len(content):
        raise ImpactArtifactError("ArtifactStore returned inconsistent P3 metadata")

    readback = await artifact_store.read_bytes(artifact_id, max_bytes=len(content) + 1)
    if readback.truncated or readback.content != content:
        raise ImpactArtifactError("P3 ArtifactStore read-back differs from published bytes")
    if hashlib.sha256(readback.content).hexdigest() != content_digest:
        raise ImpactArtifactError("P3 ArtifactStore read-back content digest mismatch")
    stored = readback.metadata
    if stored.id != artifact_id or stored.metadata.get("impact_digest_sha256") != assessment.digest_sha256:
        raise ImpactArtifactError("P3 ArtifactStore read-back identity or report digest mismatch")
    if stored.metadata.get("baseline_digest_sha256") != assessment.baseline_digest_sha256:
        raise ImpactArtifactError("P3 ArtifactStore read-back baseline binding mismatch")

    return {
        "artifact_id": artifact_id,
        "store_id": artifact_store.id,
        "storage_kind": getattr(artifact_store, "storage_kind", "unknown"),
        "filename": metadata.filename,
        "content_type": metadata.content_type,
        "size_bytes": metadata.size_bytes,
        "content_digest_sha256": content_digest,
        "impact_digest_sha256": assessment.digest_sha256,
        "baseline_digest_sha256": assessment.baseline_digest_sha256,
        "snapshot_id": assessment.snapshot_id,
        "snapshot_digest_sha256": assessment.snapshot_digest_sha256,
        "scope": ArtifactScope.ENVIRONMENT.value,
        "environment_name": environment_name,
        "readback_verified": True,
        "evidence_status": assessment.evidence_status,
        "human_review_required": True,
        "execution_authorized": False,
        "funding_authorized": False,
        "external_actions_authorized": False,
    }


__all__ = ["ImpactArtifactError", "persist_impact_assessment"]


def record_impact_assessment_qcid(
    quality_store: Any,
    assessment: ImpactAssessment,
    publication: dict[str, Any],
    *,
    assessor_id: str,
):
    """Register verified publication evidence in SCC's existing append-only QCID.

    This records that a P3 report was published and read back. It is not an
    independent evidence verification, SCC approval, or acceptance decision.
    """
    from scc_core.quality_director import QualityDirectorStore

    if not isinstance(quality_store, QualityDirectorStore):
        raise ImpactArtifactError("SCC QualityDirectorStore is required")
    if not verify_impact_assessment(assessment):
        raise ImpactAssessmentError("impact assessment digest or structure is invalid")
    if not isinstance(publication, dict) or publication.get("readback_verified") is not True:
        raise ImpactArtifactError("a successful P3 ArtifactStore read-back is required")
    if (
        publication.get("impact_digest_sha256") != assessment.digest_sha256
        or publication.get("baseline_digest_sha256") != assessment.baseline_digest_sha256
        or not isinstance(publication.get("artifact_id"), str)
        or not publication["artifact_id"].strip()
        or not isinstance(publication.get("content_digest_sha256"), str)
    ):
        raise ImpactArtifactError("P3 publication receipt does not match the assessment")
    artifact_ref = (
        f"cayu-artifact://{publication.get('store_id', 'unknown')}/"
        f"{publication['artifact_id']}"
    )
    evidence = {
        "contract": "scc.p3.impact_artifact_publication.v1",
        "artifact_id": publication["artifact_id"],
        "store_id": publication.get("store_id"),
        "content_digest_sha256": publication["content_digest_sha256"],
        "impact_digest_sha256": assessment.digest_sha256,
        "baseline_digest_sha256": assessment.baseline_digest_sha256,
        "snapshot_id": assessment.snapshot_id,
        "snapshot_digest_sha256": assessment.snapshot_digest_sha256,
        "readback_verified": True,
        "evidence_status": assessment.evidence_status,
        "execution_authorized": False,
        "funding_authorized": False,
        "external_actions_authorized": False,
    }
    return quality_store.record_assessment(
        project_id=assessment.project_id,
        lifecycle_stage="P3_NATIVE_IMPACT_ASSESSMENT",
        artifact_ref=artifact_ref,
        evidence=evidence,
        assessor_id=assessor_id,
    )


def verify_impact_assessment_independently(
    quality_store: Any,
    assessment_record: Any,
    publication: dict[str, Any],
    *,
    verifier_id: str,
    result: str,
    rationale: str,
) -> str:
    """Record independent QCID verification of the exact published P3 report."""
    from scc_core.quality_director import QualityDirectorStore

    if not isinstance(quality_store, QualityDirectorStore):
        raise ImpactArtifactError("SCC QualityDirectorStore is required")
    if not isinstance(publication, dict) or publication.get("readback_verified") is not True:
        raise ImpactArtifactError("verified P3 publication read-back is required")
    artifact_ref = (
        f"cayu-artifact://{publication.get('store_id', 'unknown')}/"
        f"{publication.get('artifact_id', '')}"
    )
    if (
        not getattr(assessment_record, "assessment_id", None)
        or getattr(assessment_record, "artifact_ref", None) != artifact_ref
        or getattr(assessment_record, "artifact_digest", None) != publication.get("impact_digest_sha256")
    ):
        raise ImpactArtifactError("QCID assessment does not bind the exact P3 publication")
    return quality_store.record_independent_verification(
        assessment_id=assessment_record.assessment_id,
        verifier_id=verifier_id,
        artifact_digest=assessment_record.artifact_digest,
        result=result,
        rationale=rationale,
    )


def require_impact_assessment_independent_pass(
    quality_store: Any,
    assessment_record: Any,
    publication: dict[str, Any],
    *,
    verifier_id: str,
) -> dict[str, str]:
    """Require exact independent QCID PASS before treating P3 as accepted."""
    from scc_core.quality_director import QualityDirectorStore

    if not isinstance(quality_store, QualityDirectorStore):
        raise ImpactArtifactError("SCC QualityDirectorStore is required")
    if not isinstance(publication, dict) or publication.get("readback_verified") is not True:
        raise ImpactArtifactError("verified P3 publication read-back is required")
    artifact_ref = (
        f"cayu-artifact://{publication.get('store_id', 'unknown')}/"
        f"{publication.get('artifact_id', '')}"
    )
    if (
        not getattr(assessment_record, "assessment_id", None)
        or getattr(assessment_record, "artifact_ref", None) != artifact_ref
        or getattr(assessment_record, "artifact_digest", None) != publication.get("impact_digest_sha256")
    ):
        raise ImpactArtifactError("QCID assessment does not bind the exact P3 publication")
    return quality_store.require_independent_pass(
        assessment_id=assessment_record.assessment_id,
        project_id=assessment_record.project_id,
        artifact_ref=artifact_ref,
        artifact_digest=assessment_record.artifact_digest,
        verifier_id=verifier_id,
    )
