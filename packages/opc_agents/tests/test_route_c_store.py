from dataclasses import replace

import pytest

from opc_agents.route_c import (
    RouteCStageInput, RouteCWorkstream, STAGE_DEFINITIONS,
    build_route_c_dossier, record_route_c_review,
)
from opc_agents.route_c_store import RouteCStoreError, SQLiteRouteCStore


def make_dossier():
    deliverables = {
        key: f"Verified evidence output for {key}."
        for key in STAGE_DEFINITIONS[1]["deliverables"]
    }
    evidence = {
        key: (f"evidence://C1/{key}",)
        for key in STAGE_DEFINITIONS[1]["deliverables"]
    }
    return build_route_c_dossier(RouteCStageInput(
        stage=1,
        project_id="PRJ-STORE",
        request_id="REQ-STORE",
        workstreams=(
            RouteCWorkstream("new-api", "NEW", "owner:new", "New API scope"),
            RouteCWorkstream("legacy-core", "EXISTING", "owner:legacy", "Existing core scope", existing_asset_id="asset-legacy-core"),
            RouteCWorkstream(
                "shared-contract", "SHARED", "owner:shared", "Shared interface scope",
                provider_owner="owner:provider", consumer_owner="owner:consumer",
                existing_asset_id="asset-shared-contract",
            ),
        ),
        deliverables=deliverables,
        evidence_refs=evidence,
    ))


def test_route_c_dossier_and_review_survive_reopen_and_remain_immutable(tmp_path):
    database = tmp_path / "scc.sqlite3"
    dossier = make_dossier()
    review = record_route_c_review(
        dossier,
        review_id="review-store-1",
        decision="ACCEPTED",
        reviewer_ref="scc:reviewer-1",
        reviewed_digest_sha256=dossier.digest_sha256,
    )
    first = SQLiteRouteCStore(database)
    first.put_dossier("dossier-store-1", dossier)
    first.put_review("dossier-store-1", review)

    reopened = SQLiteRouteCStore(database)
    assert reopened.get_dossier("dossier-store-1") == dossier
    assert reopened.get_review("review-store-1") == review
    assert reopened.get_dossier_by_scope(
        project_id="PRJ-STORE", request_id="REQ-STORE", stage=1
    ) == dossier

    changed = replace(dossier, status="ALTERED")
    with pytest.raises(RouteCStoreError, match="integrity verification"):
        reopened.put_dossier("dossier-store-1", changed)


def test_route_c_review_cannot_be_stored_against_another_dossier(tmp_path):
    store = SQLiteRouteCStore(tmp_path / "scc.sqlite3")
    dossier = make_dossier()
    store.put_dossier("dossier-store-1", dossier)
    review = record_route_c_review(
        dossier,
        review_id="review-store-1",
        decision="ACCEPTED",
        reviewer_ref="scc:reviewer-1",
        reviewed_digest_sha256=dossier.digest_sha256,
    )
    with pytest.raises(RouteCStoreError, match="does not match"):
        store.put_review("dossier-store-1", replace(review, decision="REJECTED"))

def test_route_c_review_governance_decision_binding_is_immutable_and_exact(tmp_path):
    store = SQLiteRouteCStore(tmp_path / "scc.sqlite3")
    dossier = make_dossier()
    store.put_dossier("dossier-store-1", dossier)
    review = record_route_c_review(
        dossier, review_id="review-bound-1", decision="ACCEPTED",
        reviewer_ref="scc:reviewer-1", reviewed_digest_sha256=dossier.digest_sha256,
    )
    store.put_review("dossier-store-1", review)
    binding = {
        "review_id": review.review_id,
        "decision_id": "decision-human-1",
        "decision_record_digest_sha256": "a" * 64,
        "created_at": "2026-12-26T00:00:00+00:00",
    }
    store.bind_review_decision(**binding)
    assert store.get_review_decision_binding(review.review_id) == binding
    store.bind_review_decision(**binding)
    with pytest.raises(RouteCStoreError, match="already bound"):
        store.bind_review_decision(
            review_id=review.review_id, decision_id="decision-human-2",
            decision_record_digest_sha256="b" * 64,
            created_at="2026-12-26T00:01:00+00:00",
        )
    assert store.get_dossier_for_review(review.review_id) == dossier
