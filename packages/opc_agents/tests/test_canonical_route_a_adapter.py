from __future__ import annotations

import pytest

from opc_agents.canonical_route_a_adapter import (
    CanonicalRouteAAdapterError,
    CanonicalRouteAEvidence,
    adapt_canonical_route_a_phase,
    canonical_route_a_bindings,
    link_canonical_route_a_chain,
    resolve_canonical_route_a_decision,
    validate_canonical_route_a_chain,
)
from opc_agents.phase_identity import canonical_route_a
from opc_agents.governance_gate import Principal, SQLiteGovernanceStore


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



def test_a6_resolves_exact_canonical_human_decision_from_scc_store(tmp_path) -> None:
    principals = {
        "reviewer": Principal(
            "human:reviewer", "HUMAN",
            frozenset({"scc.governance.approve", "scc.governance.transition"}),
            frozenset({"PRJ-1"}),
        )
    }
    store = SQLiteGovernanceStore(
        tmp_path / "scc-governance.sqlite3",
        lambda credential: principals.get(credential),
    )
    identity = canonical_route_a(6)
    store.record_decision(
        credential="reviewer",
        decision_id="DEC-A6-1",
        idempotency_key="IDEM-A6-1",
        project_id="PRJ-1",
        request_id="REQ-1",
        route="A",
        stage=6,
        dossier_digest_sha256="c" * 64,
        decision="APPROVED",
        rationale="Human SCC approval for the exact feasibility dossier.",
        phase_id=identity.phase_id,
        sequence_id=identity.sequence_id,
    )

    adapted = resolve_canonical_route_a_decision(
        store,
        credential="reviewer",
        decision_id="DEC-A6-1",
        project_id="PRJ-1",
        request_id="REQ-1",
        dossier_digest_sha256="c" * 64,
    )
    assert adapted.phase_id == identity.phase_id
    assert adapted.evidence_digest == "c" * 64


def test_a6_scc_resolution_rejects_wrong_digest_and_unauthorized_principal(tmp_path) -> None:
    principals = {
        "reviewer": Principal(
            "human:reviewer", "HUMAN",
            frozenset({"scc.governance.approve", "scc.governance.transition"}),
            frozenset({"PRJ-1"}),
        ),
        "agent": Principal(
            "agent:planner", "AGENT",
            frozenset({"scc.governance.transition"}),
            frozenset({"PRJ-1"}),
        ),
    }
    store = SQLiteGovernanceStore(
        tmp_path / "scc-governance.sqlite3",
        lambda credential: principals.get(credential),
    )
    identity = canonical_route_a(6)
    store.record_decision(
        credential="reviewer",
        decision_id="DEC-A6-2",
        idempotency_key="IDEM-A6-2",
        project_id="PRJ-1",
        request_id="REQ-1",
        route="A",
        stage=6,
        dossier_digest_sha256="d" * 64,
        decision="APPROVED",
        rationale="Human SCC approval.",
        phase_id=identity.phase_id,
        sequence_id=identity.sequence_id,
    )

    with pytest.raises(CanonicalRouteAAdapterError, match="authoritative decision resolution"):
        resolve_canonical_route_a_decision(
            store, credential="reviewer", decision_id="DEC-A6-2",
            project_id="PRJ-1", request_id="REQ-1",
            dossier_digest_sha256="e" * 64,
        )
    with pytest.raises(CanonicalRouteAAdapterError, match="authoritative decision resolution"):
        resolve_canonical_route_a_decision(
            store, credential="agent", decision_id="DEC-A6-2",
            project_id="PRJ-1", request_id="REQ-1",
            dossier_digest_sha256="d" * 64,
        )



def _chain(project_id: str = "PRJ-1", request_id: str = "REQ-1"):
    phases = tuple(
        CanonicalRouteAEvidence(
            project_id=project_id, request_id=request_id, stage=stage,
            phase_id=canonical_route_a(stage).phase_id,
            source_contract=canonical_route_a_bindings()[stage - 1].source_contract,
            evidence_digest=f"{stage:x}" * 64,
            evidence={"stage": stage},
        )
        for stage in range(1, 8)
    )
    return link_canonical_route_a_chain(phases)


def test_a1_a7_chain_requires_complete_order_and_common_scope() -> None:
    phases = _chain()
    assert validate_canonical_route_a_chain(phases) == phases

    with pytest.raises(CanonicalRouteAAdapterError, match="complete and ordered"):
        validate_canonical_route_a_chain((phases[1], phases[0], *phases[2:]))

    changed_scope = (*phases[:4], CanonicalRouteAEvidence(
        project_id="PRJ-OTHER", request_id="REQ-1", stage=5,
        phase_id=canonical_route_a(5).phase_id,
        source_contract=canonical_route_a_bindings()[4].source_contract,
        evidence_digest="5" * 64, evidence={"stage": 5},
    ), *phases[5:])
    with pytest.raises(CanonicalRouteAAdapterError, match="scope or canonical identity"):
        validate_canonical_route_a_chain(changed_scope)


def test_a1_a7_chain_rejects_unassigned_project_scope() -> None:
    with pytest.raises(CanonicalRouteAAdapterError, match="project scope must be bound"):
        validate_canonical_route_a_chain(_chain(project_id="UNASSIGNED"))


def test_a1_a7_chain_rejects_missing_or_mismatched_predecessor_digest() -> None:
    phases = _chain()
    missing_link = (*phases[:3], CanonicalRouteAEvidence(
        project_id=phases[3].project_id, request_id=phases[3].request_id,
        stage=4, phase_id=phases[3].phase_id, source_contract=phases[3].source_contract,
        evidence_digest=phases[3].evidence_digest, evidence=phases[3].evidence,
    ), *phases[4:])
    with pytest.raises(CanonicalRouteAAdapterError, match="predecessor evidence digest"):
        validate_canonical_route_a_chain(missing_link)

    wrong_link = (*phases[:4], CanonicalRouteAEvidence(
        project_id=phases[4].project_id, request_id=phases[4].request_id,
        stage=5, phase_id=phases[4].phase_id, source_contract=phases[4].source_contract,
        evidence_digest=phases[4].evidence_digest, evidence=phases[4].evidence,
        predecessor_evidence_digest="f" * 64,
    ), *phases[5:])
    with pytest.raises(CanonicalRouteAAdapterError, match="predecessor evidence digest"):
        validate_canonical_route_a_chain(wrong_link)
