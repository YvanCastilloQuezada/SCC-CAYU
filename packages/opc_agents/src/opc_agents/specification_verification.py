"""Fail-closed traceability record for requirement verification evidence.

This contract links an already assembled specification requirement to a CAYU
task, a named verification case, a concrete runtime execution and a durable
artifact digest. It does not execute tests, persist records, or approve a
specification; callers must obtain each identity from its authoritative source.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from collections.abc import Mapping


class SpecificationVerificationError(ValueError):
    """Raised when a requirement-to-test evidence link is incomplete or invalid."""


_SHA256 = re.compile(r"[0-9a-f]{64}")
_REQUIREMENT_ID = re.compile(r"[A-Z][A-Z0-9]*-[0-9]{3,}")
_TRACEPARENT = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}$")


def _required(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SpecificationVerificationError(f"{field} must be non-empty")
    return value.strip()


@dataclass(frozen=True)
class SpecificationVerificationLink:
    verification_id: str
    project_id: str
    request_id: str
    route: str
    requirement_id: str
    contribution_digest_sha256: str
    task_id: str
    test_case_id: str
    runtime_execution_id: str
    executor_id: str
    claim_generation: int
    artifact_store_id: str
    artifact_id: str
    evidence_digest_sha256: str
    execution_identity_verified: bool
    terminal_status: str
    artifact_readback_verified: bool
    result: str
    section_id: str = ""

    CONTRACT = "scc.specification.verification-link.v1"

    def __post_init__(self) -> None:
        for field in (
            "verification_id", "project_id", "request_id", "requirement_id",
            "task_id", "test_case_id", "runtime_execution_id", "executor_id",
            "artifact_store_id", "artifact_id",
        ):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        if not isinstance(self.route, str) or self.route not in {"A", "B", "C"}:
            raise SpecificationVerificationError("route must be A, B or C")
        if not _REQUIREMENT_ID.fullmatch(self.requirement_id):
            raise SpecificationVerificationError("requirement_id is not a stable typed ID")
        for field in ("contribution_digest_sha256", "evidence_digest_sha256"):
            value = _required(getattr(self, field), field)
            if not _SHA256.fullmatch(value):
                raise SpecificationVerificationError(f"{field} must be a lowercase SHA-256 hex digest")
        if isinstance(self.claim_generation, bool) or not isinstance(self.claim_generation, int) or self.claim_generation < 1:
            raise SpecificationVerificationError("claim_generation must be a positive integer")
        if type(self.execution_identity_verified) is not bool:
            raise SpecificationVerificationError("execution_identity_verified must be boolean")
        if type(self.artifact_readback_verified) is not bool:
            raise SpecificationVerificationError("artifact_readback_verified must be boolean")
        if not isinstance(self.terminal_status, str) or self.terminal_status not in {"SUCCEEDED", "FAILED", "CANCELLED"}:
            raise SpecificationVerificationError("terminal_status must be a recognized terminal status")
        if not isinstance(self.result, str) or self.result not in {"PASS", "FAIL", "BLOCKED"}:
            raise SpecificationVerificationError("result must be PASS, FAIL or BLOCKED")
        if not isinstance(self.section_id, str):
            raise SpecificationVerificationError("section_id must be a string")
        section_id = self.section_id.strip()
        if len(section_id) > 128 or any(ord(char) < 32 for char in section_id):
            raise SpecificationVerificationError("section_id must be at most 128 characters without controls")
        object.__setattr__(self, "section_id", section_id)

    @property
    def satisfies_requirement(self) -> bool:
        """Coverage requires a PASS, verified execution identity, success and readback."""
        return (
            self.result == "PASS"
            and self.execution_identity_verified
            and self.terminal_status == "SUCCEEDED"
            and self.artifact_readback_verified
        )

    def canonical_payload(self) -> dict:
        payload = asdict(self)
        if not payload["section_id"]:
            payload.pop("section_id")
        return payload

    @property
    def digest_sha256(self) -> str:
        raw = json.dumps(
            {"contract": self.CONTRACT, **self.canonical_payload()},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def validate_verification_links(
    links: tuple[SpecificationVerificationLink, ...] | list[SpecificationVerificationLink],
    *,
    project_id: str,
    request_id: str,
    route: str,
    requirement_ids: tuple[str, ...] | list[str],
) -> dict[str, tuple[SpecificationVerificationLink, ...]]:
    """Validate a traceability set and return links grouped by requirement.

    The validator rejects cross-project/request/route links, unknown requirement
    IDs, duplicate verification IDs, and duplicate task/test pairs. It does not
    infer coverage: a requirement is covered only when at least one link is PASS.
    """
    if not isinstance(links, (tuple, list)):
        raise SpecificationVerificationError("links must be a list or tuple")
    if route not in {"A", "B", "C"}:
        raise SpecificationVerificationError("route must be A, B or C")
    expected_project = _required(project_id, "project_id")
    expected_request = _required(request_id, "request_id")
    expected_ids = set(requirement_ids)
    if not expected_ids:
        raise SpecificationVerificationError("requirement_ids must not be empty")
    if any(not isinstance(item, SpecificationVerificationLink) for item in links):
        raise SpecificationVerificationError("all links must use SpecificationVerificationLink")
    verification_ids = [item.verification_id for item in links]
    if len(verification_ids) != len(set(verification_ids)):
        raise SpecificationVerificationError("verification IDs must be unique")
    task_test_pairs = [(item.task_id, item.test_case_id) for item in links]
    if len(task_test_pairs) != len(set(task_test_pairs)):
        raise SpecificationVerificationError("task/test case pairs must be unique")
    grouped: dict[str, list[SpecificationVerificationLink]] = {
        requirement_id: [] for requirement_id in sorted(expected_ids)
    }
    for item in links:
        if (item.project_id, item.request_id, item.route) != (
            expected_project, expected_request, route
        ):
            raise SpecificationVerificationError("verification link project/request/route mismatch")
        if item.requirement_id not in expected_ids:
            raise SpecificationVerificationError("verification link references an unknown requirement")
        grouped[item.requirement_id].append(item)
    return {key: tuple(value) for key, value in grouped.items()}



def validate_verification_case_links(
    links: tuple[SpecificationVerificationLink, ...] | list[SpecificationVerificationLink],
    *,
    planned_cases: tuple[object, ...] | list[object],
    project_id: str,
    request_id: str,
    route: str,
) -> dict[str, tuple[SpecificationVerificationLink, ...]]:
    """Validate exact planned-case coverage and bind each result to its source digest.

    Unlike requirement-level grouping, this gate requires one and only one
    verification link for every deterministic test_case_id in the published
    plan. A matching requirement ID alone is insufficient: contribution digest
    and project/request/route must also match the exact planned case.
    """
    from .specification_test_cases import SpecificationTestCase

    if not isinstance(planned_cases, (tuple, list)) or not planned_cases:
        raise SpecificationVerificationError("planned_cases must be a non-empty list or tuple")
    if any(not isinstance(case, SpecificationTestCase) for case in planned_cases):
        raise SpecificationVerificationError("planned_cases must use SpecificationTestCase")
    case_ids = [case.test_case_id for case in planned_cases]
    if len(case_ids) != len(set(case_ids)):
        raise SpecificationVerificationError("planned test_case_id values must be unique")
    requirement_ids = sorted({case.requirement_id for case in planned_cases})
    grouped = validate_verification_links(
        links,
        project_id=project_id,
        request_id=request_id,
        route=route,
        requirement_ids=requirement_ids,
    )
    links_by_case = {item.test_case_id: item for item in links}
    if len(links_by_case) != len(links):
        raise SpecificationVerificationError("each planned test case must have exactly one verification link")
    expected_ids = set(case_ids)
    actual_ids = set(links_by_case)
    if actual_ids != expected_ids:
        missing = sorted(expected_ids - actual_ids)
        unexpected = sorted(actual_ids - expected_ids)
        raise SpecificationVerificationError(
            f"verification case coverage is not exact; missing={missing}, unexpected={unexpected}"
        )
    cases_by_id = {case.test_case_id: case for case in planned_cases}
    for test_case_id, item in links_by_case.items():
        case = cases_by_id[test_case_id]
        if (
            item.requirement_id != case.requirement_id
            or item.section_id != case.section_id
            or item.contribution_digest_sha256 != case.contribution_digest_sha256
            or (item.project_id, item.request_id, item.route)
            != (case.project_id, case.request_id, case.route)
        ):
            raise SpecificationVerificationError(
                f"verification link {test_case_id} is detached from its immutable planned case"
            )
    return grouped


def covered_requirement_ids(
    grouped_links: dict[str, tuple[SpecificationVerificationLink, ...]],
) -> tuple[str, ...]:
    """Return only requirements with at least one successful verification link."""
    return tuple(sorted(
        requirement_id
        for requirement_id, links in grouped_links.items()
        if any(link.satisfies_requirement for link in links)
    ))



def build_specification_verification_link(
    *,
    verification_id: str,
    planned_case: object,
    task_result: Mapping[str, object],
    artifact_readback: Mapping[str, object],
) -> SpecificationVerificationLink:
    """Build a link only from a durable CAYU result and verified ArtifactStore readback.

    This adapter deliberately consumes an explicit verification-task result
    contract. A specialist contribution result is not a test execution result
    and must never be passed here. The runner must persist the task result and
    evidence artifact before this function can produce a PASS-capable link.
    """
    from .specification_test_cases import SpecificationTestCase

    if not isinstance(planned_case, SpecificationTestCase):
        raise SpecificationVerificationError("planned_case must use SpecificationTestCase")
    if not isinstance(task_result, Mapping):
        raise SpecificationVerificationError("task_result must be an object")
    if task_result.get("contract") != "scc.specification.verification-task-result.v1":
        raise SpecificationVerificationError("task_result contract is not a verification execution result")

    task_fields = (
        "project_id", "request_id", "route", "requirement_id",
        "contribution_digest_sha256", "task_id", "test_case_id",
        "runtime_execution_id", "executor_id", "claim_generation",
        "terminal_status", "result",
    )
    missing = [field for field in task_fields if field not in task_result]
    if missing:
        raise SpecificationVerificationError(
            "task_result is missing authoritative fields: " + ", ".join(missing)
        )
    expected = {
        "project_id": planned_case.project_id,
        "request_id": planned_case.request_id,
        "route": planned_case.route,
        "requirement_id": planned_case.requirement_id,
        "contribution_digest_sha256": planned_case.contribution_digest_sha256,
        "test_case_id": planned_case.test_case_id,
    }
    for field, value in expected.items():
        if task_result.get(field) != value:
            raise SpecificationVerificationError(
                f"task_result {field} differs from the immutable planned case"
            )

    if not isinstance(artifact_readback, Mapping):
        raise SpecificationVerificationError("artifact_readback must be an object")
    if artifact_readback.get("contract") != "scc.specification.verification-readback.v1":
        raise SpecificationVerificationError("artifact_readback contract is not verified evidence readback")
    content = artifact_readback.get("content")
    if not isinstance(content, bytes) or not content:
        raise SpecificationVerificationError("artifact_readback content must be non-empty bytes")
    evidence_digest = hashlib.sha256(content).hexdigest()
    metadata = artifact_readback.get("metadata")
    if not isinstance(metadata, Mapping):
        raise SpecificationVerificationError("artifact_readback metadata must be an object")

    readback_fields = {
        "project_id": expected["project_id"],
        "request_id": expected["request_id"],
        "route": expected["route"],
        "requirement_id": expected["requirement_id"],
        "contribution_digest_sha256": expected["contribution_digest_sha256"],
        "task_id": task_result["task_id"],
        "test_case_id": expected["test_case_id"],
        "runtime_execution_id": task_result["runtime_execution_id"],
        "executor_id": task_result["executor_id"],
        "claim_generation": task_result["claim_generation"],
        "terminal_status": task_result["terminal_status"],
        "result": task_result["result"],
        "evidence_digest_sha256": evidence_digest,
    }
    if planned_case.section_id:
        readback_fields["section_id"] = planned_case.section_id
        if task_result.get("section_id") != planned_case.section_id:
            raise SpecificationVerificationError("task_result section_id differs from the immutable planned case")
    for field, value in readback_fields.items():
        if metadata.get(field) != value:
            raise SpecificationVerificationError(
                f"ArtifactStore readback metadata {field} does not match durable task result"
            )

    artifact_store_id = _required(
        artifact_readback.get("artifact_store_id"), "artifact_store_id"
    )
    artifact_id = _required(artifact_readback.get("artifact_id"), "artifact_id")
    return SpecificationVerificationLink(
        verification_id=verification_id,
        project_id=planned_case.project_id,
        request_id=planned_case.request_id,
        route=planned_case.route,
        requirement_id=planned_case.requirement_id,
        contribution_digest_sha256=planned_case.contribution_digest_sha256,
        task_id=_required(task_result.get("task_id"), "task_id"),
        test_case_id=planned_case.test_case_id,
        runtime_execution_id=_required(
            task_result.get("runtime_execution_id"), "runtime_execution_id"
        ),
        executor_id=_required(task_result.get("executor_id"), "executor_id"),
        claim_generation=task_result.get("claim_generation"),
        artifact_store_id=artifact_store_id,
        artifact_id=artifact_id,
        evidence_digest_sha256=evidence_digest,
        execution_identity_verified=True,
        terminal_status=task_result.get("terminal_status"),
        artifact_readback_verified=True,
        result=task_result.get("result"),
        section_id=planned_case.section_id,
    )



async def persist_specification_verification_evidence(
    artifact_store: object,
    *,
    task_result: Mapping[str, object],
    evidence_content: bytes,
    evidence_content_type: str,
    environment_name: str,
) -> dict[str, object]:
    """Persist one completed verification result and return verified readback.

    Artifact identity is deterministic for the CAYU task and planned test case.
    The helper does not create task results or assert worker identity; those
    values must already come from the durable CAYU task result.
    """
    if artifact_store is None:
        raise SpecificationVerificationError("ArtifactStore is required")
    if not isinstance(task_result, Mapping):
        raise SpecificationVerificationError("task_result must be an object")
    required_fields = (
        "project_id", "request_id", "route", "requirement_id",
        "contribution_digest_sha256", "task_id", "test_case_id",
        "runtime_execution_id", "executor_id", "claim_generation",
        "terminal_status", "result",
    )
    if task_result.get("contract") != "scc.specification.verification-task-result.v1":
        raise SpecificationVerificationError("task_result is not a durable verification task result")
    missing = [field for field in required_fields if field not in task_result]
    if missing:
        raise SpecificationVerificationError(
            "task_result is missing authoritative fields: " + ", ".join(missing)
        )
    if not isinstance(evidence_content, bytes) or not evidence_content:
        raise SpecificationVerificationError("evidence_content must be non-empty bytes")
    if len(evidence_content) > 1_048_576:
        raise SpecificationVerificationError("verification evidence exceeds 1 MiB")
    content_type = _required(evidence_content_type, "evidence_content_type")
    environment = _required(environment_name, "environment_name")
    if not all(isinstance(task_result[field], str) and task_result[field].strip()
               for field in required_fields if field not in {"claim_generation"}):
        raise SpecificationVerificationError("task_result identity/status fields must be non-empty strings")
    generation = task_result["claim_generation"]
    if isinstance(generation, bool) or not isinstance(generation, int) or generation < 1:
        raise SpecificationVerificationError("task_result claim_generation must be a positive integer")
    if task_result["route"] not in {"A", "B", "C"}:
        raise SpecificationVerificationError("task_result route is invalid")
    if task_result["terminal_status"] not in {"SUCCEEDED", "FAILED", "CANCELLED"}:
        raise SpecificationVerificationError("task_result terminal_status is invalid")
    if task_result["result"] not in {"PASS", "FAIL", "BLOCKED"}:
        raise SpecificationVerificationError("task_result result is invalid")
    if task_result["result"] in {"PASS", "FAIL"} and task_result["terminal_status"] != "SUCCEEDED":
        raise SpecificationVerificationError("PASS/FAIL require a completed verification run")

    # Load the CAYU adapter only after validating the package-level contract.
    from cayu.artifacts import ArtifactScope

    evidence_digest = hashlib.sha256(evidence_content).hexdigest()
    identity = f"{task_result['task_id']}:{task_result['test_case_id']}".encode()
    artifact_id = "art_" + hashlib.sha256(identity).hexdigest()[:32]
    metadata_payload = {
        field: task_result[field] for field in required_fields
    }
    if task_result.get("section_id"):
        metadata_payload["section_id"] = _required(task_result["section_id"], "section_id")
    traceparent = task_result.get("traceparent")
    if traceparent is not None:
        match = _TRACEPARENT.fullmatch(traceparent) if isinstance(traceparent, str) else None
        if match is None or match.group(1) == "0" * 32 or match.group(2) == "0" * 16:
            raise SpecificationVerificationError("task_result traceparent is invalid")
        metadata_payload["traceparent"] = traceparent
    metadata_payload["evidence_digest_sha256"] = evidence_digest
    stored = await artifact_store.put_bytes(
        evidence_content,
        artifact_id=artifact_id,
        filename=f"{task_result['test_case_id']}.evidence",
        content_type=content_type,
        scope=ArtifactScope.ENVIRONMENT,
        environment_name=environment,
        agent_name="scc-specification-verification",
        metadata={
            "contract": "scc.specification.verification-readback.v1",
            **metadata_payload,
        },
    )
    if stored.id != artifact_id or stored.size_bytes != len(evidence_content):
        raise SpecificationVerificationError("ArtifactStore returned inconsistent evidence metadata")

    readback = await artifact_store.read_bytes(artifact_id, max_bytes=len(evidence_content) + 1)
    if readback.truncated or readback.content != evidence_content:
        raise SpecificationVerificationError("ArtifactStore evidence readback differs from published bytes")
    if hashlib.sha256(readback.content).hexdigest() != evidence_digest:
        raise SpecificationVerificationError("ArtifactStore evidence readback digest mismatch")
    if readback.metadata.id != artifact_id:
        raise SpecificationVerificationError("ArtifactStore evidence readback identity mismatch")
    stored_metadata = readback.metadata.metadata
    for field, expected_value in metadata_payload.items():
        if stored_metadata.get(field) != expected_value:
            raise SpecificationVerificationError(
                f"ArtifactStore evidence metadata {field} mismatch"
            )
    return {
        "contract": "scc.specification.verification-readback.v1",
        "artifact_store_id": artifact_store.id,
        "artifact_id": artifact_id,
        "content": readback.content,
        "metadata": dict(stored_metadata),
    }
