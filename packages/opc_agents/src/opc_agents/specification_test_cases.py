"""Deterministic verification cases derived from approved specification content.

This module plans cases; it does not execute tests or claim requirement coverage.
Every case remains bound to the exact contribution digest that supplied its
acceptance criterion and verification method.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable


class SpecificationTestCaseError(ValueError):
    """Raised when a requirement cannot yield an auditable verification case."""


_SHA256 = re.compile(r"[0-9a-f]{64}")
_REQUIREMENT_ID = re.compile(r"[A-Z][A-Z0-9]*-[0-9]{3,}")


def _required(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SpecificationTestCaseError(f"{field} must be non-empty")
    return value.strip()


@dataclass(frozen=True, slots=True)
class SpecificationTestCase:
    test_case_id: str
    project_id: str
    request_id: str
    route: str
    requirement_id: str
    contribution_digest_sha256: str
    acceptance_criterion: str
    verification_method: str

    CONTRACT = "scc.specification.test-case.v1"

    def __post_init__(self) -> None:
        for field in (
            "test_case_id", "project_id", "request_id", "requirement_id",
            "acceptance_criterion", "verification_method",
        ):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        if self.route not in {"A", "B", "C"}:
            raise SpecificationTestCaseError("route must be A, B or C")
        if not _REQUIREMENT_ID.fullmatch(self.requirement_id):
            raise SpecificationTestCaseError("requirement_id is not a stable typed ID")
        if not isinstance(self.contribution_digest_sha256, str) or not _SHA256.fullmatch(
            self.contribution_digest_sha256
        ):
            raise SpecificationTestCaseError("contribution_digest_sha256 must be lowercase SHA-256")


def derive_specification_test_cases(
    requirements: Iterable[object],
    *,
    project_id: str,
    request_id: str,
    route: str,
    contribution_digest_sha256: str,
) -> tuple[SpecificationTestCase, ...]:
    """Derive one deterministic case per acceptance criterion; fail closed.

    A requirement with no acceptance criteria or no verification method is a
    specification gap, not a reason to synthesize a test or silently omit it.
    """
    project = _required(project_id, "project_id")
    request = _required(request_id, "request_id")
    if route not in {"A", "B", "C"}:
        raise SpecificationTestCaseError("route must be A, B or C")
    if not isinstance(contribution_digest_sha256, str) or not _SHA256.fullmatch(
        contribution_digest_sha256
    ):
        raise SpecificationTestCaseError("contribution_digest_sha256 must be lowercase SHA-256")

    cases: list[SpecificationTestCase] = []
    seen: set[str] = set()
    for requirement in requirements:
        if isinstance(requirement, dict):
            get = requirement.get
        else:
            get = lambda name, default=None: getattr(requirement, name, default)
        requirement_id = _required(get("requirement_id"), "requirement_id")
        if not _REQUIREMENT_ID.fullmatch(requirement_id):
            raise SpecificationTestCaseError("requirement_id is not a stable typed ID")
        method = _required(get("verification_method"), f"{requirement_id}.verification_method")
        criteria = get("acceptance_criteria")
        if not isinstance(criteria, (list, tuple)) or not criteria:
            raise SpecificationTestCaseError(
                f"{requirement_id} has no acceptance criteria; verification planning blocked"
            )
        for index, criterion_value in enumerate(criteria, start=1):
            criterion = _required(criterion_value, f"{requirement_id}.acceptance_criteria[{index - 1}]")
            identity = {
                "project_id": project,
                "request_id": request,
                "route": route,
                "requirement_id": requirement_id,
                "contribution_digest_sha256": contribution_digest_sha256,
                "criterion_index": index,
                "acceptance_criterion": criterion,
                "verification_method": method,
            }
            canonical = json.dumps(identity, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            suffix = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
            case_id = f"SPEC-{requirement_id}-{index:03d}-{suffix}"
            if case_id in seen:
                raise SpecificationTestCaseError("duplicate derived test case identity")
            seen.add(case_id)
            cases.append(SpecificationTestCase(
                test_case_id=case_id,
                project_id=project,
                request_id=request,
                route=route,
                requirement_id=requirement_id,
                contribution_digest_sha256=contribution_digest_sha256,
                acceptance_criterion=criterion,
                verification_method=method,
            ))
    if not cases:
        raise SpecificationTestCaseError("no verification cases could be derived")
    return tuple(cases)


__all__ = [
    "SpecificationTestCase",
    "SpecificationTestCaseError",
    "derive_specification_test_cases",
]



@dataclass(frozen=True, slots=True)
class SpecificationVerificationOutcome:
    """Output contract of one trusted, pre-registered verification runner."""

    contract: str
    test_case_id: str
    terminal_status: str
    result: str
    evidence_content: bytes
    evidence_content_type: str

    CONTRACT = "scc.specification.verification-runner-outcome.v1"

    def __post_init__(self) -> None:
        for field in ("test_case_id", "evidence_content_type"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        if self.contract != self.CONTRACT:
            raise SpecificationTestCaseError("verification runner outcome contract mismatch")
        if self.terminal_status not in {"SUCCEEDED", "FAILED", "CANCELLED"}:
            raise SpecificationTestCaseError("verification runner terminal_status is invalid")
        if self.result not in {"PASS", "FAIL", "BLOCKED"}:
            raise SpecificationTestCaseError("verification runner result is invalid")
        if not isinstance(self.evidence_content, bytes) or not self.evidence_content:
            raise SpecificationTestCaseError("verification runner must return non-empty evidence bytes")
        if len(self.evidence_content) > 1_048_576:
            raise SpecificationTestCaseError("verification evidence exceeds the 1 MiB contract limit")
        if self.result == "PASS" and self.terminal_status != "SUCCEEDED":
            raise SpecificationTestCaseError("PASS requires SUCCEEDED terminal status")
        if self.result == "FAIL" and self.terminal_status != "SUCCEEDED":
            raise SpecificationTestCaseError("FAIL requires a completed verification run")


class SpecificationVerificationRunnerRegistry:
    """Allowlist of trusted in-process runners; never interprets case text as code."""

    def __init__(self, runners: dict[str, object] | None = None) -> None:
        self._runners: dict[str, object] = {}
        for runner_id, runner in (runners or {}).items():
            self.register(runner_id, runner)

    def register(self, runner_id: str, runner: object) -> None:
        key = _required(runner_id, "runner_id")
        if not key.startswith("scc.verification.runner."):
            raise SpecificationTestCaseError("runner_id must use the scc.verification.runner namespace")
        if not callable(runner):
            raise SpecificationTestCaseError("verification runner must be callable")
        if key in self._runners:
            raise SpecificationTestCaseError(f"verification runner already registered: {key}")
        self._runners[key] = runner

    def resolve(self, runner_id: str):
        key = _required(runner_id, "runner_id")
        try:
            return self._runners[key]
        except KeyError as exc:
            raise SpecificationTestCaseError(f"verification runner is not allowlisted: {key}") from exc

    def runner_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._runners))


def execute_specification_test_case(
    case: SpecificationTestCase,
    *,
    runner_id: str,
    registry: SpecificationVerificationRunnerRegistry,
) -> SpecificationVerificationOutcome:
    """Invoke only a trusted registered runner and validate its typed outcome.

    The acceptance criterion and verification method remain descriptive data.
    They are passed to the selected trusted runner as a typed case; they are
    never evaluated as Python, shell, SQL or dynamically imported code.
    """
    if not isinstance(case, SpecificationTestCase):
        raise SpecificationTestCaseError("case must use SpecificationTestCase")
    if not isinstance(registry, SpecificationVerificationRunnerRegistry):
        raise SpecificationTestCaseError("registry must use SpecificationVerificationRunnerRegistry")
    runner = registry.resolve(runner_id)
    outcome = runner(case)
    if not isinstance(outcome, SpecificationVerificationOutcome):
        raise SpecificationTestCaseError("trusted runner returned an invalid outcome type")
    if outcome.test_case_id != case.test_case_id:
        raise SpecificationTestCaseError("runner outcome is detached from the planned test case")
    return outcome


def build_specification_verification_task_result(
    case: SpecificationTestCase,
    outcome: SpecificationVerificationOutcome,
    *,
    task_id: str,
    executor_id: str,
    claim_generation: int,
) -> dict[str, object]:
    """Bind runner output to authoritative CAYU task/claim identity.

    runtime_execution_id is the native CAYU task ID, never runner-supplied.
    The worker must pass task.id, its authenticated worker_id and the active
    claim_generation from the leased Task object.
    """
    if not isinstance(case, SpecificationTestCase):
        raise SpecificationTestCaseError("case must use SpecificationTestCase")
    if not isinstance(outcome, SpecificationVerificationOutcome):
        raise SpecificationTestCaseError("outcome must use SpecificationVerificationOutcome")
    if outcome.test_case_id != case.test_case_id:
        raise SpecificationTestCaseError("runner outcome is detached from planned case")
    task_identity = _required(task_id, "task_id")
    executor_identity = _required(executor_id, "executor_id")
    if isinstance(claim_generation, bool) or not isinstance(claim_generation, int) or claim_generation < 1:
        raise SpecificationTestCaseError("claim_generation must be a positive integer")
    if outcome.result in {"PASS", "FAIL"} and outcome.terminal_status != "SUCCEEDED":
        raise SpecificationTestCaseError("PASS/FAIL require SUCCEEDED terminal status")
    return {
        "contract": "scc.specification.verification-task-result.v1",
        "project_id": case.project_id,
        "request_id": case.request_id,
        "route": case.route,
        "requirement_id": case.requirement_id,
        "contribution_digest_sha256": case.contribution_digest_sha256,
        "task_id": task_identity,
        "test_case_id": case.test_case_id,
        "runtime_execution_id": task_identity,
        "executor_id": executor_identity,
        "claim_generation": claim_generation,
        "terminal_status": outcome.terminal_status,
        "result": outcome.result,
        "evidence_content": outcome.evidence_content,
        "evidence_content_type": outcome.evidence_content_type,
    }
