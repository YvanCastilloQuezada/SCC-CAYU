from dataclasses import dataclass

import pytest

from opc_agents.governance_gate import (
    GovernanceError, Principal, SQLiteGovernanceStore,
)
from opc_agents.lifecycle_service import (
    LifecycleContract, LifecycleGovernanceService, LifecycleServiceError,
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
    review_id: str = "REV-001"


@pytest.fixture
def principals():
    return {
        "owner": Principal(
            "human:owner", "HUMAN",
            frozenset({"scc.governance.approve", "scc.governance.transition"}),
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
        route_a_contracts={
            **{stage: contract for stage in range(1, 11) if stage not in {8, 9, 10}},
            8: LifecycleContract(
                lambda _dossier: False, lambda _review, _dossier: False,
                frozenset(), gate_kind="SCC_SNAPSHOT_EXECUTION_AUTHORIZATION",
            ),
            9: LifecycleContract(
                lambda _dossier: False, lambda _review, _dossier: False,
                frozenset(), gate_kind="CAYU_DISPATCH_EXECUTION",
            ),
            10: LifecycleContract(
                lambda _dossier: False, lambda _review, _dossier: False,
                frozenset(), gate_kind="CAYU_RESULTS_EVIDENCE",
            ),
            11: LifecycleContract(
                lambda _dossier: False, lambda _review, _dossier: False,
                frozenset(), gate_kind="INDEPENDENT_QCID_ACCEPTANCE",
            ),
            12: LifecycleContract(
                lambda _dossier: False, lambda _review, _dossier: False,
                frozenset(), gate_kind="REPLANNING_CONTINUITY",
            ),
        },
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


def test_route_c_requires_durable_registry_before_advancing(tmp_path, principals):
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
    with pytest.raises(LifecycleServiceError, match="Route C durable registry is not configured"):
        lifecycle.advance(
            credential="owner", route="C", dossier=Dossier(), review=Review(),
            decision_id=decision.decision_id, transition_id="TR-C1",
            idempotency_key="transition-c1",
        )
    assert store.list_transitions(
        credential="owner", project_id="PRJ-001"
    ) == ()



def test_route_a_stage2_is_recovered_only_after_exact_human_transition(tmp_path, principals):
    from test_preinvestment import sample_input
    from opc_agents.preinvestment import (
        ReviewDecision, build_preinvestment_dossier, record_preinvestment_review,
    )
    from opc_agents.preinvestment_store import SQLitePreinvestmentStore
    from opc_agents.feasibility_store import SQLiteFeasibilityStore

    database = tmp_path / "canonical-scc.sqlite3"
    stage2_principals = {
        "owner": Principal(
            "human:owner", "HUMAN",
            frozenset({"scc.governance.approve", "scc.governance.transition"}),
            frozenset({"PRJ-2"}),
        ),
    }
    governance = SQLiteGovernanceStore(
        database, lambda credential: stage2_principals.get(credential),
    )
    registry = SQLitePreinvestmentStore(database)
    lifecycle = LifecycleGovernanceService(governance, route_a_store=registry)

    dossier = build_preinvestment_dossier(sample_input())
    review = record_preinvestment_review(
        dossier, review_id="REV-LIFECYCLE-STAGE2",
        decision=ReviewDecision.APPROVED,
        reviewer_ref="human:owner",
        reviewed_digest_sha256=dossier.digest_sha256,
    )
    persisted = lifecycle.persist_route_a_stage2(
        dossier_id="DOSSIER-LIFECYCLE-STAGE2",
        dossier=dossier,
        review=review,
    )
    # The governance ledger requires the predecessor stage before Stage 2.
    stage1_decision = governance.record_decision(
        credential="owner", decision_id="DEC-STAGE1",
        idempotency_key="decision-stage1", project_id=dossier.project_id,
        request_id=dossier.request_id, route="A", stage=1,
        dossier_digest_sha256="1" * 64, decision="APPROVED",
        rationale="Stage 1 predecessor approved for the Stage 2 recovery test.",
    )
    governance.commit_transition(
        credential="owner", decision_id=stage1_decision.decision_id,
        transition_id="TR-STAGE1", idempotency_key="transition-stage1",
        project_id=dossier.project_id, request_id=dossier.request_id,
        route="A", stage=1, dossier_digest_sha256="1" * 64,
    )
    decision = governance.record_decision(
        credential="owner", decision_id="DEC-STAGE2",
        idempotency_key="decision-stage2", project_id=dossier.project_id,
        request_id=dossier.request_id, route="A", stage=2,
        dossier_digest_sha256=dossier.digest_sha256, decision="APPROVED",
        rationale="Human owner approved the exact Stage 2 dossier.",
    )
    lifecycle.advance(
        credential="owner", route="A", dossier=dossier, review=review,
        decision_id=decision.decision_id, transition_id="TR-STAGE2",
        idempotency_key="transition-stage2",
    )
    lifecycle.bind_route_a_stage2_review_to_decision(
        credential="owner", review_id=review.review_id,
        decision_id=decision.decision_id,
    )

    reopened_registry = SQLitePreinvestmentStore(database)
    reopened_lifecycle = LifecycleGovernanceService(
        governance, route_a_store=reopened_registry,
    )
    recovered_dossier, recovered_review = reopened_lifecycle.resolve_approved_route_a_stage2(
        credential="owner",
        dossier_id=persisted["dossier_id"],
        review_id=persisted["review_id"],
        decision_id=decision.decision_id,
    )
    assert recovered_dossier == dossier
    assert recovered_review == review



def _approved_route_a_stage2_for_stage3(tmp_path):
    from test_preinvestment import sample_input
    from opc_agents.preinvestment import (
        ReviewDecision, build_preinvestment_dossier, record_preinvestment_review,
    )
    from opc_agents.preinvestment_store import SQLitePreinvestmentStore

    database = tmp_path / "route-a-stage3.sqlite3"
    principals = {
        "owner": Principal(
            "human:owner", "HUMAN",
            frozenset({"scc.governance.approve", "scc.governance.transition"}),
            frozenset({"PRJ-2"}),
        ),
    }
    governance = SQLiteGovernanceStore(
        database, lambda credential: principals.get(credential),
    )
    lifecycle = LifecycleGovernanceService(
        governance, route_a_store=SQLitePreinvestmentStore(database),
    )
    dossier = build_preinvestment_dossier(sample_input())
    review = record_preinvestment_review(
        dossier, review_id="REV-STAGE2-STAGE3",
        decision=ReviewDecision.APPROVED, reviewer_ref="human:owner",
        reviewed_digest_sha256=dossier.digest_sha256,
    )
    persisted = lifecycle.persist_route_a_stage2(
        dossier_id="DOSSIER-STAGE2-STAGE3", dossier=dossier, review=review,
    )
    stage1 = governance.record_decision(
        credential="owner", decision_id="DEC-STAGE1-STAGE3",
        idempotency_key="decision-stage1-stage3", project_id=dossier.project_id,
        request_id=dossier.request_id, route="A", stage=1,
        dossier_digest_sha256="1" * 64, decision="APPROVED",
        rationale="Stage 1 predecessor approved for Stage 3 integration test.",
    )
    governance.commit_transition(
        credential="owner", decision_id=stage1.decision_id,
        transition_id="TR-STAGE1-STAGE3",
        idempotency_key="transition-stage1-stage3",
        project_id=dossier.project_id, request_id=dossier.request_id,
        route="A", stage=1, dossier_digest_sha256="1" * 64,
    )
    decision = governance.record_decision(
        credential="owner", decision_id="DEC-STAGE2-STAGE3",
        idempotency_key="decision-stage2-stage3", project_id=dossier.project_id,
        request_id=dossier.request_id, route="A", stage=2,
        dossier_digest_sha256=dossier.digest_sha256, decision="APPROVED",
        rationale="Human owner approved the exact Stage 2 dossier.",
    )
    lifecycle.advance(
        credential="owner", route="A", dossier=dossier, review=review,
        decision_id=decision.decision_id, transition_id="TR-STAGE2-STAGE3",
        idempotency_key="transition-stage2-stage3",
    )
    lifecycle.bind_route_a_stage2_review_to_decision(
        credential="owner", review_id=review.review_id,
        decision_id=decision.decision_id,
    )
    return lifecycle, persisted, decision, dossier


def test_route_a_stage3_builder_uses_recovered_approved_stage2(tmp_path):
    from dataclasses import replace
    from test_specification_route_adapters import _bundle
    from test_product_blueprint import sample_input as blueprint_sample_input
    from opc_agents.product_blueprint import (
        ArchitectureComponent, GateStatus, ViabilityAssessment, verify_product_blueprint,
    )

    lifecycle, persisted, decision, dossier = _approved_route_a_stage2_for_stage3(tmp_path)
    base = blueprint_sample_input()
    native = replace(
        base,
        project_id=dossier.project_id,
        request_id=dossier.request_id,
        architecture=base.architecture + (
            ArchitectureComponent("core", "Specialist requirement target", (), ()),
        ),
        preinvestment_dossier=None,
        preinvestment_review=None,
        viability=ViabilityAssessment(
            *(GateStatus(dossier.assessments[key]["status"])
              for key in ("commercial", "technical", "legal", "financial")),
            dossier.committee_recommendation, dossier.digest_sha256,
        ),
    )
    bundle = _bundle("A", dossier.project_id, dossier.request_id)
    blueprint = lifecycle.build_route_a_stage3_blueprint(
        credential="owner",
        dossier_id=persisted["dossier_id"],
        review_id=persisted["review_id"],
        decision_id=decision.decision_id,
        bundle=bundle,
        native_input=native,
    )
    assert blueprint.stage == 3
    assert blueprint.project_id == dossier.project_id
    assert blueprint.request_id == dossier.request_id
    assert blueprint.viability["committee_dossier_ref"] == dossier.digest_sha256
    assert blueprint.funding_authorized is False
    assert verify_product_blueprint(blueprint)


def test_route_a_stage3_builder_rejects_project_identity_drift_before_build(tmp_path):
    from dataclasses import replace
    from test_specification_route_adapters import _bundle
    from test_product_blueprint import sample_input as blueprint_sample_input

    lifecycle, persisted, decision, dossier = _approved_route_a_stage2_for_stage3(tmp_path)
    native = replace(
        blueprint_sample_input(),
        project_id="PRJ-OTHER",
        request_id=dossier.request_id,
    )
    bundle = _bundle("A", "PRJ-OTHER", dossier.request_id)
    with pytest.raises(LifecycleServiceError, match="project/request"):
        lifecycle.build_route_a_stage3_blueprint(
            credential="owner",
            dossier_id=persisted["dossier_id"],
            review_id=persisted["review_id"],
            decision_id=decision.decision_id,
            bundle=bundle,
            native_input=native,
        )


def test_route_a_stage2_recovery_rejects_wrong_decision_binding(tmp_path, principals):
    from test_preinvestment import sample_input
    from opc_agents.preinvestment import (
        ReviewDecision, build_preinvestment_dossier, record_preinvestment_review,
    )
    from opc_agents.preinvestment_store import SQLitePreinvestmentStore
    from opc_agents.feasibility_store import SQLiteFeasibilityStore

    database = tmp_path / "canonical-scc.sqlite3"
    governance = SQLiteGovernanceStore(
        database, lambda credential: principals.get(credential),
    )
    registry = SQLitePreinvestmentStore(database)
    lifecycle = LifecycleGovernanceService(governance, route_a_store=registry)
    dossier = build_preinvestment_dossier(sample_input())
    review = record_preinvestment_review(
        dossier, review_id="REV-STAGE2-WRONG-DECISION",
        decision=ReviewDecision.APPROVED,
        reviewer_ref="human:owner",
        reviewed_digest_sha256=dossier.digest_sha256,
    )
    persisted = lifecycle.persist_route_a_stage2(
        dossier_id="DOSSIER-STAGE2-WRONG-DECISION",
        dossier=dossier, review=review,
    )
    with pytest.raises(LifecycleServiceError, match="no persisted governance decision binding"):
        lifecycle.resolve_approved_route_a_stage2(
            credential="owner", dossier_id=persisted["dossier_id"],
            review_id=persisted["review_id"], decision_id="DEC-NOT-BOUND",
        )


def test_route_a_lifecycle_factory_wires_stage2_and_stage3_to_one_sqlite_database(tmp_path, principals):
    from opc_agents.lifecycle_service import build_route_a_lifecycle_service
    from opc_agents.blueprint_store import SQLiteBlueprintStore
    from opc_agents.preinvestment_store import SQLitePreinvestmentStore
    from opc_agents.feasibility_store import SQLiteFeasibilityStore

    database = tmp_path / "canonical-scc.sqlite3"
    governance = SQLiteGovernanceStore(
        database, lambda credential: principals.get(credential),
    )
    lifecycle = build_route_a_lifecycle_service(governance_store=governance)
    assert isinstance(lifecycle.route_a_store, SQLitePreinvestmentStore)
    assert isinstance(lifecycle.route_a_blueprint_store, SQLiteBlueprintStore)
    assert isinstance(lifecycle.route_a_feasibility_store, SQLiteFeasibilityStore)
    assert lifecycle.route_a_store.database == lifecycle.route_a_blueprint_store.database
    assert lifecycle.route_a_blueprint_store.database == lifecycle.route_a_feasibility_store.database
    assert lifecycle.route_a_feasibility_store.database == str(database)


def test_route_a_stage3_review_recovers_only_after_exact_human_transition(tmp_path):
    from dataclasses import replace
    from test_specification_route_adapters import _bundle
    from test_product_blueprint import sample_input as blueprint_sample_input
    from opc_agents.blueprint_store import SQLiteBlueprintStore
    from opc_agents.product_blueprint import (
        ArchitectureComponent, GateStatus, ReviewDecision, ViabilityAssessment,
        record_blueprint_review,
    )

    stage2_lifecycle, persisted_stage2, stage2_decision, dossier = (
        _approved_route_a_stage2_for_stage3(tmp_path)
    )
    database = stage2_lifecycle.governance_store.database
    blueprint_store = SQLiteBlueprintStore(database)
    lifecycle = LifecycleGovernanceService(
        stage2_lifecycle.governance_store,
        route_a_store=stage2_lifecycle.route_a_store,
        route_a_blueprint_store=blueprint_store,
    )
    base = blueprint_sample_input()
    native = replace(
        base, project_id=dossier.project_id, request_id=dossier.request_id,
        architecture=base.architecture + (
            ArchitectureComponent("core", "Specialist requirement target", (), ()),
        ),
        preinvestment_dossier=None, preinvestment_review=None,
        viability=ViabilityAssessment(
            *(GateStatus(dossier.assessments[key]["status"])
              for key in ("commercial", "technical", "legal", "financial")),
            dossier.committee_recommendation, dossier.digest_sha256,
        ),
    )
    blueprint = lifecycle.build_route_a_stage3_blueprint(
        credential="owner", dossier_id=persisted_stage2["dossier_id"],
        review_id=persisted_stage2["review_id"],
        decision_id=stage2_decision.decision_id,
        bundle=_bundle("A", dossier.project_id, dossier.request_id),
        native_input=native,
    )
    lifecycle.persist_route_a_stage3_blueprint(
        blueprint_id="BP-LIFECYCLE-STAGE3", blueprint=blueprint,
    )
    review = record_blueprint_review(
        blueprint, review_id="REV-LIFECYCLE-STAGE3",
        decision=ReviewDecision.ACCEPTED, reviewer_ref="human:owner",
        reviewed_digest_sha256=blueprint.digest_sha256,
    )
    lifecycle.persist_route_a_stage3_review(
        blueprint_id="BP-LIFECYCLE-STAGE3", review=review,
    )
    decision = lifecycle.governance_store.record_decision(
        credential="owner", decision_id="DEC-LIFECYCLE-STAGE3",
        idempotency_key="decision-lifecycle-stage3",
        project_id=blueprint.project_id, request_id=blueprint.request_id,
        route="A", stage=3, dossier_digest_sha256=blueprint.digest_sha256,
        decision="APPROVED", rationale="Human SCC approval of the exact Stage 3 blueprint.",
    )
    lifecycle.advance(
        credential="owner", route="A", dossier=blueprint, review=review,
        decision_id=decision.decision_id, transition_id="TR-LIFECYCLE-STAGE3",
        idempotency_key="transition-lifecycle-stage3",
    )
    lifecycle.bind_route_a_stage3_review_to_decision(
        credential="owner", review_id=review.review_id,
        decision_id=decision.decision_id,
    )
    reopened = LifecycleGovernanceService(
        lifecycle.governance_store,
        route_a_store=lifecycle.route_a_store,
        route_a_blueprint_store=SQLiteBlueprintStore(database),
    )
    recovered_blueprint, recovered_review = reopened.resolve_approved_route_a_stage3(
        credential="owner", blueprint_id="BP-LIFECYCLE-STAGE3",
        review_id=review.review_id, decision_id=decision.decision_id,
    )
    assert recovered_blueprint == blueprint
    assert recovered_review == review
    assert recovered_blueprint.funding_authorized is False


def test_route_a_stage4_builder_uses_only_recovered_approved_stage3(tmp_path):
    from dataclasses import replace
    from test_specification_route_adapters import _bundle
    from test_product_blueprint import sample_input as blueprint_sample_input
    from opc_agents.blueprint_store import SQLiteBlueprintStore
    from opc_agents.feasibility_store import SQLiteFeasibilityStore
    from opc_agents.product_blueprint import (
        ArchitectureComponent, GateStatus, ReviewDecision, ViabilityAssessment,
        record_blueprint_review,
    )
    from opc_agents.feasibility import (
        build_feasibility_dossier, FeasibilityReviewDecision, record_feasibility_review,
    )
    from test_feasibility import sample_input as feasibility_sample_input

    stage2_lifecycle, persisted_stage2, stage2_decision, dossier = (
        _approved_route_a_stage2_for_stage3(tmp_path)
    )
    database = stage2_lifecycle.governance_store.database
    lifecycle = LifecycleGovernanceService(
        stage2_lifecycle.governance_store,
        route_a_store=stage2_lifecycle.route_a_store,
        route_a_blueprint_store=SQLiteBlueprintStore(database),
        route_a_feasibility_store=SQLiteFeasibilityStore(database),
    )
    base = blueprint_sample_input()
    native = replace(
        base, project_id=dossier.project_id, request_id=dossier.request_id,
        architecture=base.architecture + (
            ArchitectureComponent("core", "Specialist requirement target", (), ()),
        ),
        preinvestment_dossier=None, preinvestment_review=None,
        viability=ViabilityAssessment(
            *(GateStatus(dossier.assessments[key]["status"])
              for key in ("commercial", "technical", "legal", "financial")),
            dossier.committee_recommendation, dossier.digest_sha256,
        ),
    )
    blueprint = lifecycle.build_route_a_stage3_blueprint(
        credential="owner", dossier_id=persisted_stage2["dossier_id"],
        review_id=persisted_stage2["review_id"],
        decision_id=stage2_decision.decision_id,
        bundle=_bundle("A", dossier.project_id, dossier.request_id),
        native_input=native,
    )
    lifecycle.persist_route_a_stage3_blueprint(
        blueprint_id="BP-STAGE4-INPUT", blueprint=blueprint,
    )
    review = record_blueprint_review(
        blueprint, review_id="REV-STAGE4-INPUT",
        decision=ReviewDecision.ACCEPTED, reviewer_ref="human:owner",
        reviewed_digest_sha256=blueprint.digest_sha256,
    )
    lifecycle.persist_route_a_stage3_review(
        blueprint_id="BP-STAGE4-INPUT", review=review,
    )
    decision = lifecycle.governance_store.record_decision(
        credential="owner", decision_id="DEC-STAGE4-INPUT",
        idempotency_key="decision-stage4-input",
        project_id=blueprint.project_id, request_id=blueprint.request_id,
        route="A", stage=3, dossier_digest_sha256=blueprint.digest_sha256,
        decision="APPROVED", rationale="Approve exact Stage 3 blueprint.",
    )
    lifecycle.advance(
        credential="owner", route="A", dossier=blueprint, review=review,
        decision_id=decision.decision_id, transition_id="TR-STAGE4-INPUT",
        idempotency_key="transition-stage4-input",
    )
    lifecycle.bind_route_a_stage3_review_to_decision(
        credential="owner", review_id=review.review_id,
        decision_id=decision.decision_id,
    )
    stage4_native = feasibility_sample_input()
    stage4_native = replace(
        stage4_native, project_id=blueprint.project_id,
        request_id=blueprint.request_id,
        blueprint=replace(blueprint, product_name="untrusted caller copy"),
        stage3_review=replace(review, reviewer_ref="untrusted caller"),
    )
    feasibility = lifecycle.build_route_a_stage4_feasibility(
        credential="owner", blueprint_id="BP-STAGE4-INPUT",
        review_id=review.review_id, decision_id=decision.decision_id,
        native_input=stage4_native,
    )
    assert feasibility.stage == 4
    assert feasibility.blueprint_digest_sha256 == blueprint.digest_sha256
    assert feasibility.project_id == blueprint.project_id
    assert feasibility.request_id == blueprint.request_id
    assert feasibility.funding_authorized is False

    lifecycle.persist_route_a_stage4_feasibility(
        dossier_id="DOSSIER-STAGE4-INPUT", dossier=feasibility,
    )
    stage4_review = record_feasibility_review(
        feasibility, review_id="REV-STAGE4-INPUT",
        decision=FeasibilityReviewDecision.ACCEPTED,
        reviewer_ref="human:owner",
        reviewed_digest_sha256=feasibility.digest_sha256,
    )
    lifecycle.persist_route_a_stage4_review(
        dossier_id="DOSSIER-STAGE4-INPUT", review=stage4_review,
    )
    stage4_decision = lifecycle.governance_store.record_decision(
        credential="owner", decision_id="DEC-STAGE4-APPROVAL",
        idempotency_key="decision-stage4-approval",
        project_id=feasibility.project_id, request_id=feasibility.request_id,
        route="A", stage=4, dossier_digest_sha256=feasibility.digest_sha256,
        decision="APPROVED", rationale="Human SCC approved exact Stage 4 feasibility.",
    )
    lifecycle.advance(
        credential="owner", route="A", dossier=feasibility, review=stage4_review,
        decision_id=stage4_decision.decision_id, transition_id="TR-STAGE4-APPROVAL",
        idempotency_key="transition-stage4-approval",
    )
    lifecycle.bind_route_a_stage4_review_to_decision(
        credential="owner", review_id=stage4_review.review_id,
        decision_id=stage4_decision.decision_id,
    )
    reopened = LifecycleGovernanceService(
        lifecycle.governance_store,
        route_a_store=lifecycle.route_a_store,
        route_a_blueprint_store=SQLiteBlueprintStore(database),
        route_a_feasibility_store=SQLiteFeasibilityStore(database),
    )
    recovered_dossier, recovered_review = reopened.resolve_approved_route_a_stage4(
        credential="owner", dossier_id="DOSSIER-STAGE4-INPUT",
        review_id=stage4_review.review_id, decision_id=stage4_decision.decision_id,
    )
    assert recovered_dossier == feasibility
    assert recovered_review == stage4_review
    assert recovered_dossier.funding_authorized is False


def test_route_a_contract_catalog_has_twelve_slots_and_dedicated_a8_a11_a12_gates(service):
    lifecycle, _store = service
    assert tuple(sorted(lifecycle.route_a_contracts)) == tuple(range(1, 13))
    assert lifecycle.route_a_contracts[8].gate_kind == "SCC_SNAPSHOT_EXECUTION_AUTHORIZATION"
    assert lifecycle.route_a_contracts[9].gate_kind == "CAYU_DISPATCH_EXECUTION"
    assert lifecycle.route_a_contracts[10].gate_kind == "CAYU_RESULTS_EVIDENCE"
    assert lifecycle.route_a_contracts[11].gate_kind == "INDEPENDENT_QCID_ACCEPTANCE"
    assert lifecycle.route_a_contracts[12].gate_kind == "REPLANNING_CONTINUITY"


@pytest.mark.parametrize(
    ("stage", "gate_name"),
    [
        (8, "A8 SCC Snapshot authorization"),
        (9, "A9 CAYU dispatch and execution"),
        (10, "A10 CAYU results and evidence"),
        (11, "A11 independent QCID verification and acceptance"),
        (12, "A12 re-planning and continuity"),
    ],
)
def test_route_a_dedicated_gates_cannot_be_bypassed_through_generic_advance(
    service, stage, gate_name,
):
    lifecycle, _store = service
    with pytest.raises(LifecycleServiceError, match=gate_name):
        lifecycle.advance(
            credential="owner", route="A",
            dossier=Dossier(stage=stage), review=Review(),
            decision_id="DEC-DEDICATED-GATE",
            transition_id=f"TR-A{stage}",
            idempotency_key=f"transition-a{stage}",
        )


def test_route_c_advance_persists_dossier_review_and_binds_exact_scc_decision(tmp_path, principals):
    database = tmp_path / "route-c-advance.sqlite3"
    governance = SQLiteGovernanceStore(
        database, lambda credential: principals.get(credential)
    )

    class RecordingRouteCStore:
        def __init__(self, database_path):
            self.database = str(database_path)
            self.dossiers = {}
            self.reviews = {}
            self.bindings = {}

        def put_dossier(self, dossier_id, dossier):
            self.dossiers[dossier_id] = dossier
            return dossier_id

        def put_review(self, dossier_id, review):
            self.reviews[review.review_id] = (dossier_id, review)
            return review.review_id

        def bind_review_decision(
            self, *, review_id, decision_id,
            decision_record_digest_sha256, created_at,
        ):
            self.bindings[review_id] = {
                "decision_id": decision_id,
                "decision_record_digest_sha256": decision_record_digest_sha256,
                "created_at": created_at,
            }

    route_c_store = RecordingRouteCStore(database)
    contract = LifecycleContract(
        lambda dossier: dossier.valid,
        lambda review, dossier: review.valid,
        frozenset({"APPROVED"}),
    )
    lifecycle = LifecycleGovernanceService(
        governance,
        route_c_contracts={stage: contract for stage in range(1, 13)},
        route_c_store=route_c_store,
    )
    dossier = Dossier(stage=1)
    review = type("RouteCReview", (), {
        "decision": "APPROVED", "valid": True, "review_id": "REV-C-PERSIST"
    })()
    decision = governance.record_decision(
        credential="owner", decision_id="DEC-C-PERSIST",
        idempotency_key="decision-c-persist", project_id="PRJ-001",
        request_id="REQ-001", route="C", stage=1,
        dossier_digest_sha256=dossier.digest_sha256, decision="APPROVED",
        rationale="Human SCC approval binds the exact Route C dossier.",
    )

    result = lifecycle.advance(
        credential="owner", route="C", dossier=dossier, review=review,
        decision_id=decision.decision_id, transition_id="TR-C-PERSIST",
        idempotency_key="transition-c-persist",
    )

    assert result["route"] == "C"
    assert len(route_c_store.dossiers) == 1
    assert route_c_store.reviews
    binding = route_c_store.bindings["REV-C-PERSIST"]
    assert binding["decision_id"] == decision.decision_id
