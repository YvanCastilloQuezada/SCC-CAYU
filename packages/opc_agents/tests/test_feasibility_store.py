import pytest
from dataclasses import replace

from opc_agents.feasibility import (
    FeasibilityReviewDecision, build_feasibility_dossier, record_feasibility_review,
)
from opc_agents.feasibility_store import FeasibilityStoreError, SQLiteFeasibilityStore
from test_feasibility import sample_input


def _evidence():
    dossier = build_feasibility_dossier(sample_input())
    review = record_feasibility_review(
        dossier, review_id="REV-STAGE4-STORE",
        decision=FeasibilityReviewDecision.ACCEPTED,
        reviewer_ref="human:scc-reviewer",
        reviewed_digest_sha256=dossier.digest_sha256,
    )
    return dossier, review


def test_stage4_dossier_and_review_survive_database_reopen(tmp_path):
    database = tmp_path / "canonical-scc.sqlite3"
    dossier, review = _evidence()
    first = SQLiteFeasibilityStore(database)
    first.put_dossier("DOS-STAGE4-001", dossier)
    first.put_review("DOS-STAGE4-001", review)
    reopened = SQLiteFeasibilityStore(database)
    assert reopened.get_dossier("DOS-STAGE4-001") == dossier
    assert reopened.get_review(review.review_id) == review
    assert reopened.get_dossier_for_review(review.review_id) == dossier
    assert reopened.put_dossier("DOS-STAGE4-001", dossier) == "DOS-STAGE4-001"
    assert reopened.put_review("DOS-STAGE4-001", review) == review.review_id


def test_stage4_store_rejects_tampered_and_conflicting_dossier(tmp_path):
    store = SQLiteFeasibilityStore(tmp_path / "canonical-scc.sqlite3")
    dossier, _ = _evidence()
    store.put_dossier("DOS-STAGE4-002", dossier)
    with pytest.raises(FeasibilityStoreError, match="integrity"):
        store.put_dossier("DOS-STAGE4-002", replace(dossier, status="NOT_FEASIBLE"))
    with pytest.raises(FeasibilityStoreError, match="different content"):
        store.put_dossier("DOS-STAGE4-OTHER", dossier)


def test_stage4_review_must_match_exact_persisted_dossier(tmp_path):
    store = SQLiteFeasibilityStore(tmp_path / "canonical-scc.sqlite3")
    dossier, review = _evidence()
    store.put_dossier("DOS-STAGE4-003", dossier)
    with pytest.raises(FeasibilityStoreError, match="does not match"):
        store.put_review(
            "DOS-STAGE4-003",
            replace(review, feasibility_digest_sha256="0" * 64),
        )


def test_stage4_review_decision_binding_is_immutable_and_exact(tmp_path):
    store = SQLiteFeasibilityStore(tmp_path / "canonical-scc.sqlite3")
    dossier, review = _evidence()
    store.put_dossier("DOS-STAGE4-004", dossier)
    store.put_review("DOS-STAGE4-004", review)
    binding = {
        "review_id": review.review_id,
        "decision_id": "DEC-STAGE4-004",
        "decision_record_digest_sha256": "a" * 64,
        "created_at": "2026-12-28T00:00:00+00:00",
    }
    store.bind_review_decision(**binding)
    assert store.get_review_decision_binding(review.review_id) == binding
    store.bind_review_decision(**binding)
    with pytest.raises(FeasibilityStoreError, match="already bound"):
        store.bind_review_decision(
            review_id=review.review_id, decision_id="DEC-STAGE4-OTHER",
            decision_record_digest_sha256="b" * 64,
            created_at="2026-12-28T00:01:00+00:00",
        )


def test_stage4_store_rejects_memory_database(tmp_path):
    with pytest.raises(ValueError, match="file-backed"):
        SQLiteFeasibilityStore(":memory:")
