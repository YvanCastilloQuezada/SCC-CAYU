"""Route A A11: durable execution verification and independent QCID/SCC acceptance; A12 records continuity."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any

from .design_standard import DesignStandardStore
from .errors import AuthorizationError, ConflictError, ValidationError
from .identity import AuthenticatedPrincipal
from .execution_governance import ExecutionGovernanceStore
from .route_a_ledger import SQLiteRouteALedger


@dataclass(frozen=True)
class RouteAA11Acceptance:
    verification_id: str
    acceptance_id: str
    phase_evidence_id: str
    phase_digest_sha256: str


class RouteAA11Error(RuntimeError):
    """Raised when A11 cannot verify or accept the exact authorized execution."""


def _canonical_digest(value: dict[str, Any]) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()



def finalize_route_a_execution(
    *,
    database: str,
    project_id: str,
    request_id: str,
    snapshot_id: str,
    snapshot_digest: str,
    authorization_id: str,
    intent_id: str,
    verification_id: str,
    acceptance_id: str,
    acceptor_principal: AuthenticatedPrincipal,
) -> RouteAA11Acceptance:
    """Close A11 from two separately authenticated, already persisted decisions.

    The execution verifier is read from the immutable verification record; it is
    never reconstructed from request data. The current acceptor must be the same
    principal that created the persisted acceptance. This is the application
    integration point after POST /v1/design/verifications and
    POST /v1/design/acceptance have independently succeeded.
    """
    required = {
        "database": database, "project_id": project_id, "request_id": request_id,
        "snapshot_id": snapshot_id, "snapshot_digest": snapshot_digest,
        "authorization_id": authorization_id, "intent_id": intent_id,
        "verification_id": verification_id, "acceptance_id": acceptance_id,
    }
    for name, value in required.items():
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"{name} is required")
    if not re.fullmatch(r"[0-9a-f]{64}", snapshot_digest):
        raise ValidationError("snapshot_digest must be a lowercase SHA-256 hex digest")
    if not isinstance(acceptor_principal, AuthenticatedPrincipal):
        raise AuthorizationError("A11 finalization requires a trusted authenticated SCC-acceptor principal")
    if "design:accept" not in acceptor_principal.permissions:
        raise AuthorizationError("A11 acceptor principal lacks design:accept permission")

    design = DesignStandardStore(database)
    # Bind caller scope to canonical records before accepting any A11 data.
    # A valid Snapshot ID alone is insufficient: the Snapshot must belong to
    # this project, and both authorization and dispatch intent must resolve to
    # the same project and exact Snapshot.
    snapshot = design.get_snapshot(snapshot_id=snapshot_id, project_id=project_id)
    if snapshot.route != "A" or snapshot.digest != snapshot_digest:
        raise ConflictError("A11 Snapshot does not match the Route A project and exact digest")
    ledger = SQLiteRouteALedger(database)
    # A10 and A11 must already be accepted for this exact project/request.
    # A11's immutable digest contains request_id, Snapshot, digest and authorization.
    a10_record = ledger.get(project_id=project_id, request_id=request_id, phase_id="A10")
    a11_record = ledger.get(project_id=project_id, request_id=request_id, phase_id="A8")
    if a10_record is None or a10_record.state != "ACCEPTED":
        raise ConflictError("A11 requires the accepted A10 results/evidence record for this exact project/request")
    if a11_record is None or a11_record.state != "ACCEPTED":
        raise ConflictError("A11 requires the accepted A8 authorization record for this exact project/request")
    a11_evidence = {
        "snapshot_id": snapshot_id,
        "snapshot_digest": snapshot_digest,
        "authorization_id": authorization_id,
        "request_id": request_id,
    }
    if a11_record.digest_sha256 != _canonical_digest(a11_evidence):
        raise ConflictError("A11 A8 authorization record does not bind this exact request, Snapshot and authorization")
    execution = ExecutionGovernanceStore(database)
    persisted_authorization = execution.get_authorization(authorization_id)
    persisted_intent = execution.get_intent(intent_id)
    if (
        persisted_authorization.project_id != project_id
        or persisted_intent.project_id != project_id
        or persisted_authorization.snapshot_id != snapshot_id
        or persisted_authorization.snapshot_digest_sha256 != snapshot_digest
        or persisted_intent.snapshot_id != snapshot_id
        or persisted_intent.approved_snapshot_digest != snapshot_digest
        or persisted_intent.authorization_id != authorization_id
    ):
        raise ConflictError("A11 authorization and dispatch intent do not belong to the exact project Snapshot")
    persisted_verification = design.get_execution_verification(
        verification_id=verification_id
    )
    persisted_acceptance = design.get_acceptance(acceptance_id=acceptance_id)
    accepted_by = acceptor_principal.principal_id
    if (
        persisted_verification["snapshot_id"] != snapshot_id
        or persisted_verification["snapshot_digest"] != snapshot_digest
        or persisted_verification["authorization_id"] != authorization_id
        or persisted_verification["intent_id"] != intent_id
    ):
        raise ConflictError("A11 verification readback does not match the requested execution scope")
    if (
        persisted_acceptance["snapshot_id"] != snapshot_id
        or persisted_acceptance["snapshot_digest"] != snapshot_digest
        or persisted_acceptance["result"] != "ACCEPTED"
        or persisted_acceptance["accepted_by"] != accepted_by
    ):
        raise ConflictError("A11 acceptance readback does not match the authenticated SCC acceptor")
    verified_by = persisted_verification["verified_by"]
    if verified_by == accepted_by:
        raise ConflictError("A11 acceptance principal must differ from the persisted execution verifier")

    verification_evidence = persisted_verification["evidence"]
    qcid = verification_evidence.get("qcid")
    if not isinstance(qcid, dict):
        raise ConflictError("A11 persisted verification has no independent QCID evidence")
    for field in ("assessment_id", "artifact_digest", "verifier_id"):
        if not isinstance(qcid.get(field), str) or not qcid[field].strip():
            raise ConflictError(f"A11 persisted QCID {field} is missing")
    if not re.fullmatch(r"[0-9a-f]{64}", qcid["artifact_digest"]):
        raise ConflictError("A11 persisted QCID digest is invalid")
    if qcid.get("artifact_ref") != f"cayu-evidence:{intent_id}":
        raise ConflictError("A11 persisted QCID does not identify the exact dispatch intent")
    if qcid["verifier_id"].strip() in {verified_by, accepted_by}:
        raise ConflictError("A11 QCID verifier must differ from both the design verifier and SCC acceptor")
    from .quality_director import QualityDirectorStore
    QualityDirectorStore(database).require_independent_pass(
        assessment_id=qcid["assessment_id"],
        project_id=project_id,
        artifact_ref=qcid["artifact_ref"],
        artifact_digest=qcid["artifact_digest"],
        verifier_id=qcid["verifier_id"].strip(),
    )

    expected_acceptance_evidence = {
        "verification_id": verification_id,
        "authorization_id": authorization_id,
        "intent_id": intent_id,
        "snapshot_id": snapshot_id,
        "snapshot_digest": snapshot_digest,
        "qcid_assessment_id": qcid["assessment_id"],
        "qcid_artifact_digest": qcid["artifact_digest"],
        "qcid_verifier_id": qcid["verifier_id"].strip(),
        "qcid_artifact_ref": qcid["artifact_ref"],
        "verification_evidence_digest": _canonical_digest(verification_evidence),
        "verified_by": verified_by,
    }
    if persisted_acceptance["evidence"] != expected_acceptance_evidence:
        raise ConflictError("A11 acceptance does not bind the exact persisted verification and QCID evidence")

    phase_evidence_id = design.record_phase(
        project_id=project_id, route="A", phase=10, status="READY",
        evidence={
            "request_id": request_id,
            "snapshot_id": snapshot_id,
            "snapshot_digest": snapshot_digest,
            "acceptance_id": acceptance_id,
        },
        recorded_by=accepted_by,
        a11_governance_finalization=True,
    )
    phase_payload = {
        "project_id": project_id, "request_id": request_id,
        "phase_id": "A11", "snapshot_id": snapshot_id,
        "snapshot_digest": snapshot_digest, "authorization_id": authorization_id,
        "intent_id": intent_id, "verification_id": verification_id,
        "acceptance_id": acceptance_id, "phase_evidence_id": phase_evidence_id,
    }
    phase_digest = _canonical_digest(phase_payload)
    ledger._accept_verified(
        project_id=project_id, request_id=request_id, phase_id="A11",
        digest_sha256=phase_digest, decided_by=accepted_by,
    )
    return RouteAA11Acceptance(
        verification_id=verification_id, acceptance_id=acceptance_id,
        phase_evidence_id=phase_evidence_id, phase_digest_sha256=phase_digest,
    )




def preflight_route_a_acceptance(
    *,
    database: str,
    snapshot_id: str,
    snapshot_digest: str,
    evidence: dict[str, Any],
    acceptor_principal: AuthenticatedPrincipal,
) -> bool:
    """Validate every Route A acceptance prerequisite before persisting ACCEPTED.

    Returns False for a valid non-Route-A Snapshot. It performs no writes.
    The post-write finalizer remains mandatory for durable A11 closure.
    """
    if not isinstance(acceptor_principal, AuthenticatedPrincipal):
        raise AuthorizationError("A11 preflight requires a trusted authenticated SCC-acceptor principal")
    if "design:accept" not in acceptor_principal.permissions:
        raise AuthorizationError("A11 acceptor principal lacks design:accept permission")
    if not isinstance(evidence, dict):
        raise ValidationError("acceptance evidence must be an object")

    from contextlib import closing
    import sqlite3

    with closing(sqlite3.connect(database)) as conn:
        conn.row_factory = sqlite3.Row
        snapshot_row = conn.execute(
            "SELECT project_id,route,digest FROM design_snapshots WHERE snapshot_id=?",
            (snapshot_id,),
        ).fetchone()
    if snapshot_row is None or snapshot_row["digest"] != snapshot_digest:
        raise ConflictError("acceptance Snapshot does not exist with the exact persisted digest")
    if snapshot_row["route"] != "A":
        return False

    required = {"authorization_id", "intent_id", "verification_id", "snapshot_id", "snapshot_digest"}
    if not required.issubset(evidence):
        raise ValidationError("Route A acceptance evidence lacks exact execution references")
    if evidence["snapshot_id"] != snapshot_id or evidence["snapshot_digest"] != snapshot_digest:
        raise ConflictError("Route A acceptance evidence does not bind the exact Snapshot")

    matches = []
    with closing(sqlite3.connect(database)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT project_id,evidence_json,evidence_digest,status FROM design_phase_evidence "
            "WHERE route='A' AND phase=7"
        ).fetchall()
    for row in rows:
        try:
            a11 = json.loads(row["evidence_json"])
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        if (
            row["status"] == "READY"
            and row["evidence_digest"] == _canonical_digest(a11)
            and a11.get("snapshot_id") == snapshot_id
            and a11.get("snapshot_digest") == snapshot_digest
            and a11.get("authorization_id") == evidence["authorization_id"]
            and isinstance(a11.get("request_id"), str)
            and a11["request_id"].strip()
        ):
            matches.append((row["project_id"], a11["request_id"]))
    if len(matches) != 1:
        raise ConflictError("A8 cannot resolve a unique project/request from persisted A8 evidence")
    project_id, request_id = matches[0]

    ledger = SQLiteRouteALedger(database)
    a10_record = ledger.get(project_id=project_id, request_id=request_id, phase_id="A10")
    a11_record = ledger.get(project_id=project_id, request_id=request_id, phase_id="A8")
    if a10_record is None or a10_record.state != "ACCEPTED":
        raise ConflictError("A11 requires the accepted A10 results/evidence record for this exact project/request")
    if a11_record is None or a11_record.state != "ACCEPTED":
        raise ConflictError("A11 requires the accepted A11 authorization record for this exact project/request")
    expected_a11 = {
        "snapshot_id": snapshot_id,
        "snapshot_digest": snapshot_digest,
        "authorization_id": evidence["authorization_id"],
        "request_id": request_id,
    }
    if a11_record.digest_sha256 != _canonical_digest(expected_a11):
        raise ConflictError("A11 A8 authorization ledger does not bind this exact request, Snapshot and authorization")

    execution = ExecutionGovernanceStore(database)
    authorization = execution.get_authorization(evidence["authorization_id"])
    intent = execution.get_intent(evidence["intent_id"])
    if (
        authorization.project_id != project_id
        or intent.project_id != project_id
        or authorization.snapshot_id != snapshot_id
        or authorization.snapshot_digest_sha256 != snapshot_digest
        or intent.snapshot_id != snapshot_id
        or intent.approved_snapshot_digest != snapshot_digest
        or intent.authorization_id != evidence["authorization_id"]
    ):
        raise ConflictError("A11 authorization and dispatch intent do not belong to the exact project Snapshot")

    verification = DesignStandardStore(database).get_execution_verification(
        verification_id=evidence["verification_id"]
    )
    if (
        verification["snapshot_id"] != snapshot_id
        or verification["snapshot_digest"] != snapshot_digest
        or verification["authorization_id"] != evidence["authorization_id"]
        or verification["intent_id"] != evidence["intent_id"]
    ):
        raise ConflictError("A11 persisted verification does not match the exact execution scope")
    verified_by = verification["verified_by"]
    accepted_by = acceptor_principal.principal_id
    if verified_by == accepted_by:
        raise ConflictError("A11 acceptance principal must differ from the persisted execution verifier")

    verification_evidence = verification["evidence"]
    qcid = verification_evidence.get("qcid") if isinstance(verification_evidence, dict) else None
    if not isinstance(qcid, dict):
        raise ConflictError("A11 persisted verification has no independent QCID evidence")
    for field in ("assessment_id", "artifact_digest", "verifier_id"):
        if not isinstance(qcid.get(field), str) or not qcid[field].strip():
            raise ConflictError(f"A11 persisted QCID {field} is missing")
    if not re.fullmatch(r"[0-9a-f]{64}", qcid["artifact_digest"]):
        raise ConflictError("A11 persisted QCID digest is invalid")
    if qcid.get("artifact_ref") != f"cayu-evidence:{evidence['intent_id']}":
        raise ConflictError("A11 persisted QCID does not identify the exact dispatch intent")
    if qcid["verifier_id"].strip() in {verified_by, accepted_by}:
        raise ConflictError("A11 QCID verifier must differ from both the design verifier and SCC acceptor")
    from .quality_director import QualityDirectorStore
    QualityDirectorStore(database).require_independent_pass(
        assessment_id=qcid["assessment_id"],
        project_id=project_id,
        artifact_ref=qcid["artifact_ref"],
        artifact_digest=qcid["artifact_digest"],
        verifier_id=qcid["verifier_id"].strip(),
    )

    expected_acceptance_evidence = {
        "verification_id": evidence["verification_id"],
        "authorization_id": evidence["authorization_id"],
        "intent_id": evidence["intent_id"],
        "snapshot_id": snapshot_id,
        "snapshot_digest": snapshot_digest,
        "qcid_assessment_id": qcid["assessment_id"],
        "qcid_artifact_digest": qcid["artifact_digest"],
        "qcid_verifier_id": qcid["verifier_id"].strip(),
        "qcid_artifact_ref": qcid["artifact_ref"],
        "verification_evidence_digest": _canonical_digest(verification_evidence),
        "verified_by": verified_by,
    }
    if evidence != expected_acceptance_evidence:
        raise ConflictError("Route A acceptance evidence does not bind the exact persisted verification and QCID")
    return True


def finalize_route_a_acceptance(
    *,
    database: str,
    snapshot_id: str,
    snapshot_digest: str,
    acceptance_id: str,
    acceptor_principal: AuthenticatedPrincipal,
) -> RouteAA11Acceptance:
    """Resolve Route A request scope from persisted A11 evidence after HTTP acceptance.

    The client does not supply project_id, request_id, authorization_id or
    intent_id. Those values are recovered from immutable SCC records and then
    cross-checked by finalize_route_a_execution().
    """
    if not isinstance(acceptor_principal, AuthenticatedPrincipal):
        raise AuthorizationError("A11 finalization requires a trusted authenticated SCC-acceptor principal")
    if "design:accept" not in acceptor_principal.permissions:
        raise AuthorizationError("A11 acceptor principal lacks design:accept permission")
    design = DesignStandardStore(database)
    # This finalizer is specific to Route A; other route acceptance remains
    # governed by its own existing lifecycle contract.
    from contextlib import closing
    import sqlite3
    with closing(sqlite3.connect(database)) as conn:
        conn.row_factory = sqlite3.Row
        snapshot_row = conn.execute(
            "SELECT project_id,route,digest FROM design_snapshots WHERE snapshot_id=?",
            (snapshot_id,),
        ).fetchone()
    if snapshot_row is None or snapshot_row["digest"] != snapshot_digest:
        raise ConflictError("accepted Snapshot does not exist with the exact persisted digest")
    if snapshot_row["route"] != "A":
        return None
    acceptance = design.get_acceptance(acceptance_id=acceptance_id)
    if (
        acceptance["snapshot_id"] != snapshot_id
        or acceptance["snapshot_digest"] != snapshot_digest
        or acceptance["result"] != "ACCEPTED"
        or acceptance["accepted_by"] != acceptor_principal.principal_id
    ):
        raise ConflictError("HTTP acceptance readback does not match the authenticated acceptor and Snapshot")
    evidence = acceptance["evidence"]
    required = {"authorization_id", "intent_id", "verification_id"}
    if not isinstance(evidence, dict) or not required.issubset(evidence):
        raise ValidationError("persisted acceptance evidence lacks A11 execution references")

    # A11 is the authoritative bridge from Snapshot/authorization to the
    # original Route A request. Resolve it from canonical phase evidence.
    matches = []
    with closing(sqlite3.connect(database)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT project_id,evidence_json,evidence_digest,status FROM design_phase_evidence "
            "WHERE route='A' AND phase=7"
        ).fetchall()
    for row in rows:
        try:
            a11 = json.loads(row["evidence_json"])
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        if (
            row["status"] == "READY"
            and row["evidence_digest"] == _canonical_digest(a11)
            and a11.get("snapshot_id") == snapshot_id
            and a11.get("snapshot_digest") == snapshot_digest
            and a11.get("authorization_id") == evidence["authorization_id"]
            and isinstance(a11.get("request_id"), str)
            and a11["request_id"].strip()
        ):
            matches.append((row["project_id"], a11["request_id"]))
    if len(matches) != 1:
        raise ConflictError("A11 cannot resolve a unique project/request from persisted A11 evidence")
    project_id, request_id = matches[0]
    return finalize_route_a_execution(
        database=database,
        project_id=project_id,
        request_id=request_id,
        snapshot_id=snapshot_id,
        snapshot_digest=snapshot_digest,
        authorization_id=evidence["authorization_id"],
        intent_id=evidence["intent_id"],
        verification_id=evidence["verification_id"],
        acceptance_id=acceptance_id,
        acceptor_principal=acceptor_principal,
    )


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
    verifier_principal: AuthenticatedPrincipal,
    acceptor_principal: AuthenticatedPrincipal,
) -> RouteAA11Acceptance:
    """Verify and accept an already completed dispatch; never dispatch or authorize.

    Each durable step is replayable. Existing records are reused only when their
    immutable identity and evidence match; conflicts fail closed.

    Actor values must be AuthenticatedPrincipal instances produced by the host's
    trusted principal resolver. Constructing these DTOs from request/body strings
    is not authentication and is not an acceptable application integration.
    """
    required = {
        "database": database, "project_id": project_id, "request_id": request_id,
        "snapshot_id": snapshot_id, "snapshot_digest": snapshot_digest,
        "authorization_id": authorization_id, "intent_id": intent_id,
    }
    for name, value in required.items():
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"{name} is required")
    if not re.fullmatch(r"[0-9a-f]{64}", snapshot_digest):
        raise ValidationError("snapshot_digest must be a lowercase SHA-256 hex digest")
    if not isinstance(verification_evidence, dict) or not verification_evidence:
        raise ValidationError("verification_evidence is required")
    if not isinstance(verifier_principal, AuthenticatedPrincipal):
        raise AuthorizationError("A11 requires a trusted authenticated execution-verifier principal")
    if not isinstance(acceptor_principal, AuthenticatedPrincipal):
        raise AuthorizationError("A11 requires a trusted authenticated SCC-acceptor principal")
    if "design:verify" not in verifier_principal.permissions:
        raise AuthorizationError("A11 verifier principal lacks design:verify permission")
    if "design:accept" not in acceptor_principal.permissions:
        raise AuthorizationError("A11 acceptor principal lacks design:accept permission")
    verified_by = verifier_principal.principal_id
    accepted_by = acceptor_principal.principal_id
    # Reject role collapse before validating supporting QCID payload.
    if verified_by == accepted_by:
        raise ConflictError("A11 acceptance principal must differ from the execution verifier")

    qcid = verification_evidence.get("qcid")
    if not isinstance(qcid, dict):
        raise ValidationError("A11 requires an independent QCID record")
    for field in ("assessment_id", "artifact_digest", "verifier_id"):
        if not isinstance(qcid.get(field), str) or not qcid[field].strip():
            raise ValidationError(f"A11 QCID {field} is required")
    if not re.fullmatch(r"[0-9a-f]{64}", qcid["artifact_digest"]):
        raise ValidationError("A11 QCID artifact_digest must be a lowercase SHA-256 hex digest")
    if qcid.get("artifact_ref") != f"cayu-evidence:{intent_id}":
        raise ConflictError("A11 QCID artifact_ref must identify the exact dispatch intent")
    if qcid["verifier_id"].strip() == verified_by:
        raise ConflictError("A11 design verifier must differ from the independent QCID verifier")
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
        "qcid_artifact_digest": qcid["artifact_digest"],
        "qcid_verifier_id": qcid["verifier_id"].strip(),
        "qcid_artifact_ref": qcid["artifact_ref"],
        "verification_evidence_digest": _canonical_digest(verification_evidence),
        "verified_by": verified_by,
    }
    acceptance_id = design.accept(
        snapshot_id=snapshot_id, snapshot_digest=snapshot_digest,
        result="ACCEPTED", evidence=acceptance_evidence, accepted_by=accepted_by,
    )

    # Read back both immutable decisions from the canonical SQLite store.
    # A returned ID alone is not sufficient evidence that the exact actor and
    # evidence payload survived persistence or an idempotent replay.
    persisted_verification = design.get_execution_verification(
        verification_id=verification_id
    )
    if (
        persisted_verification["snapshot_id"] != snapshot_id
        or persisted_verification["snapshot_digest"] != snapshot_digest
        or persisted_verification["authorization_id"] != authorization_id
        or persisted_verification["intent_id"] != intent_id
        or persisted_verification["verified_by"] != verified_by
        or persisted_verification["evidence"] != verification_evidence
    ):
        raise ConflictError("A11 persisted verification readback does not match the exact execution evidence")

    persisted_acceptance = design.get_acceptance(acceptance_id=acceptance_id)
    if (
        persisted_acceptance["snapshot_id"] != snapshot_id
        or persisted_acceptance["snapshot_digest"] != snapshot_digest
        or persisted_acceptance["result"] != "ACCEPTED"
        or persisted_acceptance["accepted_by"] != accepted_by
        or persisted_acceptance["evidence"] != acceptance_evidence
    ):
        raise ConflictError("A11 persisted acceptance readback does not match the exact independent decision")

    # DesignStandard phase indexes are zero-based: phase 10 is canonical A11;
    # phase 11 is reserved for A12 continuity.
    phase_evidence_id = design.record_phase(
        project_id=project_id, route="A", phase=10, status="READY",
        evidence={
            "request_id": request_id,
            "snapshot_id": snapshot_id,
            "snapshot_digest": snapshot_digest,
            "acceptance_id": acceptance_id,
        },
        recorded_by=accepted_by,
        a11_governance_finalization=True,
    )

    phase_payload = {
        "project_id": project_id, "request_id": request_id,
        "phase_id": "A11", "snapshot_id": snapshot_id,
        "snapshot_digest": snapshot_digest, "authorization_id": authorization_id,
        "intent_id": intent_id, "verification_id": verification_id,
        "acceptance_id": acceptance_id, "phase_evidence_id": phase_evidence_id,
    }
    phase_digest = _canonical_digest(phase_payload)
    # Only this coordinator may persist A11 after the exact execution, QCID,
    # verification and SCC acceptance checks above have succeeded. The public
    # ledger.accept() deliberately rejects A11 to prevent digest-only bypass.
    ledger._accept_verified(
        project_id=project_id, request_id=request_id, phase_id="A11",
        digest_sha256=phase_digest, decided_by=accepted_by,
    )
    return RouteAA11Acceptance(
        verification_id=verification_id, acceptance_id=acceptance_id,
        phase_evidence_id=phase_evidence_id, phase_digest_sha256=phase_digest,
    )


@dataclass(frozen=True)
class RouteAA12Continuity:
    continuity_decision: str
    phase_evidence_id: str
    phase_digest_sha256: str


def finalize_route_a_continuity(
    *,
    database: str,
    project_id: str,
    request_id: str,
    continuity_decision: str,
    evidence_refs: list[str],
    actor_principal: AuthenticatedPrincipal,
) -> RouteAA12Continuity:
    """Close A12 from the immutable A11 acceptance; never reauthorize or redispatch."""
    if not isinstance(actor_principal, AuthenticatedPrincipal):
        raise AuthorizationError("A12 requires a trusted authenticated continuity principal")
    if not ({"lifecycle:continue", "lifecycle:replan"} & set(actor_principal.permissions)):
        raise AuthorizationError("A12 principal lacks lifecycle:continue or lifecycle:replan permission")
    if continuity_decision not in {"CONTINUE", "REPLAN", "CLOSE"}:
        raise ValidationError("A12 continuity_decision must be CONTINUE, REPLAN or CLOSE")
    if not isinstance(evidence_refs, list) or not evidence_refs or any(
        not isinstance(item, str) or not item.strip() for item in evidence_refs
    ):
        raise ValidationError("A12 evidence_refs must be a non-empty list of references")
    if any(not isinstance(value, str) or not value.strip()
           for value in (database, project_id, request_id)):
        raise ValidationError("A12 database, project_id and request_id are required")

    ledger = SQLiteRouteALedger(database)
    accepted_a11 = ledger.get(
        project_id=project_id, request_id=request_id, phase_id="A11"
    )
    if accepted_a11 is None or accepted_a11.state != "ACCEPTED":
        raise ConflictError("A12 requires the accepted A11 QCID and SCC acceptance record")
    evidence = {
        "request_id": request_id,
        "continuity_decision": continuity_decision,
        "evidence_refs": list(evidence_refs),
        "previous_phase_digest": accepted_a11.digest_sha256,
    }
    design = DesignStandardStore(database)
    phase_evidence_id = design.record_phase(
        project_id=project_id,
        route="A",
        phase=11,
        status="READY",
        evidence=evidence,
        recorded_by=actor_principal.principal_id,
        a12_governance_finalization=True,
    )
    phase_payload = {
        "project_id": project_id,
        "request_id": request_id,
        "phase_id": "A12",
        "continuity_decision": continuity_decision,
        "evidence_refs": list(evidence_refs),
        "previous_phase_digest": accepted_a11.digest_sha256,
        "phase_evidence_id": phase_evidence_id,
    }
    phase_digest = _canonical_digest(phase_payload)
    ledger._accept_verified(
        project_id=project_id,
        request_id=request_id,
        phase_id="A12",
        digest_sha256=phase_digest,
        decided_by=actor_principal.principal_id,
    )
    return RouteAA12Continuity(
        continuity_decision=continuity_decision,
        phase_evidence_id=phase_evidence_id,
        phase_digest_sha256=phase_digest,
    )
