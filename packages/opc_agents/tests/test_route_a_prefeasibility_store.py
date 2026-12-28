from dataclasses import replace

import pytest

from opc_agents.route_a_prefeasibility import (
    PrefeasibilityDimension, PrefeasibilityDimensionStatus,
    PrefeasibilityEvidence, PrefeasibilityEvidenceStatus,
    PrefeasibilityReviewDecision, RouteAPrefeasibilityInput,
    build_route_a_prefeasibility_dossier, record_route_a_prefeasibility_review,
)
from opc_agents.route_a_prefeasibility_store import (
    RouteAPrefeasibilityStoreError, SQLiteRouteAPrefeasibilityStore,
)


def dossier():
    evidence = tuple(
        PrefeasibilityEvidence(f"EV-{key}", f"{key} evidence", f"source:{key}",
                               "2026-12-20", PrefeasibilityEvidenceStatus.VERIFIED)
        for key in ("MARKET", "TECH", "REG", "OPS", "ECON")
    )
    dimensions = {
        "problem_market": PrefeasibilityDimension(PrefeasibilityDimensionStatus.PLAUSIBLE, "Market signal.", ("EV-MARKET",)),
        "technical": PrefeasibilityDimension(PrefeasibilityDimensionStatus.PLAUSIBLE, "Technical path.", ("EV-TECH",)),
        "regulatory": PrefeasibilityDimension(PrefeasibilityDimensionStatus.PLAUSIBLE, "No initial blocker.", ("EV-REG",)),
        "operational": PrefeasibilityDimension(PrefeasibilityDimensionStatus.PLAUSIBLE, "Owner identified.", ("EV-OPS",)),
        "economic": PrefeasibilityDimension(PrefeasibilityDimensionStatus.PLAUSIBLE, "Cost envelope.", ("EV-ECON",)),
    }
    return build_route_a_prefeasibility_dossier(RouteAPrefeasibilityInput(
        project_id="PRJ-PF-STORE", request_id="REQ-PF-STORE",
        originating_idea="A project coordination service",
        problem_definition="Teams lose time coordinating work.",
        target_users_or_customers=("Small teams",), proposed_solution="Shared workspace",
        dimensions=dimensions, evidence=evidence,
        alternatives=("Existing platform", "Current process"), critical_unknowns=(),
    ))


def review_for(item):
    return record_route_a_prefeasibility_review(
        item, review_id="REV-PF-STORE",
        decision=PrefeasibilityReviewDecision.APPROVED,
        reviewer_ref="scc-reviewer:pf", reviewed_digest_sha256=item.digest_sha256,
    )


def test_a3_store_roundtrip_after_close_and_reopen(tmp_path):
    database = tmp_path / "canonical-scc.sqlite3"
    item = dossier()
    review = review_for(item)
    first = SQLiteRouteAPrefeasibilityStore(database)
    first.put_dossier("DOSSIER-PF-STORE", item)
    first.put_review("DOSSIER-PF-STORE", review)

    reopened = SQLiteRouteAPrefeasibilityStore(database)
    assert reopened.get_dossier("DOSSIER-PF-STORE") == item
    assert reopened.get_review(review.review_id) == review
    assert reopened.get_dossier_for_review(review.review_id) == item


def test_a3_store_exact_replay_is_idempotent(tmp_path):
    store = SQLiteRouteAPrefeasibilityStore(tmp_path / "canonical-scc.sqlite3")
    item = dossier()
    review = review_for(item)
    assert store.put_dossier("DOSSIER-PF-REPLAY", item) == "DOSSIER-PF-REPLAY"
    assert store.put_dossier("DOSSIER-PF-REPLAY", item) == "DOSSIER-PF-REPLAY"
    assert store.put_review("DOSSIER-PF-REPLAY", review) == review.review_id
    assert store.put_review("DOSSIER-PF-REPLAY", review) == review.review_id


def test_a3_store_rejects_changed_dossier_identity_or_content(tmp_path):
    store = SQLiteRouteAPrefeasibilityStore(tmp_path / "canonical-scc.sqlite3")
    item = dossier()
    store.put_dossier("DOSSIER-PF-CONFLICT", item)
    with pytest.raises(RouteAPrefeasibilityStoreError, match="integrity"):
        store.put_dossier("DOSSIER-PF-CONFLICT", replace(item, proposed_solution="Tampered"))
    with pytest.raises(RouteAPrefeasibilityStoreError, match="already bound"):
        store.put_dossier("DOSSIER-OTHER", item)


def test_a3_store_rejects_review_for_different_dossier(tmp_path):
    store = SQLiteRouteAPrefeasibilityStore(tmp_path / "canonical-scc.sqlite3")
    item = dossier()
    store.put_dossier("DOSSIER-PF-REVIEW", item)
    review = review_for(item)
    with pytest.raises(RouteAPrefeasibilityStoreError, match="does not match"):
        store.put_review("DOSSIER-PF-REVIEW", replace(review, project_id="PRJ-OTHER"))


def test_a3_scc_decision_binding_is_immutable_and_recoverable(tmp_path):
    database = tmp_path / "canonical-scc.sqlite3"
    item = dossier()
    review = review_for(item)
    store = SQLiteRouteAPrefeasibilityStore(database)
    store.put_dossier("DOSSIER-PF-BIND", item)
    store.put_review("DOSSIER-PF-BIND", review)
    binding = {
        "review_id": review.review_id,
        "decision_id": "SCC-DECISION-PF-1",
        "decision_record_digest_sha256": "a" * 64,
        "created_at": "2026-12-28T00:00:00+00:00",
    }
    store.bind_review_decision(**binding)
    store.bind_review_decision(**binding)
    assert SQLiteRouteAPrefeasibilityStore(database).get_review_decision_binding(review.review_id) == binding
    with pytest.raises(RouteAPrefeasibilityStoreError, match="already bound"):
        store.bind_review_decision(
            review_id=review.review_id, decision_id="SCC-DECISION-PF-2",
            decision_record_digest_sha256="b" * 64, created_at="2026-12-28T00:01:00+00:00",
        )


def test_a3_store_requires_file_backed_sqlite(tmp_path):
    with pytest.raises(ValueError, match="file-backed"):
        SQLiteRouteAPrefeasibilityStore(":memory:")
