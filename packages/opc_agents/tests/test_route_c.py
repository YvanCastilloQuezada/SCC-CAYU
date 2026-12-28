import pytest
from dataclasses import replace

from opc_agents.route_c import (
    RouteCStageInput, RouteCWorkstream, RouteCValidationError,
    build_route_c_dossier, record_route_c_review,
    verify_route_c_dossier, verify_route_c_review,
    STAGE_DEFINITIONS,
)
from opc_agents.lifecycle_service import LifecycleGovernanceService


WORKSTREAMS = (
    RouteCWorkstream("new-api", "NEW", "owner:new", "Build new API"),
    RouteCWorkstream("legacy-core", "EXISTING", "owner:legacy", "Maintain existing core", existing_asset_id="asset-legacy-core"),
    RouteCWorkstream(
        "shared-auth", "SHARED", "owner:platform", "Shared authentication",
        ("new-api", "legacy-core"), "owner:provider", "owner:consumer", "asset-shared-auth",
    ),
)


def phase_input(stage, previous=None, previous_review=None, **overrides):
    deliverables = {
        key: f"Verified phase output for {key}, including owner, scope and measurable acceptance evidence."
        for key in STAGE_DEFINITIONS[stage]["deliverables"]
    }
    evidence = {key: (f"evidence://C{stage}/{key}",)
                for key in STAGE_DEFINITIONS[stage]["deliverables"]}
    values = dict(
        stage=stage, project_id="PRJ-C", request_id="REQ-C",
        workstreams=WORKSTREAMS, deliverables=deliverables, evidence_refs=evidence,
        previous_dossier=previous, previous_review=previous_review,
        workstream_decisions=None, interface_ids=("if-auth-v1",),
    )
    if stage == 6:
        values["workstream_decisions"] = {
            "new-api": "APPROVED", "legacy-core": "CONDITIONAL",
            "shared-auth": "APPROVED",
        }
    if stage == 10:
        values["snapshot_id"] = "SNAP-C-001"
        values["snapshot_digest_sha256"] = "c" * 64
    if stage == 11:
        values["authorized_workstream_ids"] = ("new-api", "shared-auth")
        values["snapshot_id"] = "SNAP-C-001"
        values["snapshot_digest_sha256"] = "c" * 64
        values["authorization_ref"] = "scc-auth://AUTH-C-001"
        values["dispatch_intent_ref"] = "cayu-intent://INT-C-001"
    if stage == 12:
        values["snapshot_id"] = "SNAP-C-001"
        values["snapshot_digest_sha256"] = "c" * 64
    values.update(overrides)
    return RouteCStageInput(**values)


def approve(dossier):
    return record_route_c_review(
        dossier, review_id=f"REV-C{dossier.stage}", decision="ACCEPTED",
        reviewer_ref=f"scc:reviewer:c{dossier.stage}",
        reviewed_digest_sha256=dossier.digest_sha256,
    )


def test_route_c_twelve_phases_are_sequential_and_digest_bound():
    previous = review = None
    for stage in range(1, 13):
        dossier = build_route_c_dossier(phase_input(stage, previous, review))
        assert verify_route_c_dossier(dossier)
        assert dossier.stage == stage
        review = approve(dossier)
        assert verify_route_c_review(review, dossier)
        if stage == 11:
            assert dossier.authorized_workstream_ids == ["new-api", "shared-auth"]
        if stage == 12:
            assert dossier.authorization_ref == previous.authorization_ref
            assert dossier.dispatch_intent_ref == previous.dispatch_intent_ref
        previous = dossier


def test_route_c_requires_new_and_existing_workstreams_and_shared_owners():
    invalid = (RouteCWorkstream("only-new", "NEW", "owner", "new scope"),)
    with pytest.raises(RouteCValidationError, match="NEW and one EXISTING"):
        build_route_c_dossier(phase_input(1, workstreams=invalid))
    invalid_shared = (
        RouteCWorkstream("new", "NEW", "owner", "scope"),
        RouteCWorkstream("old", "EXISTING", "owner", "scope", existing_asset_id="asset-old"),
        RouteCWorkstream("shared", "SHARED", "owner", "scope", ("new", "old"), existing_asset_id="asset-shared"),
    )
    with pytest.raises(RouteCValidationError, match="provider and consumer"):
        build_route_c_dossier(phase_input(1, workstreams=invalid_shared))


def test_route_c_rejects_orphan_dependencies_and_partition_drift():
    invalid = (
        RouteCWorkstream("new", "NEW", "owner", "scope", ("missing",)),
        RouteCWorkstream("old", "EXISTING", "owner", "scope", existing_asset_id="asset-old"),
    )
    with pytest.raises(RouteCValidationError, match="unknown dependency"):
        build_route_c_dossier(phase_input(1, workstreams=invalid))
    first = build_route_c_dossier(phase_input(1))
    review = approve(first)
    changed = WORKSTREAMS[:-1] + (
        RouteCWorkstream("different-shared", "SHARED", "owner", "scope", (),
                         "provider", "consumer", "asset-different"),
    )
    with pytest.raises(RouteCValidationError, match="identical"):
        build_route_c_dossier(phase_input(2, first, review, workstreams=changed))


def test_route_c_c6_requires_decision_for_every_workstream():
    first = build_route_c_dossier(phase_input(1))
    review = approve(first)
    second = build_route_c_dossier(phase_input(2, first, review))
    review2 = approve(second)
    third = build_route_c_dossier(phase_input(3, second, review2))
    review3 = approve(third)
    fourth = build_route_c_dossier(phase_input(4, third, review3))
    review4 = approve(fourth)
    fifth = build_route_c_dossier(phase_input(5, fourth, review4))
    review5 = approve(fifth)
    with pytest.raises(RouteCValidationError, match="one SCC decision"):
        build_route_c_dossier(phase_input(6, fifth, review5, workstream_decisions={"new-api": "APPROVED"}))


def test_route_c_c11_scope_must_match_approved_workstreams():
    previous = review = None
    for stage in range(1, 11):
        previous = build_route_c_dossier(phase_input(stage, previous, review))
        review = approve(previous)
    with pytest.raises(RouteCValidationError, match="exactly match"):
        build_route_c_dossier(phase_input(
            11, previous, review, authorized_workstream_ids=("legacy-core",),
        ))


def test_route_c_c11_requires_exact_snapshot_authorization_and_intent():
    previous = review = None
    for stage in range(1, 11):
        previous = build_route_c_dossier(phase_input(stage, previous, review))
        review = approve(previous)
    with pytest.raises(RouteCValidationError, match="authorization and dispatch intent"):
        build_route_c_dossier(phase_input(
            11, previous, review, authorization_ref="", dispatch_intent_ref=""
        ))


def test_route_c_conditional_acceptance_requires_conditions_and_does_not_unlock_next_stage():
    first = build_route_c_dossier(phase_input(1))
    conditional = record_route_c_review(
        first, review_id="REV-C1-COND", decision="ACCEPTED_WITH_CONDITIONS",
        reviewer_ref="scc:reviewer:c1", reviewed_digest_sha256=first.digest_sha256,
        conditions=("Resolve the data ownership exception",),
    )
    assert verify_route_c_review(conditional, first)
    with pytest.raises(RouteCValidationError, match="requires explicit conditions"):
        record_route_c_review(
            first, review_id="REV-C1-EMPTY", decision="ACCEPTED_WITH_CONDITIONS",
            reviewer_ref="scc:reviewer:c1", reviewed_digest_sha256=first.digest_sha256,
        )
    with pytest.raises(RouteCValidationError, match="exact SCC ACCEPTED"):
        build_route_c_dossier(phase_input(2, first, conditional))


def test_route_c_review_cannot_be_replayed_for_another_dossier():
    first = build_route_c_dossier(phase_input(1))
    review = approve(first)
    tampered = replace(first, deliverables={**first.deliverables, "mandate": "tampered"})
    assert not verify_route_c_dossier(tampered)
    assert not verify_route_c_review(review, tampered)


def test_lifecycle_service_has_twelve_real_route_c_contracts(tmp_path):
    from opc_agents.governance_gate import SQLiteGovernanceStore
    store = SQLiteGovernanceStore(tmp_path / "c.sqlite3", lambda _: None)
    service = LifecycleGovernanceService(store)
    assert set(service.route_c_contracts) == set(range(1, 13))
    assert all(contract.verify_dossier is not None for contract in service.route_c_contracts.values())
