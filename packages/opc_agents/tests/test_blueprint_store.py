from dataclasses import replace

import pytest

from opc_agents.blueprint_store import BlueprintStoreError, SQLiteBlueprintStore
from opc_agents.product_blueprint import (
    ReviewDecision, record_blueprint_review,
)
from test_product_blueprint import sample_input
from opc_agents.product_blueprint import build_product_blueprint


def test_stage3_blueprint_and_review_survive_database_reopen(tmp_path):
    database = tmp_path / "canonical-scc.sqlite3"
    blueprint = build_product_blueprint(sample_input())
    review = record_blueprint_review(
        blueprint, review_id="REV-STAGE3-STORE",
        decision=ReviewDecision.ACCEPTED,
        reviewer_ref="human:scc-reviewer",
        reviewed_digest_sha256=blueprint.digest_sha256,
    )
    first = SQLiteBlueprintStore(database)
    first.put_blueprint("BP-STAGE3-001", blueprint)
    first.put_review("BP-STAGE3-001", review)

    reopened = SQLiteBlueprintStore(database)
    assert reopened.get_blueprint("BP-STAGE3-001") == blueprint
    assert reopened.get_review("REV-STAGE3-STORE") == review
    assert reopened.get_blueprint_for_review("REV-STAGE3-STORE") == blueprint
    assert reopened.put_blueprint("BP-STAGE3-001", blueprint) == "BP-STAGE3-001"
    assert reopened.put_review("BP-STAGE3-001", review) == review.review_id


def test_stage3_store_rejects_tampered_or_conflicting_blueprint(tmp_path):
    store = SQLiteBlueprintStore(tmp_path / "canonical-scc.sqlite3")
    blueprint = build_product_blueprint(sample_input())
    store.put_blueprint("BP-STAGE3-002", blueprint)
    with pytest.raises(BlueprintStoreError, match="integrity"):
        store.put_blueprint(
            "BP-STAGE3-002", replace(blueprint, product_name="tampered")
        )
    with pytest.raises(BlueprintStoreError, match="different content"):
        store.put_blueprint("BP-STAGE3-OTHER", blueprint)


def test_stage3_review_must_match_exact_persisted_blueprint(tmp_path):
    store = SQLiteBlueprintStore(tmp_path / "canonical-scc.sqlite3")
    blueprint = build_product_blueprint(sample_input())
    store.put_blueprint("BP-STAGE3-003", blueprint)
    review = record_blueprint_review(
        blueprint, review_id="REV-STAGE3-003",
        decision=ReviewDecision.ACCEPTED,
        reviewer_ref="human:scc-reviewer",
        reviewed_digest_sha256=blueprint.digest_sha256,
    )
    store.put_review("BP-STAGE3-003", review)
    with pytest.raises(BlueprintStoreError, match="does not match"):
        store.put_review(
            "BP-STAGE3-003", replace(review, blueprint_digest_sha256="0" * 64)
        )


def test_stage3_review_decision_binding_is_append_only_and_exact(tmp_path):
    store = SQLiteBlueprintStore(tmp_path / "canonical-scc.sqlite3")
    blueprint = build_product_blueprint(sample_input())
    review = record_blueprint_review(
        blueprint, review_id="REV-STAGE3-004",
        decision=ReviewDecision.ACCEPTED,
        reviewer_ref="human:scc-reviewer",
        reviewed_digest_sha256=blueprint.digest_sha256,
    )
    store.put_blueprint("BP-STAGE3-004", blueprint)
    store.put_review("BP-STAGE3-004", review)
    binding = {
        "review_id": review.review_id,
        "decision_id": "DEC-STAGE3-004",
        "decision_record_digest_sha256": "a" * 64,
        "created_at": "2026-12-28T00:00:00+00:00",
    }
    store.bind_review_decision(**binding)
    assert store.get_review_decision_binding(review.review_id) == binding
    store.bind_review_decision(**binding)
    with pytest.raises(BlueprintStoreError, match="already bound"):
        store.bind_review_decision(
            review_id=review.review_id, decision_id="DEC-STAGE3-OTHER",
            decision_record_digest_sha256="b" * 64,
            created_at="2026-12-28T00:01:00+00:00",
        )
