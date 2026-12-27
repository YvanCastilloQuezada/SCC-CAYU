"""Tests for GovernanceDecisionsStore (Sub-fase 3)."""
from __future__ import annotations

import tempfile
from pathlib import Path

from scc_core.governance_decisions import GovernanceDecisionsStore
from scc_core.store import SQLiteStore


def _make_store():
    tmp = tempfile.TemporaryDirectory()
    db = Path(tmp.name) / "scc.sqlite3"
    SQLiteStore(db)
    return tmp, GovernanceDecisionsStore(db)


def test_record_qcid_verdict():
    tmp, store = _make_store()
    try:
        from scc_core.store import SQLiteStore
        core = SQLiteStore(Path(tmp.name) / "scc.sqlite3")
        project = core.create_project("Test", "desc")
        verdict = store.record_qcid_verdict(
            project_id=project.project_id,
            quality_score=85.0,
            compliance_score=90.0,
            evidence_score=80.0,
            verdict="APPROVED",
            issues="Minor: no unit test for edge case X",
        )
        assert verdict.verdict == "APPROVED"
        latest = store.latest_qcid_verdict(project.project_id)
        assert latest is not None
        assert latest.verdict_id == verdict.verdict_id
    finally:
        tmp.cleanup()


def test_record_human_decision():
    tmp, store = _make_store()
    try:
        from scc_core.store import SQLiteStore
        core = SQLiteStore(Path(tmp.name) / "scc.sqlite3")
        project = core.create_project("Test", "desc")
        decision = store.record_human_decision(
            project_id=project.project_id,
            decision="APPROVE",
            rationale="All checks passed, proceed to execution",
            signed_by="cto@example.com",
        )
        assert decision.decision == "APPROVE"
        assert decision.signed_by == "cto@example.com"
        latest = store.latest_human_decision(project.project_id)
        assert latest is not None
        assert latest.decision_id == decision.decision_id
    finally:
        tmp.cleanup()


def test_record_replanification():
    tmp, store = _make_store()
    try:
        from scc_core.store import SQLiteStore
        core = SQLiteStore(Path(tmp.name) / "scc.sqlite3")
        project = core.create_project("Test", "desc")
        replan = store.record_replanification(
            project_id=project.project_id,
            previous_decision_id="hdec_abc123",
            reason="Market conditions changed, pivot to Route B",
            new_route="B",
        )
        assert replan.new_route == "B"
        assert replan.previous_decision_id == "hdec_abc123"
        latest = store.latest_replanification(project.project_id)
        assert latest is not None
        assert latest.replanification_id == replan.replanification_id
    finally:
        tmp.cleanup()
