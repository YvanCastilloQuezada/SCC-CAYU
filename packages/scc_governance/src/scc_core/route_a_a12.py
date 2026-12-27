"""Route A A12: durable execution verification and independent SCC acceptance."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

from .design_standard import DesignStandardStore
from .errors import ConflictError, ValidationError
from .route_a_ledger import SQLiteRouteALedger


@dataclass(frozen=True)
class RouteAA12Acceptance:
    verification_id: str
    acceptance_id: str
    phase_evidence_id: str
    phase_digest_sha256: str


class RouteAA12Error(RuntimeError):
    """Raised when A12 cannot verify or accept the exact authorized execution."""


def _canonical_digest(value: dict[str, Any]) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def accept_route_a_execution(
    *,
    database: str,
    project_id: str,
    request_id: str,
    snapshot_id: str,
    snapshot_digest: str,
    authorization_id: str,
    intent_id: str,
    verification_evidence: dict[str, Any],
    verified_by: str,
    accepted_by: str,
) -> RouteAA12Acceptance:
    """Verify and accept an already completed dispatch; never dispatch or authorize.

    Each durable step is replayable. Existing records are reused only when their
    immutable identity and evidence match; conflicts fail closed.
    """
    required = {
        "database": database, "project_id": project_id, "request_id": request_id,
        "snapshot_id": snapshot_id, "snapshot_digest": snapshot_digest,
        "authorization_id": authorization_id, "intent_id": intent_id,
        "verified_by": verified_by, "accepted_by": accepted_by,
    }
    for name, value in required.items():
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"{name} is required")
    if not isinstance(verification_evidence, dict) or not verification_evidence:
        raise ValidationError("verification_evidence is required")
    if verified_by == accepted_by:
        raise ConflictError("A12 acceptance principal must differ from the execution verifier")

    design = DesignStandardStore(database)
    ledger = SQLiteRouteALedger(database)

    # The underlying verifier validates the active authorization, exact Snapshot,
    # successful CAYU intent, durable reconciliation proof and independent QCID.
    verification_id = design.verify_execution(
        snapshot_id=snapshot_id, snapshot_digest=snapshot_digest,
        authorization_id=authorization_id, intent_id=intent_id,
        evidence=verification_evidence, verified_by=verified_by,
    )

    acceptance_evidence = {
        "verification_id": verification_id,
        "authorization_id": authorization_id,
        "intent_id": intent_id,
        "snapshot_id": snapshot_id,
        "snapshot_digest": snapshot_digest,
        "qcid_assessment_id": verification_evidence["qcid"]["assessment_id"],
        "qcid_artifact_digest": verification_evidence["qcid"]["artifact_digest"],
    }
    acceptance_id = design.accept(
        snapshot_id=snapshot_id, snapshot_digest=snapshot_digest,
        result="ACCEPTED", evidence=acceptance_evidence, accepted_by=accepted_by,
    )

    # DesignStandard phase indexes are zero-based: phase 10 is canonical A11,
    # and phase 11 is canonical A12.
    phase_evidence_id = design.record_phase(
        project_id=project_id, route="A", phase=11, status="READY",
        evidence={
            "snapshot_id": snapshot_id,
            "snapshot_digest": snapshot_digest,
            "acceptance_id": acceptance_id,
        },
        recorded_by=accepted_by,
    )

    phase_payload = {
        "project_id": project_id, "request_id": request_id,
        "phase_id": "A12", "snapshot_id": snapshot_id,
        "snapshot_digest": snapshot_digest, "authorization_id": authorization_id,
        "intent_id": intent_id, "verification_id": verification_id,
        "acceptance_id": acceptance_id, "phase_evidence_id": phase_evidence_id,
    }
    phase_digest = _canonical_digest(phase_payload)
    ledger.accept(
        project_id=project_id, request_id=request_id, phase_id="A12",
        digest_sha256=phase_digest, decided_by=accepted_by,
    )
    return RouteAA12Acceptance(
        verification_id=verification_id, acceptance_id=acceptance_id,
        phase_evidence_id=phase_evidence_id, phase_digest_sha256=phase_digest,
    )
