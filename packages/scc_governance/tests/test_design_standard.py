from __future__ import annotations

import pytest

from scc_core.design_standard import (
    CRITICAL_CONTROLS, DESIGN_ARTIFACTS, DesignStandardStore,
)
from scc_core.errors import ConflictError, NotFoundError, ValidationError
from scc_core.store import SQLiteStore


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
    if route == "A":
        result["request_id"] = "request-design-test"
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
                 result="REJECTED", evidence={"reason": "acceptance criteria not met", "verification_id": "verification-test", "snapshot_id": snapshot.snapshot_id, "snapshot_digest": snapshot.digest, "authorization_id": "authorization-test", "intent_id": "intent-test"},
                 accepted_by="scc-reviewer")
    with pytest.raises(ConflictError, match="terminal acceptance decision"):
        store.accept(snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
                     result="ACCEPTED", evidence={"reason": "changed mind", "verification_id": "verification-test", "snapshot_id": snapshot.snapshot_id, "snapshot_digest": snapshot.digest, "authorization_id": "authorization-test", "intent_id": "intent-test"},
                     accepted_by="another-reviewer")


def test_snapshot_acceptance_exact_replay_returns_original_record(tmp_path):
    db, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(
        project_id=project.project_id, route="A", created_by="owner"
    )
    persist_test_execution_verification(db, snapshot)

    evidence = {"qcid_result": "PASS", "review_reference": "qcid-review-001", "verification_id": "verification-test", "snapshot_id": snapshot.snapshot_id, "snapshot_digest": snapshot.digest, "authorization_id": "authorization-test", "intent_id": "intent-test"}
    first = store.accept(
        snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
        result="ACCEPTED", evidence=evidence, accepted_by="scc-acceptance-authority",
    )
    replay = DesignStandardStore(db).accept(
        snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
        result="ACCEPTED", evidence=evidence, accepted_by="scc-acceptance-authority",
    )

    assert replay == first



def test_a12_acceptance_survives_independent_process_restart(tmp_path):
    import json
    import subprocess
    import sys

    db, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(
        project_id=project.project_id, route="A", created_by="owner"
    )
    persist_test_execution_verification(db, snapshot)
    acceptance_id = store.accept(
        snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
        result="ACCEPTED",
        evidence={
            "verification_id": "verification-test",
            "snapshot_id": snapshot.snapshot_id,
            "snapshot_digest": snapshot.digest,
            "authorization_id": "authorization-test",
            "intent_id": "intent-test",
        },
        accepted_by="independent-scc-acceptor",
    )

    script = """
import json
import sqlite3
import sys
from scc_core.design_standard import DesignStandardStore

database, project_id, snapshot_id, acceptance_id = sys.argv[1:]
snapshot = DesignStandardStore(database).get_snapshot(
    snapshot_id=snapshot_id, project_id=project_id
)
with sqlite3.connect(database) as conn:
    row = conn.execute(
        "SELECT result,snapshot_digest FROM design_acceptance WHERE acceptance_id=?",
        (acceptance_id,),
    ).fetchone()
print(json.dumps({
    "snapshot_status": snapshot.status,
    "snapshot_digest": snapshot.digest,
    "acceptance": row,
}))
"""
    completed = subprocess.run(
        [sys.executable, "-c", script, str(db), project.project_id,
         snapshot.snapshot_id, acceptance_id],
        check=True, capture_output=True, text=True,
        env={**__import__("os").environ, "PYTHONPATH": __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "src")},
    )
    recovered = json.loads(completed.stdout)
    assert recovered == {
        "snapshot_status": "ACCEPTED",
        "snapshot_digest": snapshot.digest,
        "acceptance": ["ACCEPTED", snapshot.digest],
    }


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
                     result="ACCEPTED", evidence={"tests": "pass", "qcid": "pass", "verification_id": "missing", "snapshot_id": snapshot.snapshot_id, "snapshot_digest": snapshot.digest, "authorization_id": "authorization-test", "intent_id": "intent-test"},
                     accepted_by="scc-reviewer")
    with pytest.raises(NotFoundError):
        store.verify_execution(
            snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
            authorization_id="missing-authorization", intent_id="missing-intent",
            evidence={"tests": "pass"}, verified_by="independent-verifier",
        )



def test_a11_rejects_snapshot_from_another_project_or_route(tmp_path):
    import sqlite3

    db, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(
        project_id=project.project_id, route="A", created_by="owner"
    )
    other = SQLiteStore(db).create_project("A11 foreign snapshot scope")
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO design_phase_evidence VALUES(?,?,?,?,?,?,?,?,?)",
            ("phase-a10-predecessor", other.project_id, "A", 9, "READY",
             '{"fixture":"phase-9"}', "a" * 64, "owner", "2026-12-27T00:00:00+00:00"),
        )

    with pytest.raises(ConflictError, match="exact Snapshot for this project and route"):
        store.record_phase(
            project_id=other.project_id, route="A", phase=10, status="READY",
            evidence={
                "snapshot_id": snapshot.snapshot_id,
                "snapshot_digest": snapshot.digest,
                "request_id": "request-design-test",
                "authorization_id": "authorization-for-other-project",
            },
            recorded_by="owner",
        )


def test_a12_rejects_accepted_snapshot_from_another_project(tmp_path):
    import sqlite3

    db, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(
        project_id=project.project_id, route="A", created_by="owner"
    )
    persist_test_execution_verification(db, snapshot)
    acceptance_id = store.accept(
        snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
        result="ACCEPTED",
        evidence={
            "verification_id": "verification-test",
            "snapshot_id": snapshot.snapshot_id,
            "snapshot_digest": snapshot.digest,
            "authorization_id": "authorization-test",
            "intent_id": "intent-test",
        },
        accepted_by="independent-scc-acceptor",
    )
    other = SQLiteStore(db).create_project("A12 foreign acceptance scope")
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO design_phase_evidence VALUES(?,?,?,?,?,?,?,?,?)",
            ("phase-a11-predecessor", other.project_id, "A", 10, "READY",
             '{"fixture":"phase-11"}', "b" * 64, "owner", "2026-12-27T00:00:00+00:00"),
        )

    with pytest.raises(ConflictError, match="exact Snapshot, project and route"):
        store.record_phase(
            project_id=other.project_id, route="A", phase=11, status="READY",
            evidence={
                "snapshot_id": snapshot.snapshot_id,
                "snapshot_digest": snapshot.digest,
                "request_id": "request-design-test",
                "acceptance_id": acceptance_id,
            },
            recorded_by="owner",
            a12_governance_finalization=True,
        )


def test_route_a_a12_cannot_be_written_through_generic_phase_api(tmp_path):
    _, project, store = setup(tmp_path)
    with pytest.raises(
        ConflictError,
        match="A12 must be recorded through the evidence-bound A12 governance finalizer",
    ):
        store.record_phase(
            project_id=project.project_id,
            route="A",
            phase=11,
            status="READY",
            evidence={
                "request_id": "request-a12",
                "snapshot_id": "snapshot-a12",
                "snapshot_digest": "a" * 64,
                "acceptance_id": "acceptance-a12",
            },
            recorded_by="ordinary-workload",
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



def test_verify_execution_persists_and_replays_exact_verification(tmp_path, monkeypatch):
    from datetime import datetime, timedelta, timezone
    import sqlite3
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

    class Authorization:
        authorization_id = "authorization-a12"
        project_id = project.project_id
        plan_id = "plan-a12"
        task_id = "task-a12"
        request_digest = "e" * 64
        decision = "ALLOW"
        revoked_at = None
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        snapshot_id = snapshot.snapshot_id
        snapshot_digest_sha256 = snapshot.digest

    class Intent:
        intent_id = "intent-a12"
        project_id = project.project_id
        state = "SUCCEEDED"
        authorization_id = "authorization-a12"
        plan_id = "plan-a12"
        task_id = "task-a12"
        request_digest = "e" * 64
        snapshot_id = snapshot.snapshot_id
        approved_snapshot_digest = snapshot.digest
        runtime_execution_id = "runtime-a12"

    class Governance:
        def __init__(self, database):
            pass

        def get_authorization(self, authorization_id):
            assert authorization_id == "authorization-a12"
            return Authorization()

        def get_intent(self, intent_id):
            assert intent_id == "intent-a12"
            return Intent()

    class Budget:
        def __init__(self, database):
            pass

        def get_verified_execution_proof(self, intent_id):
            assert intent_id == "intent-a12"
            return {
                "project_id": project.project_id,
                "authorization_id": "authorization-a12",
                "snapshot_id": snapshot.snapshot_id,
                "snapshot_digest": snapshot.digest,
                "runtime_execution_id": "runtime-a12",
                "terminal_status": "SUCCEEDED",
                "evidence_digest": "d" * 64,
            }

    class Quality:
        def __init__(self, database):
            pass

        def require_independent_pass(self, **kwargs):
            assert kwargs["assessment_id"] == "qcid-a12"
            assert kwargs["artifact_ref"] == "cayu-evidence:intent-a12"
            assert kwargs["artifact_digest"] == "d" * 64
            assert kwargs["verifier_id"] == "qcid-verifier"

    monkeypatch.setattr(execution_governance, "ExecutionGovernanceStore", Governance)
    monkeypatch.setattr(budget_ledger, "BudgetLedger", Budget)
    monkeypatch.setattr(quality_director, "QualityDirectorStore", Quality)

    evidence = {
        "qcid": {
            "assessment_id": "qcid-a12",
            "artifact_ref": "cayu-evidence:intent-a12",
            "artifact_digest": "d" * 64,
            "verifier_id": "qcid-verifier",
        }
    }
    args = dict(
        snapshot_id=snapshot.snapshot_id,
        snapshot_digest=snapshot.digest,
        authorization_id="authorization-a12",
        intent_id="intent-a12",
        evidence=evidence,
        verified_by="design-verifier",
    )
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=8) as pool:
        verification_ids = list(pool.map(
            lambda _: DesignStandardStore(db).verify_execution(**args), range(16)
        ))
    first = verification_ids[0]
    assert set(verification_ids) == {first}
    # A crash after terminal acceptance but before A12 phase-ledger write must
    # replay the same verification instead of rejecting the ACCEPTED Snapshot.
    store.accept(
        snapshot_id=snapshot.snapshot_id,
        snapshot_digest=snapshot.digest,
        result="ACCEPTED",
        evidence={
            "verification_id": first,
            "snapshot_id": snapshot.snapshot_id,
            "snapshot_digest": snapshot.digest,
            "authorization_id": "authorization-a12",
            "intent_id": "intent-a12",
        },
        accepted_by="independent-scc-acceptor",
    )
    assert DesignStandardStore(db).verify_execution(**args) == first
    with sqlite3.connect(db) as conn:
        rows = conn.execute(
            "SELECT verification_id FROM design_verifications WHERE snapshot_id=? AND intent_id=?",
            (snapshot.snapshot_id, "intent-a12"),
        ).fetchall()
    assert rows == [(first,)]


@pytest.mark.parametrize(
    "field,value",
    [
        ("snapshot_id", "another-snapshot"),
        ("snapshot_digest", "f" * 64),
        ("authorization_id", "another-authorization"),
        ("intent_id", "another-intent"),
        ("verification_id", "missing-verification"),
    ],
)
def test_accept_rejects_evidence_not_bound_to_persisted_verification(
    tmp_path, field, value
):
    db, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(
        project_id=project.project_id, route="A", created_by="owner"
    )
    persist_test_execution_verification(db, snapshot)
    evidence = {
        "verification_id": "verification-test",
        "snapshot_id": snapshot.snapshot_id,
        "snapshot_digest": snapshot.digest,
        "authorization_id": "authorization-test",
        "intent_id": "intent-test",
        "qcid": {"assessment_id": "qcid-test"},
    }
    evidence[field] = value
    with pytest.raises(ConflictError):
        store.accept(
            snapshot_id=snapshot.snapshot_id,
            snapshot_digest=snapshot.digest,
            result="ACCEPTED",
            evidence=evidence,
            accepted_by="independent-acceptor",
        )


def test_exact_design_artifact_retry_reuses_id_and_changed_content_versions(tmp_path):
    _, project, store = setup(tmp_path)
    content = {
        "source_bundle_digest_sha256": "a" * 64,
        "verification_status": "PLANNED_NOT_EXECUTED",
    }
    first = store.record_artifact(
        project_id=project.project_id,
        artifact_type="REQUIREMENTS_SPECIFICATION",
        content=content,
        owner_id="cayu-integration-principal",
        evidence_refs=["evidence:bundle:1"],
    )
    replay = store.record_artifact(
        project_id=project.project_id,
        artifact_type="REQUIREMENTS_SPECIFICATION",
        content=content,
        owner_id="cayu-integration-principal",
        evidence_refs=["evidence:bundle:1"],
    )
    assert replay == first

    with pytest.raises(ConflictError, match="different evidence references"):
        store.record_artifact(
            project_id=project.project_id,
            artifact_type="REQUIREMENTS_SPECIFICATION",
            content=content,
            owner_id="cayu-integration-principal",
            evidence_refs=["evidence:bundle:2"],
        )

    revised = store.record_artifact(
        project_id=project.project_id,
        artifact_type="REQUIREMENTS_SPECIFICATION",
        content={**content, "source_bundle_digest_sha256": "b" * 64},
        owner_id="cayu-integration-principal",
        evidence_refs=["evidence:bundle:2"],
    )
    assert revised != first


def test_design_artifact_readback_returns_content_and_verifies_persisted_digest(tmp_path):
    import hashlib
    import json
    import sqlite3

    db, project, store = setup(tmp_path)
    content = {
        "source_bundle_digest_sha256": "c" * 64,
        "verification_status": "PLANNED_NOT_EXECUTED",
        "requirements": [{"requirement_id": "REQ-001"}],
    }
    artifact_id = store.record_artifact(
        project_id=project.project_id,
        artifact_type="REQUIREMENTS_SPECIFICATION",
        content=content,
        owner_id="cayu-integration-principal",
        evidence_refs=["evidence:bundle:01"],
    )

    recovered = DesignStandardStore(db).get_artifact(artifact_id=artifact_id)
    assert recovered["artifact_id"] == artifact_id
    assert recovered["project_id"] == project.project_id
    assert recovered["artifact_type"] == "REQUIREMENTS_SPECIFICATION"
    assert recovered["content"] == content
    assert recovered["evidence_refs"] == ["evidence:bundle:01"]
    assert recovered["review_status"] == "DRAFT"
    assert recovered["content_digest_sha256"] == hashlib.sha256(
        json.dumps(content, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":"), allow_nan=False).encode("utf-8")
    ).hexdigest()

    # Simulate out-of-band database-file tampering. The production append-only
    # trigger remains enabled for normal writes; only this isolated integrity
    # fixture removes it long enough to corrupt the persisted digest.
    with sqlite3.connect(db) as conn:
        conn.execute("DROP TRIGGER design_artifacts_no_update")
        conn.execute(
            "UPDATE design_artifacts SET content_digest=? WHERE artifact_id=?",
            ("0" * 64, artifact_id),
        )
        conn.execute("""
            CREATE TRIGGER design_artifacts_no_update BEFORE UPDATE ON design_artifacts
            BEGIN SELECT RAISE(ABORT, 'design artifacts are append-only; create a new version'); END
        """)
    with pytest.raises(ConflictError, match="content digest verification failed"):
        DesignStandardStore(db).get_artifact(artifact_id=artifact_id)


def test_design_artifact_readback_rejects_unknown_id(tmp_path):
    _, _, store = setup(tmp_path)
    with pytest.raises(NotFoundError, match="design artifact not found"):
        store.get_artifact(artifact_id="missing-artifact")
