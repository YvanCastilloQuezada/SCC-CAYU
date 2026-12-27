"""Persistent ledger for the twelve canonical Route A phases (A1..A12).

This ledger is deliberately separate from:
  - the historical lifecycle contracts A1..A10 (LifecycleGovernanceService),
  - the human decision ledger (SQLiteGovernanceStore.record_decision/authorize_transition).

The canonical phases and the historical contracts are different identities:
see docs/ROUTE-A-PHASE-CONTRACT-MAPPING.md. A canonical phase may require
evidence from one or more historical contracts and supporting services; a
historical contract may contribute evidence to more than one canonical phase.
"""
from __future__ import annotations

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
    "A4": ("A4",),  # feasibility: historical A4 feasibility
    "A5": (),  # investment decision: SCC decision, not a contract
    "A6": ("A3",),  # definition: historical A3 product blueprint
    "A7": ("A3",),  # UX/UI/architecture: historical A3 blueprint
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
        if phase_index <= 10:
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
        """Accept A11 only when its persisted DesignStandard phase binds the exact active authorization."""
        import sqlite3
        for name, value in (("snapshot_id", snapshot_id), ("authorization_id", authorization_id)):
            if not isinstance(value, str) or not value.strip():
                raise RouteALedgerError(f"{name} must be a non-empty string")
        if not isinstance(snapshot_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", snapshot_digest):
            raise RouteALedgerError("snapshot_digest must be a lowercase SHA-256 hex digest")
        if not isinstance(digest_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", digest_sha256):
            raise RouteALedgerError("digest_sha256 must be a lowercase SHA-256 hex digest")
        with self._connect() as conn:
            row = conn.execute(
                "SELECT status,evidence_json,evidence_digest FROM design_phase_evidence "
                "WHERE project_id=? AND route='A' AND phase=10",
                (project_id,),
            ).fetchone()
            if row is None or row["status"] != "READY":
                raise RouteALedgerError("A11 requires persisted READY DesignStandard authorization evidence")
            evidence = __import__("json").loads(row["evidence_json"])
            if row["evidence_digest"] != digest_sha256:
                raise RouteALedgerError("A11 digest does not match persisted authorization evidence")
            if (evidence.get("snapshot_id") != snapshot_id
                    or evidence.get("snapshot_digest") != snapshot_digest
                    or evidence.get("authorization_id") != authorization_id):
                raise RouteALedgerError("A11 evidence does not bind the exact Snapshot and authorization")
            auth = conn.execute(
                "SELECT project_id,decision,revoked_at,expires_at,snapshot_id,snapshot_digest_sha256 "
                "FROM execution_authorizations WHERE authorization_id=?",
                (authorization_id,),
            ).fetchone()
            if auth is None or auth["project_id"] != project_id or auth["decision"] != "ALLOW" or auth["revoked_at"] is not None:
                raise RouteALedgerError("A11 requires an active ALLOW authorization for this project")
            from datetime import datetime, timezone
            try:
                expiry = datetime.fromisoformat(auth["expires_at"].replace("Z", "+00:00"))
            except (TypeError, ValueError):
                raise RouteALedgerError("A11 authorization expiry is invalid") from None
            if expiry.tzinfo is None or expiry <= datetime.now(timezone.utc):
                raise RouteALedgerError("A11 authorization is expired or has no timezone")
            if auth["snapshot_id"] != snapshot_id or auth["snapshot_digest_sha256"] != snapshot_digest:
                raise RouteALedgerError("A11 authorization does not match the exact Snapshot")
        return self._accept_verified(
            project_id=project_id, request_id=request_id, phase_id="A11",
            digest_sha256=digest_sha256, decided_by=decided_by,
        )

    def accept_design_phase(
        self, *, project_id: str, request_id: str, phase_id: str,
        digest_sha256: str, decided_by: str,
    ) -> RouteAPhaseRecord:
        """Accept canonical A1..A7 only when bound to persisted DesignStandard evidence.

        DesignStandard phase indexes are zero-based (0..6); canonical Route A
        identifiers are one-based (A1..A7). This method deliberately requires
        both stores to share the same SQLite database and refuses orphan digests.
        """
        index = self._phase_index(phase_id)
        if index > 9:
            raise RouteALedgerError("accept_design_phase only supports canonical A1..A10")
        if not isinstance(digest_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", digest_sha256):
            raise RouteALedgerError("digest_sha256 must be a lowercase SHA-256 hex digest")
        with self._connect() as conn:
            row = conn.execute(
                "SELECT status,evidence_digest,recorded_by FROM design_phase_evidence "
                "WHERE project_id=? AND route='A' AND phase=?",
                (project_id, index),
            ).fetchone()
        if row is None:
            raise RouteALedgerError(f"{phase_id} requires persisted DesignStandard phase evidence")
        if row["status"] != "READY":
            raise RouteALedgerError(f"{phase_id} DesignStandard evidence must be READY")
        if row["evidence_digest"] != digest_sha256:
            raise RouteALedgerError(f"{phase_id} digest does not match persisted DesignStandard evidence")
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
        """A11 (execution authorization) requires A1..A10 ACCEPTED and A11 ACCEPTED."""
        accepted = {
            record.phase_id
            for record in self.list_for_request(project_id=project_id, request_id=request_id)
            if record.state == "ACCEPTED"
        }
        missing = [phase for phase in ROUTE_A_PHASE_IDS[:10] if phase not in accepted]
        if missing:
            raise RouteALedgerError(
                "Route A execution authorization requires A1..A10 ACCEPTED; missing: "
                + ", ".join(missing)
            )
