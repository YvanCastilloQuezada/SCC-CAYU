from __future__ import annotations

import pytest

from scc_core.design_standard import (
    CRITICAL_CONTROLS, DESIGN_ARTIFACTS, DesignStandardStore,
)
from scc_core.errors import ConflictError, NotFoundError, ValidationError
from scc_core.store import SQLiteStore
from scc_core.execution_governance import ExecutionGovernanceStore
from scc_core.project_director import ProjectDirectorStore
from scc_core.planning import PlannedTask
from datetime import datetime, timedelta, timezone


def setup(tmp_path):
    db = tmp_path / "scc.sqlite3"
    core = SQLiteStore(db)
    project = core.create_project("Design standard test")
    return db, project, DesignStandardStore(db)


def persist_test_execution_verification(db, snapshot, verified_by="independent-execution-verifier"):
    """Seed the persisted verification prerequisite for acceptance-invariant tests."""
    import sqlite3

    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO design_verifications VALUES(?,?,?,?,?,?,?,?)",
            ("verification-test", snapshot.snapshot_id, snapshot.digest,
             "authorization-test", "intent-test", '{"fixture":"verified"}',
             verified_by, "2026-12-27T00:00:00+00:00"),
        )
        conn.execute(
            "UPDATE design_snapshots SET status='VERIFIED' WHERE snapshot_id=?",
            (snapshot.snapshot_id,),
        )


def phase_evidence(route, phase, review_id="formal-review-1"):
    fields = {
        0: {"mandate": "approved mandate", "sponsor": "sponsor",
            "problem_statement": "problem"},
        1: {"research_findings": "validated research", "user_segments": ["users"],
            "alternatives": ["option-a"], "research_sources": ["interview:1"],
            "sample_size": 12, "confidence": 0.85, "limitations": "small sample"},
        2: {"options": ["option-a"], "constraints": ["budget"],
            "preliminary_cost": 1000, "preliminary_risk": "medium",
            "cost_range": 1200, "benefit_hypothesis": "measurable benefit",
            "option_comparison": {"criteria": ["cost", "risk"]}},
        3: {"technical_assessment": "feasible", "economic_assessment": "viable",
            "schedule": "plan", "risk_assessment": "medium",
            "total_cost_of_ownership": 5000, "dependencies": ["platform"],
            "sensitivity_analysis": {"cost_plus_20": "viable"},
            "delivery_capacity": 1},
        4: {"decision_ref": "decision-1", "decision": "GO",
            "rationale": "supported", "decision_criteria": ["value", "risk"],
            "rejected_options": ["option-b"], "conditions": ["monthly review"],
            "decision_owner": "investment-committee"},
        5: {"requirements": ["r1"], "scope": "scope",
            "success_metrics": ["metric"], "out_of_scope": ["legacy rewrite"],
            "acceptance_criteria": ["criterion-1"], "prioritization": ["r1"],
            "traceability": ["r1->metric"]},
        6: {"ux": "flows", "ui": "screens", "architecture": "design",
            "adr_refs": ["adr-1"], "accessibility": "WCAG 2.2 AA",
            "usability_validation": "validated with users",
            "architecture_quality_attributes": {"availability": "99.9%"},
            "design_system_refs": ["design-system:v1"]},
        7: {"threat_model": "threats", "integration_contracts": ["api"],
            "test_strategy": "tests", "data_classification": "confidential",
            "security_controls": ["least-privilege"], "privacy_assessment": "completed",
            "failure_modes": ["provider outage"], "observability": "logs metrics traces"},
        8: {"review_id": review_id},
        9: {"technical_specification": "spec", "implementation_plan": "plan",
            "baseline_acceptance_criteria": ["criteria"],
            "release_strategy": "phased", "rollback_strategy": "revert",
            "resource_baseline": {"engineers": 2}, "change_control": "formal change board"},
    }
    result = dict(fields[phase])
    result.setdefault("evidence_refs", [f"evidence:phase:{phase}"])
    if phase == 0:
        key = {"A": "new_product_case", "B": "existing_product_assessment",
               "C": "hybrid_workstreams", "Q": "quality_signal"}[route]
        result[key] = {"case": "validated", "owner": "sponsor"}
    if route == "Q" and phase in range(1, 10):
        q_fields = {
            1: {"defect_taxonomy": ["functional"], "affected_population": ["users"],
                "quality_baseline": 0.72, "target_quality": 0.98},
            2: {"containment_options": ["disable faulty path"],
                "quality_risk_register": ["data loss"]},
            3: {"root_cause_analysis": "race condition", "corrective_cost_model": "two sprints",
                "recurrence_probability": 0.2},
            4: {"quality_decision_owner": "quality-board",
                "residual_risk_acceptance": "no material residual risk"},
            5: {"corrective_requirements": ["fix race"], "regression_acceptance_criteria": ["replay passes"]},
            6: {"quality_user_journeys": ["critical path"], "accessibility_regression": "keyboard tested"},
            7: {"regression_test_matrix": ["unit", "integration"], "security_regression": ["authz"],
                "quality_observability": "error budget dashboard"},
            8: {"independent_quality_assessor": "assessor-2"},
            9: {"quality_exit_thresholds": "zero critical defects", "monitoring_window": "30 days",
                "reopen_triggers": ["critical regression"]},
        }
        result.update(q_fields[phase])
    return result


def add_complete_package(store, project_id):
    for kind in DESIGN_ARTIFACTS:
        artifact_id = store.record_artifact(
            project_id=project_id, artifact_type=kind,
            content={"purpose": f"Validated {kind}", "version": 1},
            owner_id="designer", evidence_refs=[f"evidence:{kind.lower()}"],
        )
        store.review_artifact(artifact_id=artifact_id, reviewer_id="independent-reviewer",
                              decision="REVIEWED", rationale="Artifact reviewed against its evidence.")
    for key in CRITICAL_CONTROLS:
        store.record_control(
            project_id=project_id, control_key=key, status="PASS",
            rationale=f"Control {key} independently checked against the evidence.",
            evidence_refs=[f"evidence:control:{key.lower()}"], reviewer_id="reviewer",
        )


def complete_design(store, project_id, route):
    add_complete_package(store, project_id)
    for phase in range(8):
        store.record_phase(project_id=project_id, route=route, phase=phase,
                           status="READY", evidence=phase_evidence(route, phase),
                           recorded_by="owner")
    review_id = store.record_formal_review(
        project_id=project_id, route=route, decision="APPROVED",
        reviewer_id="formal-independent-reviewer", findings=[], conditions=[],
    )
    store.record_phase(project_id=project_id, route=route, phase=8,
                       status="READY", evidence=phase_evidence(route, 8, review_id),
                       recorded_by="owner")
    store.record_phase(project_id=project_id, route=route, phase=9,
                       status="READY", evidence=phase_evidence(route, 9),
                       recorded_by="owner")
    return review_id


def test_phase_sequence_blocks_skips_and_is_idempotent(tmp_path):
    _, project, store = setup(tmp_path)
    with pytest.raises(ConflictError):
        store.record_phase(project_id=project.project_id, route="A", phase=1,
                           status="READY", evidence=phase_evidence("A", 1), recorded_by="owner")
    first = store.record_phase(project_id=project.project_id, route="A", phase=0,
                               status="READY", evidence=phase_evidence("A", 0),
                               recorded_by="owner")
    replay = store.record_phase(project_id=project.project_id, route="A", phase=0,
                                status="READY", evidence=phase_evidence("A", 0),
                                recorded_by="owner")
    assert first == replay
    with pytest.raises(ConflictError):
        store.record_phase(project_id=project.project_id, route="A", phase=0,
                           status="READY", evidence={**phase_evidence("A", 0), "mandate": "changed"}, recorded_by="owner")


def test_phase_specific_evidence_and_route_q_intake_are_enforced(tmp_path):
    _, project, store = setup(tmp_path)
    with pytest.raises(ValidationError, match="missing required fields"):
        store.record_phase(project_id=project.project_id, route="Q", phase=0,
                           status="READY", evidence={"mandate": "approved", "sponsor": "QCID",
                           "problem_statement": "quality gap"}, recorded_by="owner")
    evidence = phase_evidence("Q", 0)
    assert "quality_signal" in evidence
    store.record_phase(project_id=project.project_id, route="Q", phase=0,
                       status="READY", evidence=evidence, recorded_by="owner")
    with pytest.raises(ValidationError, match="missing required fields"):
        store.record_phase(project_id=project.project_id, route="Q", phase=1,
                           status="READY", evidence={"research_findings": "x"}, recorded_by="owner")


def test_phase_semantics_reject_weak_or_malformed_evidence(tmp_path):
    _, project, store = setup(tmp_path)
    bad = phase_evidence("A", 0)
    bad["evidence_refs"] = []
    with pytest.raises(ValidationError, match="non-empty array"):
        store.record_phase(project_id=project.project_id, route="A", phase=0,
                           status="READY", evidence=bad, recorded_by="owner")
    bad = phase_evidence("A", 0)
    bad["new_product_case"] = "unstructured"
    with pytest.raises(ValidationError, match="non-empty object"):
        store.record_phase(project_id=project.project_id, route="A", phase=0,
                           status="READY", evidence=bad, recorded_by="owner")
    bad = phase_evidence("A", 0)
    bad["evidence_refs"] = [" "]
    with pytest.raises(ValidationError, match="evidence_refs must contain"):
        store.record_phase(project_id=project.project_id, route="A", phase=0,
                           status="READY", evidence=bad, recorded_by="owner")


def test_discovery_rejects_invalid_research_confidence_and_sample_size(tmp_path):
    _, project, store = setup(tmp_path)
    bad = phase_evidence("A", 0)
    store.record_phase(project_id=project.project_id, route="A", phase=0,
                       status="READY", evidence=bad, recorded_by="owner")
    bad = phase_evidence("A", 1)
    bad["sample_size"] = 0
    with pytest.raises(ValidationError, match="positive integer"):
        store.record_phase(project_id=project.project_id, route="A", phase=1,
                           status="READY", evidence=bad, recorded_by="owner")
    bad["sample_size"] = 10
    bad["confidence"] = 1.2
    with pytest.raises(ValidationError, match="confidence"):
        store.record_phase(project_id=project.project_id, route="A", phase=1,
                           status="READY", evidence=bad, recorded_by="owner")


def test_investment_decision_requires_conditional_and_no_go_rationale(tmp_path):
    _, project, store = setup(tmp_path)
    bad = phase_evidence("A", 4)
    bad["decision"] = "CONDITIONAL_GO"
    bad["conditions"] = []
    with pytest.raises(ValidationError, match="CONDITIONAL_GO"):
        store.record_phase(project_id=project.project_id, route="A", phase=4,
                           status="READY", evidence=bad, recorded_by="owner")
    bad["decision"] = "NO_GO"
    bad["rejected_options"] = []
    with pytest.raises(ValidationError, match="NO_GO"):
        store.record_phase(project_id=project.project_id, route="A", phase=4,
                           status="READY", evidence=bad, recorded_by="owner")


def test_route_q_has_dedicated_quality_gates_and_thresholds(tmp_path):
    _, project, store = setup(tmp_path)
    intake = phase_evidence("Q", 0)
    intake["quality_signal"] = {"case": "validated", "owner": "QCID"}
    store.record_phase(project_id=project.project_id, route="Q", phase=0,
                       status="READY", evidence=intake, recorded_by="qcid")
    weak = phase_evidence("Q", 1)
    weak["target_quality"] = weak["quality_baseline"]
    with pytest.raises(ValidationError, match="must exceed"):
        store.record_phase(project_id=project.project_id, route="Q", phase=1,
                           status="READY", evidence=weak, recorded_by="qcid")
    add_complete_package(store, project.project_id)
    for phase in range(1, 8):
        store.record_phase(project_id=project.project_id, route="Q", phase=phase,
                           status="READY", evidence=phase_evidence("Q", phase),
                           recorded_by="qcid")
    review_id = store.record_formal_review(
        project_id=project.project_id, route="Q", decision="APPROVED",
        reviewer_id="formal-independent-reviewer", findings=[], conditions=[],
    )
    for phase in range(8, 10):
        store.record_phase(project_id=project.project_id, route="Q", phase=phase,
                           status="READY", evidence=phase_evidence("Q", phase, review_id),
                           recorded_by="qcid")


def test_unknown_route_and_phase_rejected(tmp_path):
    _, project, store = setup(tmp_path)
    with pytest.raises(ValidationError):
        store.record_phase(project_id=project.project_id, route="Z", phase=0,
                           status="READY", evidence={"x": 1}, recorded_by="owner")
    with pytest.raises(ValidationError):
        store.record_phase(project_id=project.project_id, route="A", phase=12,
                           status="READY", evidence={"x": 1}, recorded_by="owner")


def test_artifact_requires_evidence_and_versions_are_append_only(tmp_path):
    _, project, store = setup(tmp_path)
    with pytest.raises(ValidationError):
        store.record_artifact(project_id=project.project_id, artifact_type="PRODUCT_BRIEF",
                              content={"problem": "x"}, owner_id="owner", evidence_refs=[])
    one = store.record_artifact(project_id=project.project_id, artifact_type="PRODUCT_BRIEF",
                                content={"problem": "x"}, owner_id="owner",
                                evidence_refs=["interview:1"])
    two = store.record_artifact(project_id=project.project_id, artifact_type="PRODUCT_BRIEF",
                                content={"problem": "updated"}, owner_id="owner",
                                evidence_refs=["interview:2"])
    assert one != two


def test_na_control_requires_substantive_justification(tmp_path):
    _, project, store = setup(tmp_path)
    with pytest.raises(ValidationError):
        store.record_control(project_id=project.project_id, control_key="ADR", status="NA",
                             rationale="not needed", evidence_refs=[], reviewer_id="reviewer")


def test_baseline_requires_all_artifacts_controls_and_formal_review(tmp_path):
    _, project, store = setup(tmp_path)
    add_complete_package(store, project.project_id)
    with pytest.raises(ConflictError, match="baseline blocked"):
        store.freeze_baseline(project_id=project.project_id, route="B", created_by="owner")
    for phase in range(8):
        store.record_phase(project_id=project.project_id, route="B", phase=phase,
                           status="READY", evidence=phase_evidence("B", phase), recorded_by="owner")
    review_id = store.record_formal_review(project_id=project.project_id, route="B", decision="APPROVED",
                               reviewer_id="formal-independent-reviewer", findings=[], conditions=[])
    store.record_phase(project_id=project.project_id, route="B", phase=8,
                       status="READY", evidence=phase_evidence("B", 8, review_id), recorded_by="owner")
    store.record_phase(project_id=project.project_id, route="B", phase=9,
                       status="READY", evidence=phase_evidence("B", 9), recorded_by="owner")
    snapshot = store.freeze_baseline(project_id=project.project_id, route="B", created_by="owner")
    assert snapshot.status == "FROZEN"
    assert len(snapshot.digest) == 64


def test_failed_control_blocks_baseline(tmp_path):
    _, project, store = setup(tmp_path)
    add_complete_package(store, project.project_id)
    store.record_control(project_id=project.project_id, control_key="THREAT_MODEL",
                         status="FAIL", rationale="Threats remain unmitigated.",
                         evidence_refs=["security:review"], reviewer_id="reviewer")
    for phase in range(8):
        store.record_phase(project_id=project.project_id, route="C", phase=phase,
                           status="READY", evidence=phase_evidence("C", phase), recorded_by="owner")
    review_id = store.record_formal_review(project_id=project.project_id, route="C", decision="APPROVED",
                               reviewer_id="formal-independent-reviewer", findings=[], conditions=[])
    store.record_phase(project_id=project.project_id, route="C", phase=8,
                       status="READY", evidence=phase_evidence("C", 8, review_id), recorded_by="owner")
    store.record_phase(project_id=project.project_id, route="C", phase=9,
                       status="READY", evidence=phase_evidence("C", 9), recorded_by="owner")
    with pytest.raises(ConflictError, match="failed critical control"):
        store.freeze_baseline(project_id=project.project_id, route="C", created_by="owner")


def test_phase_eight_requires_real_approved_review_and_independent_reviewer(tmp_path):
    _, project, store = setup(tmp_path)
    add_complete_package(store, project.project_id)
    for phase in range(8):
        store.record_phase(project_id=project.project_id, route="A", phase=phase,
                           status="READY", evidence=phase_evidence("A", phase), recorded_by="owner")
    with pytest.raises(ConflictError, match="independent"):
        store.record_formal_review(project_id=project.project_id, route="A", decision="APPROVED",
                                   reviewer_id="designer", findings=[], conditions=[])
    review_id = store.record_formal_review(project_id=project.project_id, route="A", decision="APPROVED",
                                           reviewer_id="formal-independent-reviewer",
                                           findings=[], conditions=[])
    with pytest.raises(ConflictError, match="APPROVED formal review"):
        store.record_phase(project_id=project.project_id, route="A", phase=8,
                           status="READY", evidence=phase_evidence("A", 8, "fake-review"),
                           recorded_by="owner")
    assert store.record_phase(project_id=project.project_id, route="A", phase=8,
                              status="READY", evidence=phase_evidence("A", 8, review_id),
                              recorded_by="owner")


def test_formal_reviewer_must_be_independent_from_artifact_reviewers(tmp_path):
    _, project, store = setup(tmp_path)
    add_complete_package(store, project.project_id)
    for phase in range(8):
        store.record_phase(project_id=project.project_id, route="A", phase=phase,
                           status="READY", evidence=phase_evidence("A", phase), recorded_by="owner")
    with pytest.raises(ConflictError, match="artifact reviewers"):
        store.record_formal_review(
            project_id=project.project_id, route="A", decision="APPROVED",
            reviewer_id="independent-reviewer", findings=[], conditions=[],
        )


def test_snapshot_cannot_receive_contradictory_acceptance_decisions(tmp_path):
    db, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(project_id=project.project_id, route="A", created_by="owner")
    # Seed the durable prerequisite while isolating terminal-decision behavior.
    persist_test_execution_verification(db, snapshot)
    store.accept(snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
                 result="REJECTED", evidence={"reason": "acceptance criteria not met"},
                 accepted_by="scc-reviewer")
    with pytest.raises(ConflictError, match="terminal acceptance decision"):
        store.accept(snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
                     result="ACCEPTED", evidence={"reason": "changed mind"},
                     accepted_by="another-reviewer")


def test_snapshot_acceptance_exact_replay_returns_original_record(tmp_path):
    db, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(
        project_id=project.project_id, route="A", created_by="owner"
    )
    persist_test_execution_verification(db, snapshot)

    evidence = {"qcid_result": "PASS", "review_reference": "qcid-review-001"}
    first = store.accept(
        snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
        result="ACCEPTED", evidence=evidence, accepted_by="scc-acceptance-authority",
    )
    replay = DesignStandardStore(db).accept(
        snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
        result="ACCEPTED", evidence=evidence, accepted_by="scc-acceptance-authority",
    )

    assert replay == first


def test_authorization_binds_exact_snapshot_and_acceptance(tmp_path):
    _, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(project_id=project.project_id, route="A", created_by="owner")
    with pytest.raises(NotFoundError):
        store.authorize_execution(snapshot_id=snapshot.snapshot_id,
                                  snapshot_digest=snapshot.digest,
                                  authorization_id="missing-existing-scc-authorization")
    with pytest.raises(ConflictError, match="verified successful CAYU execution"):
        store.accept(snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
                     result="ACCEPTED", evidence={"tests": "pass", "qcid": "pass"},
                     accepted_by="scc-reviewer")
    with pytest.raises(NotFoundError):
        store.verify_execution(
            snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
            authorization_id="missing-authorization", intent_id="missing-intent",
            evidence={"tests": "pass"}, verified_by="independent-verifier",
        )


def test_snapshot_readback_reopens_sqlite_and_verifies_manifest_digest(tmp_path):
    db, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(
        project_id=project.project_id, route="A", created_by="owner"
    )

    reopened = DesignStandardStore(db)
    recovered = reopened.get_snapshot(
        snapshot_id=snapshot.snapshot_id, project_id=project.project_id
    )

    assert recovered == snapshot
    assert recovered.digest == snapshot.digest
    assert recovered.status == "FROZEN"


def test_snapshot_readback_rejects_manifest_tampering_and_wrong_project(tmp_path):
    import sqlite3

    db, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(
        project_id=project.project_id, route="A", created_by="owner"
    )

    with pytest.raises(NotFoundError, match="for project"):
        store.get_snapshot(
            snapshot_id=snapshot.snapshot_id, project_id="another-project"
        )

    with sqlite3.connect(db) as conn:
        conn.execute(
            "UPDATE design_snapshots SET manifest_json=? WHERE snapshot_id=?",
            ('{"tampered":true}', snapshot.snapshot_id),
        )

    with pytest.raises(ConflictError, match="manifest digest verification failed"):
        DesignStandardStore(db).get_snapshot(
            snapshot_id=snapshot.snapshot_id, project_id=project.project_id
        )



def _authorize_snapshot(db, project, snapshot):
    core = SQLiteStore(db)
    task = core.create_task(project.project_id, "Route A governed execution")
    director = ProjectDirectorStore(db)
    objective = director.create_objective(project.project_id, "Execute approved design")
    plan = director.create_plan_revision(objective.objective_id, [PlannedTask(task.task_id)])
    plan = director.publish_plan_revision(plan.plan_id)
    expires = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()
    return ExecutionGovernanceStore(db).authorize(
        project_id=project.project_id,
        plan_id=plan.plan_id,
        task_id=task.task_id,
        principal_id="scc-approval-authority",
        decision="ALLOW",
        policy_version="route-a-test-v1",
        limits={"max_concurrency": 1, "allowed_actions": ["code.change"]},
        expires_at=expires,
        request_digest="route-a-request-digest",
        snapshot_id=snapshot.snapshot_id,
        snapshot_digest_sha256=snapshot.digest,
    )


def test_phase_10_authorization_binding_and_phase_record_are_atomic(tmp_path):
    import sqlite3

    db, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(project_id=project.project_id, route="A", created_by="owner")
    authorization = _authorize_snapshot(db, project, snapshot)

    # Force the phase evidence insert to fail after the binding helper has run.
    # The enclosing transaction must roll back both the binding and Snapshot state.
    with sqlite3.connect(db) as conn:
        conn.execute("""
            CREATE TRIGGER reject_route_a_phase_10
            BEFORE INSERT ON design_phase_evidence
            WHEN NEW.phase = 10
            BEGIN SELECT RAISE(ABORT, 'injected A11 persistence failure'); END
        """)

    evidence = {
        "snapshot_id": snapshot.snapshot_id,
        "snapshot_digest": snapshot.digest,
        "authorization_id": authorization.authorization_id,
        "evidence_refs": ["scc-authorization:test"],
    }
    with pytest.raises(sqlite3.IntegrityError, match="injected A11 persistence failure"):
        store.record_phase(
            project_id=project.project_id, route="A", phase=10, status="READY",
            evidence=evidence, recorded_by="scc-approval-authority",
        )

    with sqlite3.connect(db) as conn:
        status = conn.execute(
            "SELECT status FROM design_snapshots WHERE snapshot_id=?", (snapshot.snapshot_id,)
        ).fetchone()[0]
        binding_count = conn.execute(
            "SELECT COUNT(*) FROM design_execution_bindings WHERE snapshot_id=?",
            (snapshot.snapshot_id,),
        ).fetchone()[0]
        phase_count = conn.execute(
            "SELECT COUNT(*) FROM design_phase_evidence WHERE project_id=? AND route='A' AND phase=10",
            (project.project_id,),
        ).fetchone()[0]
        conn.execute("DROP TRIGGER reject_route_a_phase_10")

    assert status == "FROZEN"
    assert binding_count == 0
    assert phase_count == 0

    first = store.record_phase(
        project_id=project.project_id, route="A", phase=10, status="READY",
        evidence=evidence, recorded_by="scc-approval-authority",
    )
    replay = DesignStandardStore(db).record_phase(
        project_id=project.project_id, route="A", phase=10, status="READY",
        evidence=evidence, recorded_by="scc-approval-authority",
    )
    assert replay == first

    with sqlite3.connect(db) as conn:
        status = conn.execute(
            "SELECT status FROM design_snapshots WHERE snapshot_id=?", (snapshot.snapshot_id,)
        ).fetchone()[0]
        binding = conn.execute(
            "SELECT snapshot_digest,authorization_id FROM design_execution_bindings WHERE snapshot_id=?",
            (snapshot.snapshot_id,),
        ).fetchone()
    assert status == "AUTHORIZED"
    assert tuple(binding) == (snapshot.digest, authorization.authorization_id)


def test_phase_10_rejects_changed_authorization_without_mutating_binding(tmp_path):
    import sqlite3

    db, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(project_id=project.project_id, route="A", created_by="owner")
    authorization = _authorize_snapshot(db, project, snapshot)
    evidence = {
        "snapshot_id": snapshot.snapshot_id,
        "snapshot_digest": snapshot.digest,
        "authorization_id": authorization.authorization_id,
        "evidence_refs": ["scc-authorization:test"],
    }
    store.record_phase(
        project_id=project.project_id, route="A", phase=10, status="READY",
        evidence=evidence, recorded_by="scc-approval-authority",
    )
    changed = {**evidence, "authorization_id": "different-authorization"}
    with pytest.raises(NotFoundError):
        DesignStandardStore(db).authorize_execution(
            snapshot_id=snapshot.snapshot_id,
            snapshot_digest=snapshot.digest,
            authorization_id=changed["authorization_id"],
        )
    with sqlite3.connect(db) as conn:
        binding = conn.execute(
            "SELECT authorization_id FROM design_execution_bindings WHERE snapshot_id=?",
            (snapshot.snapshot_id,),
        ).fetchone()[0]
    assert binding == authorization.authorization_id



def test_verify_execution_record_and_snapshot_transition_are_atomic(tmp_path, monkeypatch):
    import sqlite3
    from types import SimpleNamespace

    import scc_core.execution_governance as execution_governance
    import scc_core.budget_ledger as budget_ledger
    import scc_core.quality_director as quality_director

    db, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(
        project_id=project.project_id, route="A", created_by="owner"
    )
    with sqlite3.connect(db) as conn:
        conn.execute(
            "UPDATE design_snapshots SET status='AUTHORIZED' WHERE snapshot_id=?",
            (snapshot.snapshot_id,),
        )
        conn.execute(
            """INSERT INTO design_execution_bindings
               (snapshot_id,snapshot_digest,authorization_id,bound_at)
               VALUES(?,?,?,?)""",
            (snapshot.snapshot_id, snapshot.digest, "authorization-1",
             "2026-12-27T00:00:00+00:00"),
        )

    authorization = SimpleNamespace(
        authorization_id="authorization-1", decision="ALLOW", revoked_at=None,
        expires_at=(datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
        snapshot_id=snapshot.snapshot_id,
        snapshot_digest_sha256=snapshot.digest,
    )
    intent = SimpleNamespace(
        intent_id="intent-1", state="SUCCEEDED",
        authorization_id="authorization-1", snapshot_id=snapshot.snapshot_id,
        approved_snapshot_digest=snapshot.digest, project_id=project.project_id,
        runtime_execution_id="runtime-1",
    )

    class FakeExecutionGovernanceStore:
        def __init__(self, database):
            pass
        def get_authorization(self, authorization_id):
            assert authorization_id == "authorization-1"
            return authorization
        def get_intent(self, intent_id):
            assert intent_id == "intent-1"
            return intent

    class FakeBudgetLedger:
        def __init__(self, database):
            pass
        def get_verified_execution_proof(self, intent_id):
            return {
                "project_id": project.project_id,
                "authorization_id": "authorization-1",
                "snapshot_id": snapshot.snapshot_id,
                "snapshot_digest": snapshot.digest,
                "runtime_execution_id": "runtime-1",
                "terminal_status": "SUCCEEDED",
                "evidence_digest": "sha256:" + "a" * 64,
            }

    class FakeQualityDirectorStore:
        def __init__(self, database):
            pass
        def require_independent_pass(self, **kwargs):
            assert kwargs["assessment_id"] == "qcid-1"
            return {"result": "PASS"}

    monkeypatch.setattr(
        execution_governance, "ExecutionGovernanceStore",
        FakeExecutionGovernanceStore,
    )
    monkeypatch.setattr(budget_ledger, "BudgetLedger", FakeBudgetLedger)
    monkeypatch.setattr(
        quality_director, "QualityDirectorStore", FakeQualityDirectorStore
    )

    evidence = {
        "qcid": {
            "assessment_id": "qcid-1",
            "artifact_ref": "cayu-evidence:intent-1",
            "artifact_digest": "a" * 64,
            "verifier_id": "qcid-independent",
        }
    }

    with sqlite3.connect(db) as conn:
        conn.execute("""
            CREATE TRIGGER reject_snapshot_verified
            BEFORE UPDATE ON design_snapshots
            WHEN NEW.status = 'VERIFIED'
            BEGIN SELECT RAISE(ABORT, 'injected verification transition failure'); END
        """)

    with pytest.raises(sqlite3.IntegrityError, match="injected verification transition failure"):
        store.verify_execution(
            snapshot_id=snapshot.snapshot_id,
            snapshot_digest=snapshot.digest,
            authorization_id="authorization-1",
            intent_id="intent-1",
            evidence=evidence,
            verified_by="design-verifier",
        )

    with sqlite3.connect(db) as conn:
        status = conn.execute(
            "SELECT status FROM design_snapshots WHERE snapshot_id=?",
            (snapshot.snapshot_id,),
        ).fetchone()[0]
        count = conn.execute(
            "SELECT COUNT(*) FROM design_verifications WHERE snapshot_id=?",
            (snapshot.snapshot_id,),
        ).fetchone()[0]
        conn.execute("DROP TRIGGER reject_snapshot_verified")

    assert status == "AUTHORIZED"
    assert count == 0

    verification_id = store.verify_execution(
        snapshot_id=snapshot.snapshot_id,
        snapshot_digest=snapshot.digest,
        authorization_id="authorization-1",
        intent_id="intent-1",
        evidence=evidence,
        verified_by="design-verifier",
    )
    assert verification_id
    with sqlite3.connect(db) as conn:
        status = conn.execute(
            "SELECT status FROM design_snapshots WHERE snapshot_id=?",
            (snapshot.snapshot_id,),
        ).fetchone()[0]
        count = conn.execute(
            "SELECT COUNT(*) FROM design_verifications WHERE snapshot_id=?",
            (snapshot.snapshot_id,),
        ).fetchone()[0]
    assert status == "VERIFIED"
    assert count == 1
