from __future__ import annotations

import pytest

from opc_agents.canonical_route_a_adapter import (
    CanonicalRouteAAdapterError,
    adapt_canonical_route_a_phase,
    canonical_route_a_bindings,
)
from opc_agents.phase_identity import canonical_route_a


def test_canonical_a1_a7_have_explicit_semantic_bindings() -> None:
    bindings = canonical_route_a_bindings()
    assert [item.stage for item in bindings] == list(range(1, 8))
    assert [item.phase_id for item in bindings] == [
        canonical_route_a(stage).phase_id for stage in range(1, 8)
    ]
    assert len({item.source_contract for item in bindings}) == 7


def test_a1_accepts_only_durable_received_non_authorizing_intake() -> None:
    record = {
        "project_id": "PRJ-1", "request_id": "REQ-1",
        "payload_digest": "a" * 64, "status": "RECEIVED",
        "execution_authorized": False,
    }
    adapted = adapt_canonical_route_a_phase(1, record)
    assert adapted.phase_id == "route_a.canonical.a1.v1"
    assert adapted.evidence_digest == "a" * 64

    with pytest.raises(CanonicalRouteAAdapterError, match="execution_authorized=false"):
        adapt_canonical_route_a_phase(1, {**record, "execution_authorized": True})


def test_a6_requires_exact_approved_human_decision() -> None:
    decision = {
        "project_id": "PRJ-1", "request_id": "REQ-1",
        "dossier_digest_sha256": "b" * 64,
        "decision_id": "DEC-1", "actor_type": "HUMAN",
        "decision": "APPROVED",
    }
    adapted = adapt_canonical_route_a_phase(6, decision)
    assert adapted.evidence_digest == "b" * 64

    with pytest.raises(CanonicalRouteAAdapterError, match="human SCC decision"):
        adapt_canonical_route_a_phase(6, {**decision, "actor_type": "AGENT"})


def test_adapter_rejects_unsupported_or_ambiguous_stage() -> None:
    with pytest.raises(CanonicalRouteAAdapterError, match="stages 1 through 7"):
        adapt_canonical_route_a_phase(8, {})
    with pytest.raises(CanonicalRouteAAdapterError, match="stages 1 through 7"):
        adapt_canonical_route_a_phase(True, {})
    with pytest.raises(CanonicalRouteAAdapterError, match="unambiguous classified"):
        adapt_canonical_route_a_phase(2, object())



@pytest.mark.parametrize("digest", ["", "not-a-digest", "a" * 63, "g" * 64])
def test_a1_rejects_malformed_payload_digest(digest: str) -> None:
    record = {
        "project_id": "PRJ-1", "request_id": "REQ-1",
        "payload_digest": digest, "status": "RECEIVED",
        "execution_authorized": False,
    }
    with pytest.raises(CanonicalRouteAAdapterError, match="SHA-256"):
        adapt_canonical_route_a_phase(1, record)


def test_a1_rejects_missing_request_scope() -> None:
    record = {
        "project_id": "PRJ-1", "request_id": " ",
        "payload_digest": "a" * 64, "status": "RECEIVED",
        "execution_authorized": False,
    }
    with pytest.raises(CanonicalRouteAAdapterError, match="request_id"):
        adapt_canonical_route_a_phase(1, record)


def test_a6_rejects_malformed_dossier_digest() -> None:
    decision = {
        "project_id": "PRJ-1", "request_id": "REQ-1",
        "dossier_digest_sha256": "b" * 63,
        "decision_id": "DEC-1", "actor_type": "HUMAN",
        "decision": "APPROVED",
    }
    with pytest.raises(CanonicalRouteAAdapterError, match="SHA-256"):
        adapt_canonical_route_a_phase(6, decision)


def test_a6_rejects_missing_decision_identity() -> None:
    decision = {
        "project_id": "PRJ-1", "request_id": "REQ-1",
        "dossier_digest_sha256": "b" * 64,
        "decision_id": " ", "actor_type": "HUMAN",
        "decision": "APPROVED",
    }
    with pytest.raises(CanonicalRouteAAdapterError, match="decision_id"):
        adapt_canonical_route_a_phase(6, decision)
