import pytest
from dataclasses import replace

from opc_agents.route_b import (
    STAGE_DEFINITIONS, RouteBEvidence, RouteBFinding, RouteBChange, RouteBInput,
    RouteBValidationError, RouteBDecision, InterventionStrategy,
    build_route_b_dossier, verify_route_b_dossier,
    record_route_b_review, verify_route_b_review,
)

def stage_input(stage, previous=None, review=None, **overrides):
    deliverables = {
        key: f"Documented {key} with scope, owner and measurable outcome"
        for key in STAGE_DEFINITIONS[stage]["deliverables"]
    }
    evidence = tuple(
        RouteBEvidence(f"E-{stage}-{i}", f"Evidence for {key}",
            f"artifact://{stage}/{key}", "2026-12-18T10:00:00+00:00",
            "repository inspection", "VERIFIED")
        for i, key in enumerate(STAGE_DEFINITIONS[stage]["deliverables"], 1)
    )
    refs = {
        key: (f"artifact://{stage}/{key}",)
        for key in STAGE_DEFINITIONS[stage]["deliverables"]
    }
    values = dict(
        stage=stage, project_id="PRJ-B", request_id="REQ-B", product_id="PROD-EXISTING-01",
        product_version="v2.4.1", previous_dossier=previous, previous_review=review,
        deliverables=deliverables, deliverable_evidence_refs=refs, evidence=evidence,
        findings=(), changes=(), risks=("Operational continuity risk assessed",),
        dependencies=("Existing repository and deployment inventory",),
        unresolved_questions=(), acceptance_criteria=("Output checked against source evidence",),
        selected_strategy="", human_authorization_refs=(),
    )
    if stage == 3:
        values["selected_strategy"] = InterventionStrategy.MODERNIZE.value
    if stage == 6:
        values["changes"] = ()
        values["validated_change_ids"] = tuple(
            item["change_id"] for item in (previous.changes if previous else ())
        )
    if stage == 5:
        values["changes"] = (RouteBChange(
            "CHG-001", "Refactor authentication boundary", "component:auth",
            "v2.4.1", "v2.4.2-rc1", "agent:implementation",
            ("src/auth", "tests/auth"), ("artifact://test:auth-regression:001",),
            "rollback:release-v2.4.1", False),)
        values["evidence"] = evidence + (
            RouteBEvidence(
                "E-5-TEST", "Executed authentication regression test",
                "artifact://test:auth-regression:001",
                "2026-12-18T10:05:00+00:00", "pytest execution record", "VERIFIED",
            ),
        )
    if stage in {6, 7}:
        values["acceptance_criteria"] = ("Operational acceptance owner assigned",)
    values.update(overrides)
    return RouteBInput(**values)

def approve(dossier):
    return record_route_b_review(
        dossier, review_id=f"REV-B{dossier.stage}",
        decision=RouteBDecision.ACCEPTED, reviewer_ref=f"scc:reviewer-b{dossier.stage}",
        reviewed_digest_sha256=dossier.digest_sha256)


def accepted_predecessor(target_stage):
    previous = review = None
    for stage in range(1, target_stage):
        previous = build_route_b_dossier(stage_input(stage, previous, review))
        review = approve(previous)
    return previous, review

def test_route_b_seven_stages_are_sequential_and_digest_bound():
    previous = review = None
    for stage in range(1, 8):
        dossier = build_route_b_dossier(stage_input(stage, previous, review))
        assert dossier.stage == stage
        assert dossier.read_only_diagnosis is (stage == 1)
        assert dossier.funding_authorized is False
        assert dossier.external_actions_authorized is False
        assert verify_route_b_dossier(dossier)
        review = approve(dossier)
        assert verify_route_b_review(review, dossier)
        previous = dossier

def test_b1_is_read_only():
    data = stage_input(1, changes=(RouteBChange(
        "CHG-1", "Modify code", "auth", "v1", "v2", "agent",
        ("src",), ("test:1",), "rollback:1"),))
    with pytest.raises(RouteBValidationError, match="read-only"):
        build_route_b_dossier(data)

def test_each_deliverable_requires_evidence_reference():
    data = stage_input(1)
    refs = dict(data.deliverable_evidence_refs)
    refs["repository_inventory"] = ()
    with pytest.raises(RouteBValidationError, match="cannot be empty"):
        build_route_b_dossier(replace(data, deliverable_evidence_refs=refs))

def test_finding_cannot_reference_unknown_evidence():
    data = stage_input(1, findings=(RouteBFinding(
        "F-1", "Unknown", "Evidence missing", "HIGH", "HIGH", "High impact",
        ("E-NOT-THERE",)),))
    with pytest.raises(RouteBValidationError, match="unknown evidence"):
        build_route_b_dossier(data)

def test_b3_requires_explicit_intervention_strategy():
    previous, review = accepted_predecessor(3)
    data = stage_input(3, previous, review, selected_strategy="")
    with pytest.raises(RouteBValidationError, match="valid selected intervention strategy"):
        build_route_b_dossier(data)

def test_b5_requires_registered_change_and_test_evidence():
    previous, review = accepted_predecessor(5)
    data = stage_input(5, previous, review, changes=())
    with pytest.raises(RouteBValidationError, match="at least one"):
        build_route_b_dossier(data)
    bad_change = RouteBChange("CHG", "Fix", "auth", "v1", "v2", "agent",
        ("src/auth",), (), "rollback:1")
    with pytest.raises(RouteBValidationError, match="test evidence"):
        build_route_b_dossier(stage_input(5, previous, review, changes=(bad_change,)))

def test_external_effect_requires_authorization_reference():
    change = RouteBChange("CHG-EXT", "Production migration", "db", "v1", "v2",
        "agent", ("database",), ("test:migration",), "rollback:db", True)
    previous, review = accepted_predecessor(5)
    with pytest.raises(RouteBValidationError, match="authorization references"):
        build_route_b_dossier(stage_input(5, previous, review, changes=(change,)))
    dossier = build_route_b_dossier(stage_input(
        5, previous, review, changes=(change,), human_authorization_refs=("scc-approval:external-1",)))
    assert dossier.external_actions_authorized is False

def test_conditional_review_does_not_unlock_next_stage():
    b1 = build_route_b_dossier(stage_input(1))
    conditional = record_route_b_review(
        b1, review_id="REV-B1-COND",
        decision=RouteBDecision.ACCEPTED_WITH_CONDITIONS,
        reviewer_ref="scc:reviewer", reviewed_digest_sha256=b1.digest_sha256,
        conditions=("Complete production data inventory",))
    with pytest.raises(RouteBValidationError, match="exact SCC ACCEPTED"):
        build_route_b_dossier(stage_input(2, b1, conditional))

def test_cannot_skip_stage_or_switch_product():
    b1 = build_route_b_dossier(stage_input(1))
    review = approve(b1)
    with pytest.raises(RouteBValidationError, match="requires B2"):
        build_route_b_dossier(stage_input(3, b1, review))
    with pytest.raises(RouteBValidationError, match="identity mismatch"):
        build_route_b_dossier(stage_input(2, b1, review, product_id="OTHER-PRODUCT"))

def test_dossier_and_review_tampering_is_detected():
    b1 = build_route_b_dossier(stage_input(1))
    review = approve(b1)
    assert not verify_route_b_dossier(replace(b1, product_version="tampered"))
    assert not verify_route_b_review(replace(review, reviewer_ref="spoofed"), b1)

def test_unverified_evidence_keeps_stage_conditional():
    data = stage_input(1)
    evidence = tuple(replace(item, verification_status="DECLARED_UNVERIFIED")
                     for item in data.evidence)
    dossier = build_route_b_dossier(replace(data, evidence=evidence))
    assert dossier.status == "CONDITIONAL"
    with pytest.raises(RouteBValidationError, match="only READY_FOR_SCC_REVIEW"):
        record_route_b_review(dossier, review_id="REV", decision=RouteBDecision.ACCEPTED,
            reviewer_ref="scc:reviewer", reviewed_digest_sha256=dossier.digest_sha256)


def test_b5_requires_verified_evidence_not_only_test_reference_strings():
    previous, review = accepted_predecessor(5)
    data = stage_input(5, previous, review)
    evidence = tuple(replace(item, verification_status="DECLARED_UNVERIFIED")
                     for item in data.evidence)
    dossier = build_route_b_dossier(replace(data, evidence=evidence))
    assert dossier.status == "CONDITIONAL"
    with pytest.raises(RouteBValidationError, match="only READY_FOR_SCC_REVIEW"):
        record_route_b_review(dossier, review_id="REV-B5-UNVERIFIED",
            decision=RouteBDecision.ACCEPTED, reviewer_ref="scc:reviewer",
            reviewed_digest_sha256=dossier.digest_sha256)


def test_b1_rejects_execution_authorization_refs():
    with pytest.raises(RouteBValidationError, match="read-only"):
        build_route_b_dossier(stage_input(1, human_authorization_refs=("approval:1",)))


def test_route_b_verifier_rejects_forged_status_and_structure():
    dossier = build_route_b_dossier(stage_input(1))
    assert not verify_route_b_dossier(replace(dossier, status="READY_FOR_SCC_REVIEW",
        unresolved_questions=["Unresolved"])) 


def test_b6_requires_a_previously_accepted_b5_change_set():
    b1 = build_route_b_dossier(stage_input(1))
    r1 = approve(b1)
    previous = b1
    review = r1
    for stage in (2, 3, 4):
        previous = build_route_b_dossier(stage_input(stage, previous, review))
        review = approve(previous)
    with pytest.raises(RouteBValidationError, match="B5"):
        build_route_b_dossier(stage_input(6, previous, review))


def test_b5_rejects_unverified_change_test_evidence():
    previous, review = accepted_predecessor(5)
    data = stage_input(5, previous, review)
    evidence = tuple(
        replace(item, source_ref="artifact://other-evidence")
        if item.evidence_id == "E-5-TEST" else item
        for item in data.evidence)
    dossier = build_route_b_dossier(replace(data, evidence=evidence))
    assert dossier.status == "CONDITIONAL"
    with pytest.raises(RouteBValidationError, match="only READY_FOR_SCC_REVIEW"):
        record_route_b_review(dossier, review_id="REV-B5-TEST-UNVERIFIED",
            decision=RouteBDecision.ACCEPTED, reviewer_ref="scc:reviewer",
            reviewed_digest_sha256=dossier.digest_sha256)


def test_deliverable_evidence_reference_must_exist_in_evidence_register():
    data = stage_input(1)
    refs = dict(data.deliverable_evidence_refs)
    refs["repository_inventory"] = ("artifact://missing/repository-inventory",)
    with pytest.raises(RouteBValidationError, match="not present in the evidence register"):
        build_route_b_dossier(replace(data, deliverable_evidence_refs=refs))


def test_duplicate_evidence_source_is_rejected():
    data = stage_input(1)
    duplicate = replace(data.evidence[1], source_ref=data.evidence[0].source_ref)
    with pytest.raises(RouteBValidationError, match="duplicate evidence source_ref"):
        build_route_b_dossier(replace(data, evidence=(data.evidence[0], duplicate, *data.evidence[2:])))


def test_b6_must_name_every_b5_change_as_validated():
    previous = review = None
    for stage in range(1, 6):
        previous = build_route_b_dossier(stage_input(stage, previous, review))
        review = approve(previous)
    with pytest.raises(RouteBValidationError, match="every B5 change"):
        build_route_b_dossier(stage_input(6, previous, review, validated_change_ids=()))


def test_placeholder_route_b_deliverable_is_rejected():
    data = stage_input(1)
    deliverables = dict(data.deliverables)
    deliverables["repository_inventory"] = "TBD"
    with pytest.raises(RouteBValidationError, match="substantive content"):
        build_route_b_dossier(replace(data, deliverables=deliverables))


def test_external_effect_flag_must_be_a_real_boolean():
    change = RouteBChange("CHG-BOOL", "Production operation", "db", "v1", "v2",
        "agent", ("database",), ("artifact://test:auth-regression:001",),
        "rollback:db", "false")
    previous, review = accepted_predecessor(5)
    with pytest.raises(RouteBValidationError, match="must be boolean"):
        build_route_b_dossier(stage_input(
            5, previous, review, changes=(change,),
            human_authorization_refs=("scc-approval:1",)))


def test_evidence_timestamp_must_include_timezone():
    data = stage_input(1)
    evidence = (replace(data.evidence[0], observed_at="2026-12-18T10:00:00"), *data.evidence[1:])
    with pytest.raises(RouteBValidationError, match="explicit timezone"):
        build_route_b_dossier(replace(data, evidence=evidence))



def test_route_b_verifier_rejects_non_boolean_external_effect_even_with_valid_digest():
    import hashlib
    import json

    previous, review = accepted_predecessor(5)
    b5 = build_route_b_dossier(stage_input(5, previous, review))
    changes = [dict(item) for item in b5.changes]
    changes[0]["external_effect"] = "false"
    forged = replace(b5, changes=changes, digest_sha256="")
    body = forged.__dict__.copy()
    body.pop("digest_sha256")
    digest = hashlib.sha256(json.dumps(
        body, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")).hexdigest()
    forged = replace(forged, digest_sha256=digest)
    assert not verify_route_b_dossier(forged)


def test_change_execution_records_are_rejected_outside_b5():
    change = RouteBChange(
        "CHG-OUTSIDE-B5", "Modify an existing component", "component:api",
        "v1", "v2", "agent:implementation", ("src/api",),
        ("artifact://test:api:001",), "rollback:v1", False,
    )
    b1 = build_route_b_dossier(stage_input(1))
    review = approve(b1)
    with pytest.raises(RouteBValidationError, match="only valid in B5"):
        build_route_b_dossier(stage_input(2, b1, review, changes=(change,)))


def test_route_b_store_persists_immutable_dossier_and_review_across_reopen(tmp_path):
    from opc_agents.route_b_store import RouteBStoreError, SQLiteRouteBStore

    dossier = build_route_b_dossier(stage_input(1))
    review = approve(dossier)
    database = tmp_path / "scc.sqlite3"
    first = SQLiteRouteBStore(database)
    first.put_dossier("dossier-b1", dossier)
    first.put_review("dossier-b1", review)

    reopened = SQLiteRouteBStore(database)
    assert reopened.get_dossier("dossier-b1") == dossier
    assert reopened.get_review(review.review_id) == review
    assert reopened.get_dossier_for_review(review.review_id) == dossier
    assert reopened.put_dossier("dossier-b1", dossier) == "dossier-b1"
    changed = build_route_b_dossier(stage_input(1, product_version="v2.4.2"))
    with pytest.raises(RouteBStoreError, match="different content"):
        reopened.put_dossier("dossier-b1", changed)


def test_route_b_store_requires_exact_review_and_immutable_decision_binding(tmp_path):
    from opc_agents.route_b_store import RouteBStoreError, SQLiteRouteBStore

    store = SQLiteRouteBStore(tmp_path / "scc.sqlite3")
    dossier = build_route_b_dossier(stage_input(1))
    review = approve(dossier)
    store.put_dossier("dossier-b1", dossier)
    store.put_review("dossier-b1", review)
    binding = {
        "review_id": review.review_id,
        "decision_id": "decision-b1",
        "decision_record_digest_sha256": "a" * 64,
        "created_at": "2026-12-28T00:00:00+00:00",
    }
    store.bind_review_decision(**binding)
    assert store.get_review_decision_binding(review.review_id) == binding
    store.bind_review_decision(**binding)
    with pytest.raises(RouteBStoreError, match="already bound"):
        store.bind_review_decision(
            review_id=review.review_id, decision_id="decision-b1-other",
            decision_record_digest_sha256="b" * 64,
            created_at="2026-12-28T00:01:00+00:00",
        )


def test_route_b_store_rejects_review_not_bound_to_persisted_dossier(tmp_path):
    from opc_agents.route_b_store import RouteBStoreError, SQLiteRouteBStore

    store = SQLiteRouteBStore(tmp_path / "scc.sqlite3")
    dossier = build_route_b_dossier(stage_input(1))
    store.put_dossier("dossier-b1", dossier)
    review = approve(dossier)
    forged = replace(review, decision=RouteBDecision.REJECTED, comments=["Rejected"])
    with pytest.raises(RouteBStoreError, match="does not match"):
        store.put_review("dossier-b1", forged)


def test_route_b_lifecycle_persists_and_binds_exact_human_scc_decision(tmp_path):
    from opc_agents.governance_gate import Principal, SQLiteGovernanceStore
    from opc_agents.lifecycle_service import build_route_b_lifecycle_service

    principals = {
        "human-owner": Principal(
            "human:owner", "HUMAN",
            frozenset({"scc.governance.approve", "scc.governance.transition"}),
            frozenset({"PRJ-B"}),
        ),
        "transition-only": Principal(
            "human:auditor", "HUMAN",
            frozenset({"scc.governance.transition"}),
            frozenset({"PRJ-B"}),
        ),
    }
    database = tmp_path / "canonical-scc.sqlite3"
    governance = SQLiteGovernanceStore(database, lambda credential: principals.get(credential))
    lifecycle = build_route_b_lifecycle_service(governance_store=governance)
    dossier = build_route_b_dossier(stage_input(1))
    review = approve(dossier)
    governance.record_decision(
        credential="human-owner", decision_id="DEC-B1",
        idempotency_key="DEC-B1-IDEM", project_id=dossier.project_id,
        request_id=dossier.request_id, route="B", stage=1,
        dossier_digest_sha256=dossier.digest_sha256, decision="APPROVED",
        rationale="Human SCC approval of the exact Route B dossier.",
    )
    transition = lifecycle.advance(
        credential="human-owner", route="B", dossier=dossier, review=review,
        decision_id="DEC-B1", transition_id="TR-B1",
        idempotency_key="TR-B1-IDEM",
    )
    assert transition["route"] == "B"
    assert lifecycle.route_b_store.get_dossier_for_review(review.review_id) == dossier
    binding = lifecycle.route_b_store.get_review_decision_binding(review.review_id)
    assert binding["decision_id"] == "DEC-B1"
    assert binding["decision_record_digest_sha256"] == transition["approval_record_digest_sha256"]
    resolved = lifecycle.resolve_approved_route_b_stage(
        credential="transition-only", review_id=review.review_id,
    )
    assert resolved["dossier"] == dossier
    assert resolved["review"] == review
    assert resolved["transition"]["transition_digest_sha256"] == transition["transition_digest_sha256"]


def test_route_b_lifecycle_fails_closed_without_canonical_store(tmp_path):
    from opc_agents.governance_gate import Principal, SQLiteGovernanceStore
    from opc_agents.lifecycle_service import LifecycleGovernanceService, LifecycleServiceError

    principal = Principal(
        "human:owner", "HUMAN",
        frozenset({"scc.governance.approve", "scc.governance.transition"}),
        frozenset({"PRJ-B"}),
    )
    governance = SQLiteGovernanceStore(tmp_path / "scc.sqlite3", lambda credential: principal if credential == "owner" else None)
    service = LifecycleGovernanceService(governance)
    dossier = build_route_b_dossier(stage_input(1))
    review = approve(dossier)
    governance.record_decision(
        credential="owner", decision_id="DEC-B-MISSING-STORE",
        idempotency_key="DEC-B-MISSING-STORE-IDEM", project_id=dossier.project_id,
        request_id=dossier.request_id, route="B", stage=1,
        dossier_digest_sha256=dossier.digest_sha256, decision="APPROVED",
        rationale="Human SCC approval of exact Route B dossier.",
    )
    with pytest.raises(LifecycleServiceError, match="registry is not configured"):
        service.advance(
            credential="owner", route="B", dossier=dossier, review=review,
            decision_id="DEC-B-MISSING-STORE", transition_id="TR-B",
            idempotency_key="TR-B-IDEM",
        )


def test_route_b_store_resolves_exact_scope_and_rejects_ambiguous_versions(tmp_path):
    from opc_agents.route_b_store import RouteBStoreError, SQLiteRouteBStore

    store = SQLiteRouteBStore(tmp_path / "scc.sqlite3")
    dossier = build_route_b_dossier(stage_input(1))
    store.put_dossier("dossier-b1", dossier)
    assert store.get_dossier_by_scope(
        project_id=dossier.project_id, request_id=dossier.request_id, stage=1,
    ) == dossier
    with pytest.raises(RouteBStoreError, match="multiple dossier versions"):
        changed = build_route_b_dossier(stage_input(
            1, product_version="v2.4.2",
        ))
        store.put_dossier("dossier-b1-v2", changed)
        store.get_dossier_by_scope(
            project_id=dossier.project_id, request_id=dossier.request_id, stage=1,
        )


def test_route_b_store_lists_only_reviews_verified_against_selected_dossier(tmp_path):
    from opc_agents.route_b_store import SQLiteRouteBStore

    store = SQLiteRouteBStore(tmp_path / "scc.sqlite3")
    dossier = build_route_b_dossier(stage_input(1))
    review = approve(dossier)
    store.put_dossier("dossier-b1", dossier)
    store.put_review("dossier-b1", review)
    assert store.list_reviews_for_dossier("dossier-b1") == (review,)
