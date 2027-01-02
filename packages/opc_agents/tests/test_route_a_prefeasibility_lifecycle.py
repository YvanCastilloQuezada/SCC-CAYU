from opc_agents.governance_gate import Principal, SQLiteGovernanceStore
from opc_agents.lifecycle_service import (
    LifecycleGovernanceService, build_route_a_lifecycle_service,
)
from opc_agents.route_a_prefeasibility import (
    PrefeasibilityDimension, PrefeasibilityDimensionStatus,
    PrefeasibilityEvidence, PrefeasibilityEvidenceStatus,
    PrefeasibilityReviewDecision, RouteAPrefeasibilityInput,
    build_route_a_prefeasibility_dossier, record_route_a_prefeasibility_review,
)
from opc_agents.route_a_prefeasibility_store import SQLiteRouteAPrefeasibilityStore


def _a3():
    evidence = tuple(
        PrefeasibilityEvidence(
            f"EV-{name}", f"{name} evidence", f"source:{name}",
            "2026-12-20", PrefeasibilityEvidenceStatus.VERIFIED,
        )
        for name in ("MARKET", "TECH", "REG", "OPS", "ECON")
    )
    dimensions = {
        key: PrefeasibilityDimension(
            PrefeasibilityDimensionStatus.PLAUSIBLE, f"{key} assessment.",
            (f"EV-{name}",),
        )
        for key, name in (
            ("problem_market", "MARKET"), ("technical", "TECH"),
            ("regulatory", "REG"), ("operational", "OPS"), ("economic", "ECON"),
        )
    }
    dossier = build_route_a_prefeasibility_dossier(RouteAPrefeasibilityInput(
        project_id="PRJ-A3-LIFECYCLE", request_id="REQ-A3-LIFECYCLE",
        originating_idea="A municipal service platform",
        problem_definition="Current coordination is fragmented.",
        target_users_or_customers=("Municipal teams",),
        proposed_solution="A shared coordination platform",
        dimensions=dimensions, evidence=evidence,
        alternatives=("Current process",), critical_unknowns=(),
    ))
    review = record_route_a_prefeasibility_review(
        dossier, review_id="REV-A3-LIFECYCLE",
        decision=PrefeasibilityReviewDecision.APPROVED,
        reviewer_ref="scc-reviewer:human-owner",
        reviewed_digest_sha256=dossier.digest_sha256,
    )
    return dossier, review


def _service(tmp_path):
    principal = Principal(
        "human:a3-owner", "HUMAN",
        frozenset({"scc.governance.approve", "scc.governance.transition", "scc.governance.audit"}),
        frozenset({"PRJ-A3-LIFECYCLE"}),
    )
    database = tmp_path / "canonical-scc.sqlite3"
    governance = SQLiteGovernanceStore(database, lambda credential: principal if credential == "owner" else None)
    registry = SQLiteRouteAPrefeasibilityStore(database)
    lifecycle = LifecycleGovernanceService(
        governance, route_a_prefeasibility_store=registry,
    )
    return lifecycle, governance, registry, database


def _approve_and_transition(governance, dossier):
    # The SCC lifecycle ledger enforces all prior Route A transitions. Seed
    # A1/A2 with exact human approvals before testing A3; do not bypass order.
    for stage in (1, 2):
        prior = governance.record_decision(
            credential="owner", decision_id=f"DEC-A3-PRIOR-{stage}",
            idempotency_key=f"IDEM-DEC-A3-PRIOR-{stage}",
            project_id=dossier.project_id, request_id=dossier.request_id,
            route="A", stage=stage, dossier_digest_sha256=str(stage) * 64,
            decision="APPROVED", rationale=f"Human SCC approval of prior A{stage}.",
        )
        governance.commit_transition(
            credential="owner", transition_id=f"TR-A3-PRIOR-{stage}",
            idempotency_key=f"IDEM-TR-A3-PRIOR-{stage}",
            decision_id=prior.decision_id, project_id=dossier.project_id,
            request_id=dossier.request_id, route="A", stage=stage,
            dossier_digest_sha256=str(stage) * 64,
        )
    decision = governance.record_decision(
        credential="owner", decision_id="DEC-A3-LIFECYCLE",
        idempotency_key="IDEM-DEC-A3-LIFECYCLE",
        project_id=dossier.project_id, request_id=dossier.request_id,
        route="A", stage=3, dossier_digest_sha256=dossier.digest_sha256,
        decision="APPROVED", rationale="Human SCC approval of exact A3 dossier.",
    )
    governance.commit_transition(
        credential="owner", transition_id="TR-A3-LIFECYCLE",
        idempotency_key="IDEM-TR-A3-LIFECYCLE",
        decision_id=decision.decision_id, project_id=dossier.project_id,
        request_id=dossier.request_id, route="A", stage=3,
        dossier_digest_sha256=dossier.digest_sha256,
    )
    return decision


def test_a3_lifecycle_binds_real_human_decision_and_recovers_after_reopen(tmp_path):
    lifecycle, governance, registry, database = _service(tmp_path)
    dossier, review = _a3()
    lifecycle.persist_route_a_a3_prefeasibility(dossier_id="DOS-A3", dossier=dossier)
    lifecycle.persist_route_a_a3_review(dossier_id="DOS-A3", review=review)
    decision = _approve_and_transition(governance, dossier)

    lifecycle.bind_route_a_a3_review_to_decision(
        credential="owner", review_id=review.review_id, decision_id=decision.decision_id,
    )
    reopened_governance = SQLiteGovernanceStore(
        database,
        lambda credential: Principal(
            "human:a3-owner", "HUMAN",
            frozenset({"scc.governance.approve", "scc.governance.transition", "scc.governance.audit"}),
            frozenset({"PRJ-A3-LIFECYCLE"}),
        ) if credential == "owner" else None,
    )
    reopened = LifecycleGovernanceService(
        reopened_governance,
        route_a_prefeasibility_store=SQLiteRouteAPrefeasibilityStore(database),
    )
    recovered_dossier, recovered_review = reopened.resolve_approved_route_a_a3(
        credential="owner", dossier_id="DOS-A3",
        review_id=review.review_id, decision_id=decision.decision_id,
    )
    assert recovered_dossier == dossier
    assert recovered_review == review
    assert recovered_dossier.enterprise_stage == 4
    assert recovered_dossier.funding_authorized is False


def test_a3_lifecycle_rejects_unbacked_decision_id(tmp_path):
    lifecycle, governance, registry, _ = _service(tmp_path)
    dossier, review = _a3()
    lifecycle.persist_route_a_a3_prefeasibility(dossier_id="DOS-A3", dossier=dossier)
    lifecycle.persist_route_a_a3_review(dossier_id="DOS-A3", review=review)
    import pytest
    from opc_agents.lifecycle_service import LifecycleServiceError
    with pytest.raises(LifecycleServiceError, match="does not exist"):
        lifecycle.bind_route_a_a3_review_to_decision(
            credential="owner", review_id=review.review_id,
            decision_id="DEC-NOT-IN-SCC",
        )


def test_a3_lifecycle_rejects_decision_for_different_dossier_digest(tmp_path):
    lifecycle, governance, registry, _ = _service(tmp_path)
    dossier, review = _a3()
    lifecycle.persist_route_a_a3_prefeasibility(dossier_id="DOS-A3", dossier=dossier)
    lifecycle.persist_route_a_a3_review(dossier_id="DOS-A3", review=review)
    decision = governance.record_decision(
        credential="owner", decision_id="DEC-A3-WRONG-DIGEST",
        idempotency_key="IDEM-DEC-A3-WRONG-DIGEST",
        project_id=dossier.project_id, request_id=dossier.request_id,
        route="A", stage=3, dossier_digest_sha256="f" * 64,
        decision="APPROVED", rationale="Wrong digest test.",
    )
    import pytest
    from opc_agents.lifecycle_service import LifecycleServiceError
    with pytest.raises(LifecycleServiceError, match="scope or dossier digest mismatch"):
        lifecycle.bind_route_a_a3_review_to_decision(
            credential="owner", review_id=review.review_id,
            decision_id=decision.decision_id,
        )



def test_route_a_factory_wires_a3_registry_to_canonical_scc_database(tmp_path):
    principal = Principal(
        "human:a3-owner", "HUMAN",
        frozenset({"scc.governance.approve", "scc.governance.transition", "scc.governance.audit"}),
        frozenset({"PRJ-A3-LIFECYCLE"}),
    )
    database = tmp_path / "canonical-scc.sqlite3"
    governance = SQLiteGovernanceStore(
        database, lambda credential: principal if credential == "owner" else None,
    )
    lifecycle = build_route_a_lifecycle_service(governance_store=governance)
    assert lifecycle.route_a_prefeasibility_store is not None
    assert lifecycle.route_a_prefeasibility_store.database == str(database)


def test_route_a_factory_rejects_memory_only_governance_database():
    import pytest
    with pytest.raises(ValueError, match="file-backed"):
        build_route_a_lifecycle_service(
            governance_store=SQLiteGovernanceStore(
                ":memory:", lambda credential: None,
            )
        )


def test_route_a_service_rejects_a3_registry_on_different_database(tmp_path):
    import pytest
    from opc_agents.lifecycle_service import LifecycleServiceError
    principal = Principal(
        "human:a3-owner", "HUMAN",
        frozenset({"scc.governance.approve", "scc.governance.transition"}),
        frozenset({"PRJ-A3-LIFECYCLE"}),
    )
    governance = SQLiteGovernanceStore(
        tmp_path / "canonical-scc.sqlite3",
        lambda credential: principal if credential == "owner" else None,
    )
    separate_registry = SQLiteRouteAPrefeasibilityStore(
        tmp_path / "other.sqlite3",
    )
    with pytest.raises(ValueError, match="canonical SCC database"):
        LifecycleGovernanceService(
            governance, route_a_prefeasibility_store=separate_registry,
        )
