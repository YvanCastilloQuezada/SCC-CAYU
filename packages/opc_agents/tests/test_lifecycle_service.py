from dataclasses import dataclass

import pytest

from opc_agents.governance_gate import (
    GovernanceError, Principal, SQLiteGovernanceStore,
)
from opc_agents.lifecycle_service import (
    LifecycleContract, LifecycleGovernanceService, LifecycleServiceError,
    LifecyclePolicyDecision,
)


@dataclass(frozen=True)
class Dossier:
    project_id: str = "PRJ-001"
    request_id: str = "REQ-001"
    stage: int = 1
    digest_sha256: str = "a" * 64
    valid: bool = True


@dataclass(frozen=True)
class Review:
    decision: str = "APPROVED"
    valid: bool = True
    digest_sha256: str = "b" * 64


@pytest.fixture
def principals():
    return {
        "owner": Principal(
            "human:owner", "HUMAN",
            frozenset({"scc.governance.approve", "scc.governance.transition"}),
            frozenset({"PRJ-001"}),
        ),
        "policy": Principal(
            "scc:policy:route-lifecycle", "POLICY",
            frozenset({"scc.governance.policy.evaluate", "scc.governance.policy.transition"}),
            frozenset({"PRJ-001"}),
        ),
        "agent": Principal(
            "agent:planner", "AGENT",
            frozenset({"scc.governance.approve", "scc.governance.transition"}),
            frozenset({"PRJ-001"}),
        ),
    }


@pytest.fixture
def service(tmp_path, principals):
    store = SQLiteGovernanceStore(
        tmp_path / "lifecycle.sqlite3",
        lambda credential: principals.get(credential),
    )
    contract = LifecycleContract(
        lambda dossier: dossier.valid,
        lambda review, dossier: review.valid,
        frozenset({"APPROVED", "ACCEPTED"}),
    )
    return LifecycleGovernanceService(
        store,
        route_a_contracts={1: contract, **{
            stage: contract for stage in range(2, 11)
        }},
        route_b_contracts={1: contract, **{
            stage: contract for stage in range(2, 8)
        }},
    ), store


def approve(store):
    return store.record_decision(
        credential="owner", decision_id="DEC-001",
        idempotency_key="decision-idem-001", project_id="PRJ-001",
        request_id="REQ-001", route="A", stage=1,
        dossier_digest_sha256="a" * 64, decision="APPROVED",
        rationale="Human owner approved the exact validated stage dossier.",
    )


def test_service_commits_only_after_contract_review_and_governance_approval(service):
    lifecycle, store = service
    decision = approve(store)
    result = lifecycle.advance(
        credential="owner", route="a", dossier=Dossier(), review=Review(),
        decision_id=decision.decision_id, transition_id="TR-001",
        idempotency_key="transition-idem-001",
    )
    assert result["decision_id"] == decision.decision_id
    assert result["route"] == "A"
    assert result["dossier_digest_sha256"] == "a" * 64


def test_invalid_dossier_fails_before_governance_transition(service):
    lifecycle, store = service
    decision = approve(store)
    with pytest.raises(LifecycleServiceError, match="dossier"):
        lifecycle.advance(
            credential="owner", route="A", dossier=Dossier(valid=False),
            review=Review(), decision_id=decision.decision_id,
            transition_id="TR-002", idempotency_key="transition-idem-002",
        )
    assert store.list_transitions(
        credential="owner", project_id="PRJ-001"
    ) == ()


def test_non_acceptance_review_cannot_advance(service):
    lifecycle, store = service
    decision = approve(store)
    with pytest.raises(LifecycleServiceError, match="not an acceptance"):
        lifecycle.advance(
            credential="owner", route="A", dossier=Dossier(),
            review=Review(decision="REJECTED"),
            decision_id=decision.decision_id, transition_id="TR-003",
            idempotency_key="transition-idem-003",
        )


def test_governance_approval_must_match_exact_route_and_stage(service):
    lifecycle, store = service
    decision = approve(store)
    with pytest.raises(GovernanceError, match="scope or dossier digest mismatch"):
        lifecycle.advance(
            credential="owner", route="B", dossier=Dossier(), review=Review(),
            decision_id=decision.decision_id, transition_id="TR-004",
            idempotency_key="transition-idem-004",
        )


def test_agent_cannot_execute_lifecycle_transition(service):
    lifecycle, store = service
    decision = approve(store)
    with pytest.raises(GovernanceError, match="human principal"):
        lifecycle.advance(
            credential="agent", route="A", dossier=Dossier(), review=Review(),
            decision_id=decision.decision_id, transition_id="TR-005",
            idempotency_key="transition-idem-005",
        )


def test_unknown_route_or_stage_fails_closed(service):
    lifecycle, _ = service
    with pytest.raises(LifecycleServiceError, match="route"):
        lifecycle.advance(
            credential="owner", route="D", dossier=Dossier(), review=Review(),
            decision_id="DEC-001", transition_id="TR-006",
            idempotency_key="transition-idem-006",
        )
    with pytest.raises(LifecycleServiceError, match="outside"):
        lifecycle.advance(
            credential="owner", route="B", dossier=Dossier(stage=8),
            review=Review(), decision_id="DEC-001", transition_id="TR-007",
            idempotency_key="transition-idem-007",
        )

def test_route_c_uses_twelve_integrated_domain_contracts_by_default(service):
    lifecycle, _ = service
    assert set(lifecycle.route_c_contracts) == set(range(1, 13))
    with pytest.raises(LifecycleServiceError, match="dossier"):
        lifecycle.advance(
            credential="owner", route="C", dossier=Dossier(), review=Review(),
            decision_id="DEC-C", transition_id="TR-C",
            idempotency_key="transition-c",
        )


def test_c11_authorization_preparation_fails_closed_without_injected_scc_service(service):
    lifecycle, _ = service
    with pytest.raises(LifecycleServiceError, match="not configured"):
        lifecycle.authorize_route_c_stage_11(
            credential="owner",
            c6_dossier=object(),
            c10_dossier=object(),
        )


def test_route_c_advances_only_with_explicit_contracts(tmp_path, principals):
    store = SQLiteGovernanceStore(
        tmp_path / "route-c.sqlite3",
        lambda credential: principals.get(credential),
    )
    contract = LifecycleContract(
        lambda dossier: dossier.valid,
        lambda review, dossier: review.valid,
        frozenset({"APPROVED"}),
    )
    lifecycle = LifecycleGovernanceService(
        store,
        route_c_contracts={stage: contract for stage in range(1, 13)},
    )
    decision = store.record_decision(
        credential="owner", decision_id="DEC-C1",
        idempotency_key="decision-c1", project_id="PRJ-001",
        request_id="REQ-001", route="C", stage=1,
        dossier_digest_sha256="a" * 64, decision="APPROVED",
        rationale="Human approval for the exact hybrid workstream dossier.",
    )
    result = lifecycle.advance(
        credential="owner", route="C", dossier=Dossier(), review=Review(),
        decision_id=decision.decision_id, transition_id="TR-C1",
        idempotency_key="transition-c1",
    )
    assert result["route"] == "C"
    assert result["stage"] == 1




class StaticLifecyclePolicy:
    def __init__(self, decision="APPROVED"):
        self.decision = decision
        self.calls = []

    def evaluate(self, **scope):
        self.calls.append(scope)
        return LifecyclePolicyDecision(
            decision=self.decision,
            policy_version="lifecycle-policy-test-v1",
            rationale="Validated dossier and review satisfy the configured stage policy.",
        )


def policy_lifecycle(store, policy):
    contract = LifecycleContract(
        lambda dossier: dossier.valid,
        lambda review, dossier: review.valid,
        frozenset({"APPROVED", "ACCEPTED"}),
    )
    return LifecycleGovernanceService(
        store,
        route_a_contracts={stage: contract for stage in range(1, 11)},
        route_b_contracts={stage: contract for stage in range(1, 8)},
        lifecycle_policy=policy,
        policy_credential_resolver=lambda project_id: "policy",
    )


def test_internal_policy_records_and_commits_exact_lifecycle_transition(tmp_path, principals):
    store = SQLiteGovernanceStore(
        tmp_path / "policy-lifecycle.sqlite3",
        lambda credential: principals.get(credential),
    )
    policy = StaticLifecyclePolicy()
    lifecycle = policy_lifecycle(store, policy)

    result = lifecycle.advance_by_policy(
        route="A", dossier=Dossier(), review=Review()
    )

    assert result["decision"].actor_type == "POLICY"
    assert result["decision"].decision == "APPROVED"
    assert result["transition"]["decision_id"] == result["decision"].decision_id
    assert result["transition"]["dossier_digest_sha256"] == "a" * 64
    assert policy.calls[0]["review_digest_sha256"] == "b" * 64


def test_internal_policy_rejection_is_durable_but_does_not_advance(tmp_path, principals):
    store = SQLiteGovernanceStore(
        tmp_path / "policy-reject.sqlite3",
        lambda credential: principals.get(credential),
    )
    lifecycle = policy_lifecycle(store, StaticLifecyclePolicy("RETURNED"))

    result = lifecycle.advance_by_policy(
        route="A", dossier=Dossier(), review=Review()
    )

    assert result["decision"].decision == "RETURNED"
    assert result["decision"].actor_type == "POLICY"
    assert result["transition"] is None
    assert store.list_transitions(credential="owner", project_id="PRJ-001") == ()


def test_internal_policy_cannot_approve_rejected_review(tmp_path, principals):
    store = SQLiteGovernanceStore(
        tmp_path / "policy-review-reject.sqlite3",
        lambda credential: principals.get(credential),
    )
    lifecycle = policy_lifecycle(store, StaticLifecyclePolicy("APPROVED"))

    with pytest.raises(LifecycleServiceError, match="non-acceptance"):
        lifecycle.advance_by_policy(
            route="A", dossier=Dossier(), review=Review(decision="REJECTED")
        )


def test_internal_policy_evaluator_failure_is_reported_as_lifecycle_error(tmp_path, principals):
    store = SQLiteGovernanceStore(
        tmp_path / "policy-evaluator-error.sqlite3",
        lambda credential: principals.get(credential),
    )

    class BrokenPolicy:
        def evaluate(self, **scope):
            raise RuntimeError("private policy backend detail")

    lifecycle = policy_lifecycle(store, BrokenPolicy())
    with pytest.raises(LifecycleServiceError, match="policy evaluation failed: RuntimeError"):
        lifecycle.advance_by_policy(route="A", dossier=Dossier(), review=Review())
    assert store.list_transitions(credential="owner", project_id="PRJ-001") == ()


def test_internal_policy_credential_resolution_failure_fails_closed(tmp_path, principals):
    store = SQLiteGovernanceStore(
        tmp_path / "policy-credential-error.sqlite3",
        lambda credential: principals.get(credential),
    )
    contract = LifecycleContract(
        lambda dossier: dossier.valid,
        lambda review, dossier: review.valid,
        frozenset({"APPROVED", "ACCEPTED"}),
    )
    lifecycle = LifecycleGovernanceService(
        store,
        route_a_contracts={stage: contract for stage in range(1, 11)},
        route_b_contracts={stage: contract for stage in range(1, 8)},
        lifecycle_policy=StaticLifecyclePolicy(),
        policy_credential_resolver=lambda project_id: (_ for _ in ()).throw(RuntimeError("resolver detail")),
    )
    with pytest.raises(
        LifecycleServiceError,
        match="credential resolution failed: RuntimeError",
    ):
        lifecycle.advance_by_policy(route="A", dossier=Dossier(), review=Review())
    assert store.list_transitions(credential="owner", project_id="PRJ-001") == ()
