"""Persistent ledger for the twelve canonical Route A phases (A1..A12).

This ledger is deliberately separate from:
  - the twelve Route A contract slots A1..A12 (LifecycleGovernanceService;
    A1..A7 dossier/review, A8 authorization, A9 dispatch, A10 results, A11 QCID/acceptance, A12 continuity),
  - the human decision ledger (SQLiteGovernanceStore.record_decision/authorize_transition).

The canonical phases and the historical contracts are different identities:
see docs/ROUTE-A-PHASE-CONTRACT-MAPPING.md. A canonical phase may require
evidence from one or more historical contracts and supporting services; a
historical contract may contribute evidence to more than one canonical phase.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

ROUTE_A = "ROUTE_A"
ROUTE_A_PHASE_IDS = tuple(f"A{i}" for i in range(1, 13))

# Canonical phase -> historical contracts and supporting evidence that
# may satisfy it. This is the versioned correspondence matrix. It is NOT an
# ordinal equivalence. Extend only with explicit evidence requirements.
ROUTE_A_PHASE_CONTRACTS: dict[str, tuple[str, ...]] = {
    "A1": (),  # reception: no historical contract; intake record is the evidence
    "A2": ("A1",),  # discovery: historical A1 preliminary study
    "A3": ("A2",),  # prefactibility: historical A2 preinvestment
    "A4": ("A2",),  # prefactibility: historical preinvestment evidence
    "A5": ("A4",),  # feasibility: historical feasibility dossier
    "A6": (),  # investment decision: explicit SCC decision
    "A7": ("A3",),  # definition/planning: historical product blueprint
    "A8": (),  # security/integration/tests: DesignStandard evidence
    "A9": (),  # formal design review: DesignStandard review
    "A10": (),  # baseline: DesignStandard freeze_baseline
    "A11": (),  # execution authorization: ExecutionGovernanceStore
    "A12": (),  # verification/acceptance/operation: readback + QCID + SCC acceptance
}


@dataclass(frozen=True)
class RouteAPhaseRecord:
    project_id: str
    request_id: str
    phase_id: str
    route: str
    state: str
    digest_sha256: str
    decided_by: str
    decided_at: str


class RouteALedgerError(RuntimeError):
    """Raised when a Route A phase transition violates the canonical sequence."""


class SQLiteRouteALedger:
    """Durable ledger for the twelve canonical Route A phases."""

    def __init__(self, database: str) -> None:
        self._database = str(database)
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._database, timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS route_a_phase_records (
                    project_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    phase_id TEXT NOT NULL,
                    route TEXT NOT NULL CHECK(route = 'ROUTE_A'),
                    state TEXT NOT NULL CHECK(state IN ('PENDING','ACCEPTED','REJECTED')),
                    digest_sha256 TEXT NOT NULL,
                    decided_by TEXT NOT NULL,
                    decided_at TEXT NOT NULL,
                    PRIMARY KEY (project_id, request_id, phase_id)
                )
                """
            )
            conn.commit()

    def _phase_index(self, phase_id: str) -> int:
        if phase_id not in ROUTE_A_PHASE_IDS:
            raise RouteALedgerError(f"Unknown Route A phase: {phase_id}")
        return ROUTE_A_PHASE_IDS.index(phase_id)

    def previous_phase(self, phase_id: str) -> str | None:
        index = self._phase_index(phase_id)
        if index == 0:
            return None
        return ROUTE_A_PHASE_IDS[index - 1]

    def get(self, *, project_id: str, request_id: str, phase_id: str) -> RouteAPhaseRecord | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM route_a_phase_records WHERE project_id=? AND request_id=? AND phase_id=?",
                (project_id, request_id, phase_id),
            ).fetchone()
        if row is None:
            return None
        return RouteAPhaseRecord(**dict(row))

    def accept(
        self, *, project_id: str, request_id: str, phase_id: str,
        digest_sha256: str, decided_by: str,
    ) -> RouteAPhaseRecord:
        phase_index = self._phase_index(phase_id)
        if phase_index <= 11:
            raise RouteALedgerError(
                f"{phase_id} must be accepted through its evidence-bound governance gate"
            )
        return self._accept_verified(
            project_id=project_id, request_id=request_id, phase_id=phase_id,
            digest_sha256=digest_sha256, decided_by=decided_by,
        )

    def _accept_verified(
        self, *, project_id: str, request_id: str, phase_id: str,
        digest_sha256: str, decided_by: str,
    ) -> RouteAPhaseRecord:
        phase_index = self._phase_index(phase_id)
        for name, value in (
            ("project_id", project_id), ("request_id", request_id),
            ("decided_by", decided_by),
        ):
            if not isinstance(value, str) or not value.strip():
                raise RouteALedgerError(f"{name} must be a non-empty string")
        if not isinstance(digest_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", digest_sha256):
            raise RouteALedgerError("digest_sha256 must be a lowercase SHA-256 hex digest")
        previous = ROUTE_A_PHASE_IDS[phase_index - 1] if phase_index else None
        with self._connect() as conn:
            # Serialize predecessor validation and immutable insertion.
            conn.execute("BEGIN IMMEDIATE")
            if previous is not None:
                prior_phase = conn.execute(
                    "SELECT state FROM route_a_phase_records "
                    "WHERE project_id=? AND request_id=? AND phase_id=?",
                    (project_id, request_id, previous),
                ).fetchone()
                if prior_phase is None or prior_phase["state"] != "ACCEPTED":
                    raise RouteALedgerError(
                        f"Route A phase {phase_id} requires {previous} to be ACCEPTED first"
                    )
            prior = conn.execute(
                "SELECT * FROM route_a_phase_records WHERE project_id=? AND request_id=? AND phase_id=?",
                (project_id, request_id, phase_id),
            ).fetchone()
            if prior is not None:
                if (prior["state"] == "ACCEPTED"
                        and prior["digest_sha256"] == digest_sha256
                        and prior["decided_by"] == decided_by):
                    conn.commit()
                    return RouteAPhaseRecord(**dict(prior))
                raise RouteALedgerError(f"Route A phase {phase_id} already has an immutable decision")
            decided_at = datetime.now(timezone.utc).isoformat()
            conn.execute(
                "INSERT INTO route_a_phase_records "
                "(project_id, request_id, phase_id, route, state, digest_sha256, decided_by, decided_at) "
                "VALUES (?, ?, ?, 'ROUTE_A', 'ACCEPTED', ?, ?, ?)",
                (project_id, request_id, phase_id, digest_sha256, decided_by, decided_at),
            )
            conn.commit()
        return RouteAPhaseRecord(
            project_id=project_id,
            request_id=request_id,
            phase_id=phase_id,
            route=ROUTE_A,
            state="ACCEPTED",
            digest_sha256=digest_sha256,
            decided_by=decided_by,
            decided_at=decided_at,
        )

    def accept_authorization_phase(
        self, *, project_id: str, request_id: str, digest_sha256: str,
        decided_by: str, snapshot_id: str, snapshot_digest: str,
        authorization_id: str,
    ) -> RouteAPhaseRecord:
        """Persist and accept A8 only against the exact active SCC authorization."""
        import hashlib
        import json
        from datetime import datetime, timezone
        for name, value in (("snapshot_id", snapshot_id), ("authorization_id", authorization_id),
                            ("project_id", project_id), ("request_id", request_id),
                            ("decided_by", decided_by)):
            if not isinstance(value, str) or not value.strip():
                raise RouteALedgerError(f"{name} must be a non-empty string")
        for name, value in (("snapshot_digest", snapshot_digest), ("digest_sha256", digest_sha256)):
            if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
                raise RouteALedgerError(f"{name} must be a lowercase SHA-256 hex digest")
        evidence = {
            "snapshot_id": snapshot_id,
            "snapshot_digest": snapshot_digest,
            "authorization_id": authorization_id,
            "request_id": request_id,
        }
        canonical = json.dumps(evidence, ensure_ascii=False, sort_keys=True,
                               separators=(",", ":"), allow_nan=False)
        expected_digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        if digest_sha256 != expected_digest:
            raise RouteALedgerError("A8 digest does not match its canonical authorization evidence")
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            auth = conn.execute(
                "SELECT project_id,decision,revoked_at,expires_at,snapshot_id,snapshot_digest_sha256 "
                "FROM execution_authorizations WHERE authorization_id=?",
                (authorization_id,),
            ).fetchone()
            if auth is None or auth["project_id"] != project_id or auth["decision"] != "ALLOW" or auth["revoked_at"] is not None:
                raise RouteALedgerError("A8 requires an active ALLOW authorization for this project")
            try:
                expiry = datetime.fromisoformat(auth["expires_at"].replace("Z", "+00:00"))
            except (TypeError, ValueError):
                raise RouteALedgerError("A8 authorization expiry is invalid") from None
            if expiry.tzinfo is None or expiry <= datetime.now(timezone.utc):
                raise RouteALedgerError("A8 authorization is expired or has no timezone")
            if auth["snapshot_id"] != snapshot_id or auth["snapshot_digest_sha256"] != snapshot_digest:
                raise RouteALedgerError("A8 authorization does not match the exact Snapshot")
            prior = conn.execute(
                "SELECT evidence_digest,evidence_json,status FROM design_phase_evidence "
                "WHERE project_id=? AND route='A' AND phase=7",
                (project_id,),
            ).fetchone()
            if prior is not None:
                if prior["status"] != "READY" or prior["evidence_digest"] != expected_digest or prior["evidence_json"] != canonical:
                    raise RouteALedgerError("A8 already has different immutable authorization evidence")
            else:
                conn.execute(
                    "INSERT INTO design_phase_evidence "
                    "(evidence_id,project_id,route,phase,status,evidence_json,evidence_digest,recorded_by,created_at) "
                    "VALUES(?,?,'A',7,'READY',?,?,?,?)",
                    (f"route-a-a8-{authorization_id}", project_id, canonical, expected_digest,
                     decided_by, datetime.now(timezone.utc).isoformat()),
                )
            conn.commit()
        return self._accept_verified(
            project_id=project_id, request_id=request_id, phase_id="A8",
            digest_sha256=expected_digest, decided_by=decided_by,
        )

    def accept_design_phase(
        self, *, project_id: str, request_id: str, phase_id: str,
        digest_sha256: str, decided_by: str,
    ) -> RouteAPhaseRecord:
        """Accept canonical A1..A10 only when bound to persisted DesignStandard evidence.

        DesignStandard phase indexes are zero-based (0..9); canonical Route A
        identifiers are one-based (A1..A10). This method deliberately requires
        both stores to share the same SQLite database and refuses orphan digests.
        """
        index = self._phase_index(phase_id)
        if index > 9:
            raise RouteALedgerError("accept_design_phase only supports canonical A1..A7, A9 and A10")
        if index == 8:
            from .execution_governance import ExecutionGovernanceStore
            required = {
                "authorization_id", "intent_id", "task_id", "runtime_name",
                "runtime_execution_id", "request_digest", "executor_id",
                "fencing_token", "evidence_refs",
            }
            if not required.issubset(evidence):
                raise RouteALedgerError("A9 dispatch evidence is incomplete")
            governance = ExecutionGovernanceStore(self._database)
            authorization = governance.get_authorization(evidence["authorization_id"])
            intent = governance.get_intent(evidence["intent_id"])
            if (
                intent.state != "SUCCEEDED"
                or intent.project_id != project_id
                or intent.authorization_id != authorization.authorization_id
                or intent.task_id != evidence["task_id"]
                or intent.runtime_name != "cayu"
                or intent.runtime_name != evidence["runtime_name"]
                or intent.runtime_execution_id != evidence["runtime_execution_id"]
                or intent.request_digest != evidence["request_digest"]
                or intent.fencing_token != evidence["fencing_token"]
                or intent.submission_worker_id != evidence["executor_id"]
                or authorization.project_id != project_id
                or authorization.snapshot_id != auth_payload.get("snapshot_id")
                or authorization.snapshot_digest_sha256 != auth_payload.get("snapshot_digest")
                or authorization.decision != "ALLOW"
                or authorization.revoked_at is not None
            ):
                raise RouteALedgerError("A9 dispatch evidence does not match the completed CAYU intent and SCC authorization")
            auth_phase = self.get(
                project_id=project_id, request_id=request_id, phase_id="A8"
            )
            if auth_phase is None or auth_phase.state != "ACCEPTED":
                raise RouteALedgerError("A9 requires the accepted A8 authorization")
            with self._connect() as conn:
                auth_evidence = conn.execute(
                    "SELECT evidence_json FROM design_phase_evidence "
                    "WHERE project_id=? AND route='A' AND phase=7",
                    (project_id,),
                ).fetchone()
            if auth_evidence is None:
                raise RouteALedgerError("A9 cannot resolve persisted A8 authorization evidence")
            auth_payload = json.loads(auth_evidence["evidence_json"])
            if auth_payload.get("authorization_id") != authorization.authorization_id:
                raise RouteALedgerError("A9 authorization differs from the exact A8 authorization")
        elif index == 9:
            required = {
                "verification_id", "authorization_id", "intent_id", "snapshot_id",
                "snapshot_digest", "receipt_ref", "evidence_digest", "evidence_refs",
            }
            if not required.issubset(evidence):
                raise RouteALedgerError("A10 results/evidence record is incomplete")
            from .design_standard import DesignStandardStore
            verification = DesignStandardStore(self._database).get_execution_verification(
                verification_id=evidence["verification_id"]
            )
            verified_evidence = verification.get("evidence")
            if (
                verification.get("authorization_id") != evidence["authorization_id"]
                or verification.get("intent_id") != evidence["intent_id"]
                or verification.get("snapshot_id") != evidence["snapshot_id"]
                or verification.get("snapshot_digest") != evidence["snapshot_digest"]
                or not isinstance(verified_evidence, dict)
                or verified_evidence.get("receipt_ref") != evidence["receipt_ref"]
                or verified_evidence.get("evidence_digest") != evidence["evidence_digest"]
                or not isinstance(evidence["evidence_digest"], str)
                or not re.fullmatch(r"sha256:[0-9a-f]{64}", evidence["evidence_digest"])
            ):
                raise RouteALedgerError("A10 evidence does not match the persisted SCC execution verification and receipt")
            a9 = self.get(project_id=project_id, request_id=request_id, phase_id="A9")
            if a9 is None or a9.state != "ACCEPTED":
                raise RouteALedgerError("A10 requires the accepted A9 dispatch/execution record")
        return self._accept_verified(
            project_id=project_id, request_id=request_id, phase_id=phase_id,
            digest_sha256=digest_sha256, decided_by=decided_by,
        )

    def list_for_request(self, *, project_id: str, request_id: str) -> list[RouteAPhaseRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM route_a_phase_records
                WHERE project_id=? AND request_id=?
                ORDER BY CAST(SUBSTR(phase_id, 2) AS INTEGER)
                """,
                (project_id, request_id),
            ).fetchall()
        return [RouteAPhaseRecord(**dict(row)) for row in rows]

    def assert_ready_for_execution(self, *, project_id: str, request_id: str) -> None:
        """A8 (Snapshot and execution authorization) requires A1..A7 ACCEPTED."""
        accepted = {
            record.phase_id
            for record in self.list_for_request(project_id=project_id, request_id=request_id)
            if record.state == "ACCEPTED"
        }
        missing = [phase for phase in ROUTE_A_PHASE_IDS[:7] if phase not in accepted]
        if missing:
            raise RouteALedgerError(
                "Route A A8 authorization requires A1..A7 ACCEPTED; missing: "
                + ", ".join(missing)
            )
