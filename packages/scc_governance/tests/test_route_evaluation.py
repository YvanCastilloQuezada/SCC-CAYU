"""Tests for RouteEvaluationStore (Sub-fase 2)."""
from __future__ import annotations

import tempfile
from pathlib import Path

from scc_core.route_evaluation import RouteEvaluationStore
from scc_core.store import SQLiteStore


def _make_store():
    tmp = tempfile.TemporaryDirectory()
    db = Path(tmp.name) / "scc.sqlite3"
    SQLiteStore(db)  # ensure projects table exists
    return tmp, RouteEvaluationStore(db)


def test_record_route_decision():
    tmp, store = _make_store()
    try:
        # create project via SQLiteStore
        from scc_core.store import SQLiteStore
        core = SQLiteStore(Path(tmp.name) / "scc.sqlite3")
        project = core.create_project("Test", "desc")
        decision = store.record_route_decision(
            project_id=project.project_id, route="A",
            justification="New software from scratch",
        )
        assert decision.route == "A"
        assert decision.project_id == project.project_id
        latest = store.latest_route_decision(project.project_id)
        assert latest is not None
        assert latest.decision_id == decision.decision_id
    finally:
        tmp.cleanup()


def test_record_discovery():
    tmp, store = _make_store()
    try:
        from scc_core.store import SQLiteStore
        core = SQLiteStore(Path(tmp.name) / "scc.sqlite3")
        project = core.create_project("Test", "desc")
        report = store.record_discovery(
            project_id=project.project_id,
            problem="SMB inventory management",
            users="Peruvian SMEs",
            market="SaaS inventory",
            sources="INEI, interviews",
            alternatives="Excel, ERP legacy",
        )
        assert report.problem == "SMB inventory management"
        latest = store.latest_discovery(project.project_id)
        assert latest is not None
        assert latest.report_id == report.report_id
    finally:
        tmp.cleanup()


def test_record_prefactibility():
    tmp, store = _make_store()
    try:
        from scc_core.store import SQLiteStore
        core = SQLiteStore(Path(tmp.name) / "scc.sqlite3")
        project = core.create_project("Test", "desc")
        report = store.record_prefactibility(
            project_id=project.project_id,
            commercial="Positive demand",
            technical="Feasible with Python",
            financial="Payback 18 months",
            legal="Compliant with Peruvian law",
            operational="Team available",
            verdict="VIABLE",
        )
        assert report.verdict == "VIABLE"
        latest = store.latest_prefactibility(project.project_id)
        assert latest is not None
        assert latest.report_id == report.report_id
    finally:
        tmp.cleanup()


def test_record_feasibility():
    tmp, store = _make_store()
    try:
        from scc_core.store import SQLiteStore
        core = SQLiteStore(Path(tmp.name) / "scc.sqlite3")
        project = core.create_project("Test", "desc")
        report = store.record_feasibility(
            project_id=project.project_id,
            scenarios="3 scenarios (pessimistic, base, optimistic)",
            costs="S/ 120k initial, S/ 30k/month",
            resources="2 devs, 1 PM",
            risks="Market adoption, competition",
            sensitivity="+/- 20% on price",
            verdict="VIABLE",
        )
        assert report.verdict == "VIABLE"
        latest = store.latest_feasibility(project.project_id)
        assert latest is not None
        assert latest.report_id == report.report_id
    finally:
        tmp.cleanup()
