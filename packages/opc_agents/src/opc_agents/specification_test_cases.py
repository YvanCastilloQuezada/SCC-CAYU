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
from collections.abc import Iterable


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
    section_id: str = ""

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
        if not isinstance(self.section_id, str):
            raise SpecificationTestCaseError("section_id must be a string")
        section_id = self.section_id.strip()
        if len(section_id) > 128 or any(ord(char) < 32 for char in section_id):
            raise SpecificationTestCaseError("section_id must be at most 128 characters without controls")
        object.__setattr__(self, "section_id", section_id)

    def canonical_payload(self) -> dict[str, object]:
        payload = asdict(self)
        if not payload["section_id"]:
            payload.pop("section_id")
        return payload



def derive_specification_test_cases(
    requirements: Iterable[object],
    *,
    project_id: str,
    request_id: str,
    route: str,
    contribution_digest_sha256: str,
    default_section_id: str | None = None,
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
    default_section = (
        _required(default_section_id, "default_section_id")
        if default_section_id is not None else ""
    )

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
        raw_section_id = get("section_id")
        if raw_section_id in (None, ""):
            section_id = default_section
        else:
            section_id = _required(raw_section_id, f"{requirement_id}.section_id")
        if len(section_id) > 128 or any(ord(char) < 32 for char in section_id):
            raise SpecificationTestCaseError(f"{requirement_id}.section_id is invalid")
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
            if section_id:
                identity["section_id"] = section_id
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
                section_id=section_id,
            ))
    if not cases:
        raise SpecificationTestCaseError("no verification cases could be derived")
    return tuple(cases)


def service_contract_runner_id(test_case_id: str) -> str:
    """Return the stable schema-safe runner ID for one configured test case."""
    case_id = _required(test_case_id, "test_case_id")
    suffix = hashlib.sha256(case_id.encode("utf-8")).hexdigest()[:32]
    return f"scc.verification.runner.service-contract.{suffix}"


def build_service_contract_runner_registry_from_environment(
    *, environ=None, opener=None
) -> SpecificationVerificationRunnerRegistry:
    """Build a fail-closed HTTP contract runner from trusted process config.

    The task payload selects a runner only. Base URL, host allowlist, probe
    paths, methods and expected responses are supplied by the CAYU process
    environment and are never accepted from task input.
    """
    import json
    import os
    import hashlib
    import urllib.error
    import urllib.request
    from urllib.parse import unquote, urlsplit

    source = os.environ if environ is None else environ
    raw = source.get("SCC_SPECIFICATION_VERIFICATION_PROBES_JSON", "")
    if not raw:
        raise SpecificationTestCaseError(
            "SCC_SPECIFICATION_VERIFICATION_PROBES_JSON is required; verification worker fails closed"
        )
    try:
        config = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        raise SpecificationTestCaseError("verification probe configuration is invalid JSON") from exc
    if not isinstance(config, dict) or set(config) != {"base_url", "allowed_hosts", "probes"}:
        raise SpecificationTestCaseError("verification probe configuration has an invalid shape")
    base_url = config["base_url"]
    allowed_hosts = config["allowed_hosts"]
    probes = config["probes"]
    if not isinstance(base_url, str) or not isinstance(allowed_hosts, list) or not allowed_hosts:
        raise SpecificationTestCaseError("base_url and non-empty allowed_hosts are required")
    parsed_base = urlsplit(base_url)
    if parsed_base.scheme != "https" or not parsed_base.hostname or parsed_base.username or parsed_base.password:
        raise SpecificationTestCaseError("verification base_url must be HTTPS without embedded credentials")
    if parsed_base.hostname.lower() not in {h.lower() for h in allowed_hosts if isinstance(h, str)}:
        raise SpecificationTestCaseError("verification base_url host is not allowlisted")
    if parsed_base.query or parsed_base.fragment:
        raise SpecificationTestCaseError("verification base_url cannot contain query or fragment")
    if not isinstance(probes, dict) or not probes:
        raise SpecificationTestCaseError("at least one trusted probe is required")
    timeout = float(source.get("SCC_SPECIFICATION_VERIFICATION_TIMEOUT_SECONDS", "5"))
    if not 0 < timeout <= 30:
        raise SpecificationTestCaseError("verification timeout must be between 0 and 30 seconds")
    max_body = int(source.get("SCC_SPECIFICATION_VERIFICATION_MAX_BODY_BYTES", "65536"))
    if not 1 <= max_body <= 1_048_576:
        raise SpecificationTestCaseError("verification response limit must be between 1 and 1 MiB")

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    trusted_opener = opener or urllib.request.build_opener(NoRedirect())

    def make_runner(probe):
        if not isinstance(probe, dict) or set(probe) != {
            "method", "path", "expected_status", "expected_body_sha256"
        }:
            raise SpecificationTestCaseError("each trusted probe has an invalid shape")
        method, path = probe["method"], probe["path"]
        expected_status, expected_digest = probe["expected_status"], probe["expected_body_sha256"]
        if method not in {"GET", "HEAD"}:
            raise SpecificationTestCaseError("only GET and HEAD probes are permitted")
        if not isinstance(path, str) or not path.startswith("/") or path.startswith("//") or "?" in path or "#" in path:
            raise SpecificationTestCaseError("probe path must be an absolute path without query or fragment")
        decoded_path = unquote(path)
        if ".." in decoded_path.split("/") or "\\\\" in decoded_path or any(ord(ch) < 32 for ch in decoded_path):
            raise SpecificationTestCaseError("probe path contains forbidden traversal or control characters")
        if type(expected_status) is not int or not 200 <= expected_status <= 299:
            raise SpecificationTestCaseError("expected_status must be a successful 2xx HTTP status")
        if method == "GET":
            if not isinstance(expected_digest, str) or not _SHA256.fullmatch(expected_digest):
                raise SpecificationTestCaseError("GET probes require an expected SHA-256 response digest")
        elif expected_digest is not None:
            raise SpecificationTestCaseError("HEAD probes must set expected_body_sha256 to null")

        def run(case: SpecificationTestCase) -> SpecificationVerificationOutcome:
            evidence = {
                "contract": "scc.specification.http-probe-evidence.v1",
                "test_case_id": case.test_case_id,
                "requirement_id": case.requirement_id,
                "probe_method": method,
                "probe_path": path,
                "expected_status": expected_status,
                "base_host": parsed_base.hostname,
            }
            if case.section_id:
                evidence["section_id"] = case.section_id
            url = base_url.rstrip("/") + path
            request = urllib.request.Request(url, method=method, headers={"Accept": "application/octet-stream"})
            try:
                with trusted_opener.open(request, timeout=timeout) as response:
                    status = response.status
                    body = response.read(max_body + 1) if method == "GET" else b""
                if len(body) > max_body:
                    raise SpecificationTestCaseError("verification response exceeded configured byte limit")
                actual_digest = hashlib.sha256(body).hexdigest() if method == "GET" else None
                passed = status == expected_status and (
                    method == "HEAD" or actual_digest == expected_digest
                )
                evidence.update({
                    "actual_status": status,
                    "actual_body_sha256": actual_digest,
                    "response_bytes": len(body),
                    "result": "PASS" if passed else "FAIL",
                })
                result = "PASS" if passed else "FAIL"
            except urllib.error.HTTPError as exc:
                evidence.update({"actual_status": exc.code, "error": "http_status"})
                result = "FAIL"
            except Exception as exc:
                evidence.update({"error_type": type(exc).__name__, "error": str(exc)[:300]})
                result = "BLOCKED"
            content = json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode("utf-8")
            return SpecificationVerificationOutcome(
                contract=SpecificationVerificationOutcome.CONTRACT,
                test_case_id=case.test_case_id,
                terminal_status="SUCCEEDED" if result in {"PASS", "FAIL"} else "FAILED",
                result=result,
                evidence_content=content,
                evidence_content_type="application/json",
            )
        return run

    runners = {}
    for case_id, probe in probes.items():
        if not isinstance(case_id, str) or not case_id.strip():
            raise SpecificationTestCaseError("probe keys must be non-empty test_case_id values")
        runners[service_contract_runner_id(case_id)] = make_runner(probe)
    return SpecificationVerificationRunnerRegistry(runners)


__all__ = [
    "SpecificationTestCase",
    "SpecificationTestCaseError",
    "derive_specification_test_cases",
    "SpecificationVerificationOutcome",
    "SpecificationVerificationRunnerRegistry",
    "execute_specification_test_case",
    "build_specification_verification_task_result",
    "service_contract_runner_id",
    "build_service_contract_runner_registry_from_environment",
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
    result = {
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
    }
    if case.section_id:
        result["section_id"] = case.section_id
    return result
