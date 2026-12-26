"""Basic Project Director contracts for planning, control and optimization.

These immutable contracts provide a stable first-level domain boundary. They do
not grant authority, dispatch work, infer runtime identity, or persist schedules.
SCC remains the governance authority; CAYU remains the execution engine.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class RecommendationStatus(str, Enum):
    PROPOSED = "PROPOSED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    SUPERSEDED = "SUPERSEDED"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class EvidenceStatus(str, Enum):
    MISSING = "MISSING"
    PARTIAL = "PARTIAL"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"


@dataclass(frozen=True, slots=True)
class ScheduleEntry:
    task_id: str
    planned_start_at: str
    planned_finish_at: str
    planned_duration_minutes: int
    milestone: bool = False
    timezone_name: str = "UTC"

    def validate(self) -> None:
        start = _aware_datetime(self.planned_start_at, "planned_start_at")
        finish = _aware_datetime(self.planned_finish_at, "planned_finish_at")
        if finish <= start:
            raise ValueError("planned_finish_at must be after planned_start_at")
        if type(self.planned_duration_minutes) is not int or self.planned_duration_minutes <= 0:
            raise ValueError("planned_duration_minutes must be a positive integer")
        if not self.task_id.strip() or not self.timezone_name.strip():
            raise ValueError("task_id and timezone_name are required")


@dataclass(frozen=True, slots=True)
class ScheduleRevision:
    schedule_id: str
    project_id: str
    plan_id: str
    revision: int
    status: str
    entries: tuple[ScheduleEntry, ...]
    created_at: str
    published_at: str | None = None
    supersedes_schedule_id: str | None = None


@dataclass(frozen=True, slots=True)
class TaskActuals:
    task_id: str
    actual_start_at: str | None = None
    actual_finish_at: str | None = None
    evidence_ref: str | None = None
    evidence_status: EvidenceStatus = EvidenceStatus.MISSING


@dataclass(frozen=True, slots=True)
class ScheduleVariance:
    task_id: str
    start_variance_minutes: int | None
    finish_variance_minutes: int | None
    actual_duration_minutes: int | None
    status: str


@dataclass(frozen=True, slots=True)
class ResourceDemand:
    resource_id: str
    task_id: str
    units: float
    unit_name: str
    window_start_at: str | None = None
    window_finish_at: str | None = None


@dataclass(frozen=True, slots=True)
class ResourceCapacity:
    resource_id: str
    available_units: float
    unit_name: str
    measured_at: str
    source_ref: str


@dataclass(frozen=True, slots=True)
class RiskRecord:
    risk_id: str
    project_id: str
    title: str
    description: str
    probability: int
    impact: int
    owner_ref: str | None = None
    mitigation: str | None = None
    evidence_refs: tuple[str, ...] = ()
    status: str = "OPEN"

    @property
    def score(self) -> int:
        return self.probability * self.impact

    def validate(self) -> None:
        if not 1 <= self.probability <= 5 or not 1 <= self.impact <= 5:
            raise ValueError("risk probability and impact must be between 1 and 5")
        if not self.title.strip():
            raise ValueError("risk title is required")


@dataclass(frozen=True, slots=True)
class Recommendation:
    recommendation_id: str
    project_id: str
    plan_id: str
    category: str
    problem: str
    evidence_refs: tuple[str, ...]
    alternatives: tuple[str, ...]
    proposed_action: str
    expected_time_impact_minutes: int | None = None
    expected_cost_impact: float | None = None
    expected_quality_impact: str | None = None
    risk_level: RiskLevel = RiskLevel.MEDIUM
    confidence: float = 0.0
    assumptions: tuple[str, ...] = ()
    requires_scc_authorization: bool = True
    status: RecommendationStatus = RecommendationStatus.PROPOSED


@dataclass(frozen=True, slots=True)
class Scenario:
    scenario_id: str
    project_id: str
    plan_id: str
    name: str
    assumptions: tuple[str, ...]
    estimated_duration_minutes: int | None
    estimated_cost: float | None
    risk_level: RiskLevel
    quality_constraints: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ArchitectureDecision:
    decision_id: str
    project_id: str
    title: str
    context: str
    decision: str
    consequences: tuple[str, ...]
    alternatives: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    status: str = "PROPOSED"


@dataclass(frozen=True, slots=True)
class IntegrationCheckpoint:
    checkpoint_id: str
    project_id: str
    plan_id: str
    component_refs: tuple[str, ...]
    contract_refs: tuple[str, ...]
    required_test_refs: tuple[str, ...]
    evidence_status: EvidenceStatus = EvidenceStatus.MISSING
    accepted_by_scc: bool = False


@dataclass(frozen=True, slots=True)
class TechnicalDebtItem:
    debt_id: str
    project_id: str
    title: str
    description: str
    impact: int
    remediation_cost: int
    evidence_refs: tuple[str, ...] = ()
    status: str = "OPEN"

    def priority_score(self) -> int:
        if not 1 <= self.impact <= 5 or self.remediation_cost < 1:
            raise ValueError("impact must be 1..5 and remediation_cost positive")
        return self.impact * 100 // self.remediation_cost


@dataclass(frozen=True, slots=True)
class LessonRecord:
    lesson_id: str
    project_id: str
    category: str
    observation: str
    root_cause: str
    recommended_prevention: str
    evidence_refs: tuple[str, ...]
    reusable: bool = False


@dataclass(frozen=True, slots=True)
class PortfolioProject:
    project_id: str
    priority: int
    strategic_value: int
    risk_level: RiskLevel
    resource_demand_refs: tuple[str, ...] = ()
    dependency_project_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ProjectControlSnapshot:
    project_id: str
    plan_id: str
    schedule_revision_id: str | None
    task_count: int
    assigned_task_count: int
    scheduled_task_count: int
    blocked_task_count: int
    risk_count: int
    open_debt_count: int
    pending_recommendation_count: int
    evidence_status: EvidenceStatus
    limitations: tuple[str, ...] = ()


def _aware_datetime(value: str, field_name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{field_name} must be a valid ISO-8601 timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field_name} must include a timezone offset")
    return parsed


def validate_schedule_revision(
    *, project_id: str, plan_id: str, task_ids: set[str],
    entries: tuple[ScheduleEntry, ...], status: str,
) -> None:
    if not project_id.strip() or not plan_id.strip():
        raise ValueError("project_id and plan_id are required")
    if status not in {"DRAFT", "PUBLISHED", "SUPERSEDED"}:
        raise ValueError("invalid schedule status")
    seen: set[str] = set()
    for entry in entries:
        entry.validate()
        if entry.task_id not in task_ids:
            raise ValueError(f"scheduled task is not part of plan: {entry.task_id}")
        if entry.task_id in seen:
            raise ValueError(f"duplicate schedule entry: {entry.task_id}")
        seen.add(entry.task_id)


def calculate_schedule_variance(
    entry: ScheduleEntry, actual: TaskActuals,
) -> ScheduleVariance:
    entry.validate()
    if actual.task_id != entry.task_id:
        raise ValueError("actuals task_id does not match schedule entry")
    if actual.evidence_status != EvidenceStatus.VERIFIED or not actual.evidence_ref:
        return ScheduleVariance(entry.task_id, None, None, None, "ACTUALS_UNVERIFIED")
    planned_start = _aware_datetime(entry.planned_start_at, "planned_start_at")
    planned_finish = _aware_datetime(entry.planned_finish_at, "planned_finish_at")
    actual_start = _aware_datetime(actual.actual_start_at, "actual_start_at") if actual.actual_start_at else None
    actual_finish = _aware_datetime(actual.actual_finish_at, "actual_finish_at") if actual.actual_finish_at else None
    start_delta = int((actual_start - planned_start).total_seconds() // 60) if actual_start else None
    finish_delta = int((actual_finish - planned_finish).total_seconds() // 60) if actual_finish else None
    duration = int((actual_finish - actual_start).total_seconds() // 60) if actual_start and actual_finish else None
    return ScheduleVariance(entry.task_id, start_delta, finish_delta, duration, "VERIFIED_ACTUALS")


def rank_recommendations(items: tuple[Recommendation, ...]) -> tuple[Recommendation, ...]:
    return tuple(sorted(items, key=lambda item: (
        item.status != RecommendationStatus.PROPOSED,
        item.risk_level == RiskLevel.CRITICAL,
        -item.confidence,
        item.recommendation_id,
    )))


def validate_recommendation(item: Recommendation) -> None:
    if not 0.0 <= item.confidence <= 1.0:
        raise ValueError("recommendation confidence must be between 0 and 1")
    if not item.problem.strip() or not item.proposed_action.strip():
        raise ValueError("recommendation problem and proposed_action are required")
    if not item.evidence_refs:
        raise ValueError("recommendation requires at least one evidence reference")


def portfolio_priority(project: PortfolioProject) -> tuple[int, int, str]:
    if not 1 <= project.priority <= 100 or not 1 <= project.strategic_value <= 5:
        raise ValueError("portfolio priority must be 1..100 and strategic_value 1..5")
    return (-project.priority, -project.strategic_value, project.project_id)


@dataclass(frozen=True, slots=True)
class CriticalPathTask:
    task_id: str
    duration_minutes: int
    depends_on: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class CriticalPathResult:
    project_duration_minutes: int
    critical_task_ids: tuple[str, ...]
    earliest_start_minutes: dict[str, int]
    earliest_finish_minutes: dict[str, int]
    latest_start_minutes: dict[str, int]
    latest_finish_minutes: dict[str, int]
    total_float_minutes: dict[str, int]


def calculate_critical_path(tasks: tuple[CriticalPathTask, ...]) -> CriticalPathResult:
    """Deterministic CPM for a finite task DAG; durations are estimates, not actuals."""
    by_id = {task.task_id: task for task in tasks}
    if not tasks or len(by_id) != len(tasks):
        raise ValueError("critical path requires non-empty unique task IDs")
    for task in tasks:
        if not task.task_id.strip() or type(task.duration_minutes) is not int or task.duration_minutes <= 0:
            raise ValueError("task IDs and positive integer durations are required")
        if len(set(task.depends_on)) != len(task.depends_on):
            raise ValueError("duplicate task dependency")
        if set(task.depends_on) - by_id.keys() or task.task_id in task.depends_on:
            raise ValueError("missing or self-referential task dependency")
    remaining = set(by_id)
    order: list[str] = []
    while remaining:
        ready = sorted(
            task_id for task_id in remaining
            if set(by_id[task_id].depends_on).issubset(order)
        )
        if not ready:
            raise ValueError("dependency cycle detected")
        order.extend(ready)
        remaining.difference_update(ready)
    es: dict[str, int] = {}
    ef: dict[str, int] = {}
    successors: dict[str, list[str]] = {task_id: [] for task_id in by_id}
    for task_id in order:
        task = by_id[task_id]
        es[task_id] = max((ef[parent] for parent in task.depends_on), default=0)
        ef[task_id] = es[task_id] + task.duration_minutes
        for parent in task.depends_on:
            successors[parent].append(task_id)
    duration = max(ef.values())
    lf: dict[str, int] = {}
    ls: dict[str, int] = {}
    for task_id in reversed(order):
        lf[task_id] = min((ls[child] for child in successors[task_id]), default=duration)
        ls[task_id] = lf[task_id] - by_id[task_id].duration_minutes
    slack = {task_id: ls[task_id] - es[task_id] for task_id in by_id}
    critical = tuple(task_id for task_id in order if slack[task_id] == 0)
    return CriticalPathResult(duration, critical, es, ef, ls, lf, slack)


@dataclass(frozen=True, slots=True)
class ResourceCapacityCheck:
    resource_id: str
    demand_units: float
    available_units: float
    utilization_ratio: float | None
    status: str


def check_resource_capacity(
    demand: ResourceDemand, capacity: ResourceCapacity,
) -> ResourceCapacityCheck:
    if demand.resource_id != capacity.resource_id or demand.unit_name != capacity.unit_name:
        raise ValueError("resource identity and units must match")
    if demand.units < 0 or capacity.available_units < 0:
        raise ValueError("resource units cannot be negative")
    if capacity.available_units == 0:
        return ResourceCapacityCheck(demand.resource_id, demand.units, 0.0, None,
                                     "NO_CAPACITY" if demand.units else "ZERO_DEMAND")
    ratio = demand.units / capacity.available_units
    return ResourceCapacityCheck(
        demand.resource_id, demand.units, capacity.available_units, ratio,
        "OVER_CAPACITY" if ratio > 1 else "WITHIN_CAPACITY",
    )
