from __future__ import annotations

import pytest

from scc_core.project_director_contracts import (
    EvidenceStatus, Recommendation, RiskLevel, ScheduleEntry, TaskActuals,
    calculate_schedule_variance, validate_recommendation,
    validate_schedule_revision, RiskRecord, TechnicalDebtItem,
    CriticalPathTask, calculate_critical_path, ResourceDemand, ResourceCapacity,
    check_resource_capacity,
)


def test_schedule_requires_timezone_and_positive_interval():
    valid = ScheduleEntry("tsk-1", "2026-12-25T09:00:00-05:00",
                          "2026-12-25T11:00:00-05:00", 120)
    valid.validate()
    with pytest.raises(ValueError, match="timezone"):
        ScheduleEntry("tsk-1", "2026-12-25T09:00:00",
                      "2026-12-25T11:00:00", 120).validate()
    with pytest.raises(ValueError, match="after"):
        ScheduleEntry("tsk-1", "2026-12-25T11:00:00Z",
                      "2026-12-25T09:00:00Z", 120).validate()


def test_schedule_revision_rejects_tasks_outside_plan_and_duplicates():
    entry = ScheduleEntry("tsk-1", "2026-12-25T09:00:00Z",
                          "2026-12-25T10:00:00Z", 60)
    validate_schedule_revision(project_id="prj-1", plan_id="pln-1",
                               task_ids={"tsk-1"}, entries=(entry,), status="DRAFT")
    with pytest.raises(ValueError, match="not part of plan"):
        validate_schedule_revision(project_id="prj-1", plan_id="pln-1",
                                   task_ids={"tsk-2"}, entries=(entry,), status="DRAFT")
    with pytest.raises(ValueError, match="duplicate"):
        validate_schedule_revision(project_id="prj-1", plan_id="pln-1",
                                   task_ids={"tsk-1"}, entries=(entry, entry), status="DRAFT")


def test_schedule_variance_never_uses_unverified_actuals():
    entry = ScheduleEntry("tsk-1", "2026-12-25T09:00:00Z",
                          "2026-12-25T10:00:00Z", 60)
    actual = TaskActuals("tsk-1", "2026-12-25T09:30:00Z",
                         "2026-12-25T10:30:00Z", "receipt:1", EvidenceStatus.PARTIAL)
    result = calculate_schedule_variance(entry, actual)
    assert result.status == "ACTUALS_UNVERIFIED"
    assert result.start_variance_minutes is None
    verified = TaskActuals("tsk-1", "2026-12-25T09:30:00Z",
                           "2026-12-25T10:30:00Z", "reconciliation:1", EvidenceStatus.VERIFIED)
    result = calculate_schedule_variance(entry, verified)
    assert result.start_variance_minutes == 30
    assert result.finish_variance_minutes == 30
    assert result.actual_duration_minutes == 60


def test_recommendation_requires_evidence_and_valid_confidence():
    item = Recommendation("rec-1", "prj-1", "pln-1", "SCHEDULE",
                          "Blocked dependency", (), ("Keep sequence", "Parallelize"),
                          "Split independent work", confidence=0.8)
    with pytest.raises(ValueError, match="evidence"):
        validate_recommendation(item)
    with pytest.raises(ValueError, match="confidence"):
        validate_recommendation(Recommendation(
            "rec-2", "prj-1", "pln-1", "RISK", "Problem", ("audit:1",),
            ("A",), "B", confidence=1.1
        ))


def test_risk_and_debt_contracts_validate_prioritization_inputs():
    risk = RiskRecord("risk-1", "prj-1", "Integration uncertainty", "Unverified API", 4, 5)
    risk.validate()
    assert risk.score == 20
    debt = TechnicalDebtItem("debt-1", "prj-1", "Duplicate adapter", "Two adapters", 4, 2)
    assert debt.priority_score() == 200


def test_critical_path_and_resource_capacity_are_deterministic():
    result = calculate_critical_path((
        CriticalPathTask("A", 60),
        CriticalPathTask("B", 120, ("A",)),
        CriticalPathTask("C", 30, ("A",)),
        CriticalPathTask("D", 30, ("B", "C")),
    ))
    assert result.project_duration_minutes == 210
    assert result.critical_task_ids == ("A", "B", "D")
    assert result.total_float_minutes["C"] == 90
    demand = ResourceDemand("agent:python", "B", 2, "agents")
    capacity = ResourceCapacity("agent:python", 1, "agents", "2026-12-25T09:00:00Z", "capacity:registry")
    checked = check_resource_capacity(demand, capacity)
    assert checked.status == "OVER_CAPACITY"
    assert checked.utilization_ratio == 2.0


def test_critical_path_rejects_cycles():
    with pytest.raises(ValueError, match="cycle"):
        calculate_critical_path((
            CriticalPathTask("A", 10, ("B",)),
            CriticalPathTask("B", 10, ("A",)),
        ))
