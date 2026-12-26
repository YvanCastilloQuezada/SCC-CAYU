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


def phase_evidence(route, phase, review_id="formal-review-1"):
    fields = {
        0: {"mandate": "approved", "sponsor": "sponsor", "problem_statement": "problem"},
        1: {"research_findings": "research", "user_segments": ["users"], "alternatives": ["option-a"]},
        2: {"options": ["option-a"], "constraints": ["budget"], "preliminary_cost": 1, "preliminary_risk": "medium"},
        3: {"technical_assessment": "feasible", "economic_assessment": "viable", "schedule": "plan", "risk_assessment": "medium"},
        4: {"decision_ref": "decision-1", "decision": "GO", "rationale": "supported"},
        5: {"requirements": ["r1"], "scope": "scope", "success_metrics": ["metric"]},
        6: {"ux": "flows", "ui": "screens", "architecture": "design", "adr_refs": ["adr-1"]},
        7: {"threat_model": "threats", "integration_contracts": ["api"], "test_strategy": "tests"},
        8: {"review_id": review_id},
        9: {"technical_specification": "spec", "implementation_plan": "plan", "baseline_acceptance_criteria": ["criteria"]},
    }
    result = dict(fields[phase])
    if phase == 0:
        result[{"A": "new_product_case", "B": "existing_product_assessment", "C": "hybrid_workstreams", "Q": "quality_signal"}[route]] = "case"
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
    review_id = store.record_formal_review(
        project_id=project_id, decision="APPROVED",
        reviewer_id="formal-independent-reviewer", findings=[], conditions=[],
    )
    for phase in range(8):
        store.record_phase(project_id=project_id, route=route, phase=phase,
                           status="READY", evidence=phase_evidence(route, phase),
                           recorded_by="owner")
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
    review_id = store.record_formal_review(project_id=project.project_id, decision="APPROVED",
                               reviewer_id="formal-independent-reviewer", findings=[], conditions=[])
    for phase in range(8):
        store.record_phase(project_id=project.project_id, route="B", phase=phase,
                           status="READY", evidence=phase_evidence("B", phase), recorded_by="owner")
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
    review_id = store.record_formal_review(project_id=project.project_id, decision="APPROVED",
                               reviewer_id="formal-independent-reviewer", findings=[], conditions=[])
    for phase in range(8):
        store.record_phase(project_id=project.project_id, route="C", phase=phase,
                           status="READY", evidence=phase_evidence("C", phase), recorded_by="owner")
    store.record_phase(project_id=project.project_id, route="C", phase=8,
                       status="READY", evidence=phase_evidence("C", 8, review_id), recorded_by="owner")
    store.record_phase(project_id=project.project_id, route="C", phase=9,
                       status="READY", evidence=phase_evidence("C", 9), recorded_by="owner")
    with pytest.raises(ConflictError, match="failed critical control"):
        store.freeze_baseline(project_id=project.project_id, route="C", created_by="owner")


def test_phase_eight_requires_real_approved_review_and_independent_reviewer(tmp_path):
    _, project, store = setup(tmp_path)
    add_complete_package(store, project.project_id)
    with pytest.raises(ConflictError, match="independent"):
        store.record_formal_review(project_id=project.project_id, decision="APPROVED",
                                   reviewer_id="designer", findings=[], conditions=[])
    review_id = store.record_formal_review(project_id=project.project_id, decision="APPROVED",
                                           reviewer_id="formal-independent-reviewer",
                                           findings=[], conditions=[])
    for phase in range(8):
        store.record_phase(project_id=project.project_id, route="A", phase=phase,
                           status="READY", evidence=phase_evidence("A", phase), recorded_by="owner")
    with pytest.raises(ConflictError, match="APPROVED formal review"):
        store.record_phase(project_id=project.project_id, route="A", phase=8,
                           status="READY", evidence=phase_evidence("A", 8, "fake-review"),
                           recorded_by="owner")
    assert store.record_phase(project_id=project.project_id, route="A", phase=8,
                              status="READY", evidence=phase_evidence("A", 8, review_id),
                              recorded_by="owner")


def test_snapshot_cannot_receive_contradictory_acceptance_decisions(tmp_path):
    db, project, store = setup(tmp_path)
    complete_design(store, project.project_id, "A")
    snapshot = store.freeze_baseline(project_id=project.project_id, route="A", created_by="owner")
    # Isolate the acceptance invariant: execution verification is covered by
    # the separate authorization/intent binding contract.
    import sqlite3
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE design_snapshots SET status='VERIFIED' WHERE snapshot_id=?",
                     (snapshot.snapshot_id,))
    store.accept(snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
                 result="REJECTED", evidence={"reason": "acceptance criteria not met"},
                 accepted_by="scc-reviewer")
    with pytest.raises(ConflictError, match="terminal acceptance decision"):
        store.accept(snapshot_id=snapshot.snapshot_id, snapshot_digest=snapshot.digest,
                     result="ACCEPTED", evidence={"reason": "changed mind"},
                     accepted_by="another-reviewer")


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
