"""SCC-owned validation for immutable specification verification execution receipts."""
from __future__ import annotations
from collections.abc import Mapping
import hashlib
import json
import re
from typing import Any

RECEIPT_CONTRACT = "scc.specification.verification-execution-receipt.v1"
PLAN_CONTRACT = "scc.specification.verification-plan.v1"
LINK_CONTRACT = "scc.specification.verification-link.v1"
_SHA = re.compile(r"[0-9a-f]{64}")
_REQ = re.compile(r"[A-Z][A-Z0-9]*-[0-9]{3,}")
_CASE_REQUIRED_FIELDS = {"test_case_id","project_id","request_id","route","requirement_id","contribution_digest_sha256","acceptance_criterion","verification_method"}
_CASE_OPTIONAL_FIELDS = {"section_id"}
_LINK_REQUIRED_FIELDS = {"contract","verification_id","project_id","request_id","route","requirement_id","contribution_digest_sha256","task_id","test_case_id","runtime_execution_id","executor_id","claim_generation","artifact_store_id","artifact_id","evidence_digest_sha256","execution_identity_verified","terminal_status","artifact_readback_verified","result","verification_link_digest_sha256"}
_LINK_OPTIONAL_FIELDS = {"section_id"}
_RECEIPT_FIELDS = {"contract","project_id","request_id","route","specification_artifact_id","specification_artifact_content_digest_sha256","source_bundle_digest_sha256","specification_plan_digest_sha256","verification_plan_digest_sha256","runner_assignments","planned_case_count","completed_case_count","verification_execution_status","verification_links","covered_requirement_ids","uncovered_requirement_ids","all_cases_passed_with_verified_evidence","scc_review_status","approval_granted","snapshot_created","execution_authorized"}


class SpecificationVerificationReceiptError(ValueError):
    """Receipt is invalid or detached from its persisted specification artifact."""


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SpecificationVerificationReceiptError(f"{field} must be non-empty")
    return value.strip()


def _section_id(value: Any, field: str) -> str:
    text = _text(value, field)
    if len(text) > 128 or any(ord(char) < 32 for char in text):
        raise SpecificationVerificationReceiptError(f"{field} is invalid")
    return text


def _sha(value: Any, field: str) -> str:
    value = _text(value, field)
    if not _SHA.fullmatch(value):
        raise SpecificationVerificationReceiptError(f"{field} must be lowercase SHA-256")
    return value


def compute_verification_link_digest(link: Mapping[str, Any]) -> str:
    payload = {key: value for key, value in link.items() if key != "verification_link_digest_sha256"}
    if payload.get("section_id") in (None, ""):
        payload.pop("section_id", None)
    return sha256_digest(payload)


def compute_verification_plan_digest(
    *, project_id: str, request_id: str, route: str, specification_artifact_id: str,
    specification_artifact_content_digest_sha256: str, source_bundle_digest_sha256: str,
    specification_plan_digest_sha256: str, planned_cases: list[Mapping[str, Any]],
    runner_assignments: Mapping[str, str],
) -> str:
    if not isinstance(planned_cases, list) or not planned_cases:
        raise SpecificationVerificationReceiptError("planned verification cases must be non-empty")
    artifact_digest = _sha(specification_artifact_content_digest_sha256, "specification_artifact_content_digest_sha256")
    bundle_digest = _sha(source_bundle_digest_sha256, "source_bundle_digest_sha256")
    spec_plan_digest = _sha(specification_plan_digest_sha256, "specification_plan_digest_sha256")
    case_ids = []
    normalized_cases = []
    for case in planned_cases:
        if (
            not isinstance(case, Mapping)
            or not _CASE_REQUIRED_FIELDS.issubset(case)
            or set(case) - _CASE_REQUIRED_FIELDS - _CASE_OPTIONAL_FIELDS
        ):
            raise SpecificationVerificationReceiptError("planned case fields do not match test-case.v1")
        item = {key: case[key] for key in _CASE_REQUIRED_FIELDS}
        section_id = case.get("section_id", "")
        if section_id not in (None, ""):
            item["section_id"] = _section_id(section_id, "case.section_id")
        for field in ("test_case_id","project_id","request_id","route","requirement_id","acceptance_criterion","verification_method"):
            item[field] = _text(item[field], f"case.{field}")
        item["contribution_digest_sha256"] = _sha(item["contribution_digest_sha256"], "case.contribution_digest_sha256")
        if (item["project_id"],item["request_id"],item["route"]) != (project_id,request_id,route):
            raise SpecificationVerificationReceiptError("planned case project/request/route mismatch")
        if not _REQ.fullmatch(item["requirement_id"]):
            raise SpecificationVerificationReceiptError("planned case requirement ID is invalid")
        case_ids.append(item["test_case_id"])
        normalized_cases.append(item)
    if len(case_ids) != len(set(case_ids)):
        raise SpecificationVerificationReceiptError("planned test case IDs must be unique")
    if not isinstance(runner_assignments, Mapping) or set(runner_assignments) != set(case_ids):
        raise SpecificationVerificationReceiptError("runner assignments must cover every planned case exactly once")
    assignments = {}
    for case_id in sorted(case_ids):
        runner_id = _text(runner_assignments[case_id], f"runner_assignments.{case_id}")
        expected = "scc.verification.runner.service-contract." + hashlib.sha256(case_id.encode()).hexdigest()[:32]
        if runner_id != expected:
            raise SpecificationVerificationReceiptError("runner assignment is not the deterministic service-contract runner")
        assignments[case_id] = runner_id
    return sha256_digest({
        "contract": PLAN_CONTRACT,
        "project_id": project_id,
        "request_id": request_id,
        "route": route,
        "specification_artifact_id": specification_artifact_id,
        "specification_artifact_content_digest_sha256": artifact_digest,
        "source_bundle_digest_sha256": bundle_digest,
        "specification_plan_digest_sha256": spec_plan_digest,
        "planned_cases": normalized_cases,
        "runner_assignments": assignments,
    })


def validate_specification_verification_receipt(receipt: Mapping[str, Any], *, artifact: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(receipt, Mapping) or set(receipt) != _RECEIPT_FIELDS:
        raise SpecificationVerificationReceiptError("receipt fields do not match verification-execution-receipt.v1")
    if receipt.get("contract") != RECEIPT_CONTRACT:
        raise SpecificationVerificationReceiptError("receipt contract version is invalid")
    if not isinstance(artifact, Mapping):
        raise SpecificationVerificationReceiptError("source specification artifact is required")
    artifact_id = _text(artifact.get("artifact_id"), "artifact.artifact_id")
    project_id = _text(receipt["project_id"], "project_id")
    request_id = _text(receipt["request_id"], "request_id")
    route = _text(receipt["route"], "route")
    if route not in {"A","B","C"} or artifact.get("artifact_type") != "REQUIREMENTS_SPECIFICATION":
        raise SpecificationVerificationReceiptError("receipt route or source artifact type is invalid")
    if artifact.get("review_status") == "REJECTED":
        raise SpecificationVerificationReceiptError("receipt cannot reference a rejected specification")
    if artifact.get("project_id") != project_id:
        raise SpecificationVerificationReceiptError("receipt project does not match source artifact")
    content = artifact.get("content")
    if not isinstance(content, Mapping) or content.get("contract") != "scc.design-package.requirements-from-opc.v1":
        raise SpecificationVerificationReceiptError("source artifact contract is invalid")
    if (content.get("project_id"),content.get("request_id"),content.get("route")) != (project_id,request_id,route):
        raise SpecificationVerificationReceiptError("receipt request/route does not match source artifact")
    if _text(receipt["specification_artifact_id"],"specification_artifact_id") != artifact_id:
        raise SpecificationVerificationReceiptError("receipt references a different specification artifact")
    artifact_digest = _sha(artifact.get("content_digest_sha256"),"artifact.content_digest_sha256")
    if _sha(receipt["specification_artifact_content_digest_sha256"],"specification_artifact_content_digest_sha256") != artifact_digest:
        raise SpecificationVerificationReceiptError("source artifact content digest mismatch")
    bundle_digest = _sha(content.get("source_bundle_digest_sha256"),"artifact.source_bundle_digest_sha256")
    spec_plan_digest = _sha(content.get("specification_plan_digest_sha256"),"artifact.specification_plan_digest_sha256")
    if _sha(receipt["source_bundle_digest_sha256"],"source_bundle_digest_sha256") != bundle_digest:
        raise SpecificationVerificationReceiptError("source bundle digest mismatch")
    if _sha(receipt["specification_plan_digest_sha256"],"specification_plan_digest_sha256") != spec_plan_digest:
        raise SpecificationVerificationReceiptError("specification plan digest mismatch")
    cases = content.get("planned_verification_cases")
    plan_digest = compute_verification_plan_digest(
        project_id=project_id,request_id=request_id,route=route,specification_artifact_id=artifact_id,
        specification_artifact_content_digest_sha256=artifact_digest,source_bundle_digest_sha256=bundle_digest,
        specification_plan_digest_sha256=spec_plan_digest,planned_cases=cases,
        runner_assignments=receipt["runner_assignments"],
    )
    if _sha(receipt["verification_plan_digest_sha256"],"verification_plan_digest_sha256") != plan_digest:
        raise SpecificationVerificationReceiptError("verification plan digest mismatch")
    case_by_id = {case["test_case_id"]:case for case in cases}
    links = receipt["verification_links"]
    if not isinstance(links,list) or len(links) != len(case_by_id):
        raise SpecificationVerificationReceiptError("verification links must cover every planned case")
    normalized_links = []
    for raw in links:
        if (
            not isinstance(raw, Mapping)
            or not _LINK_REQUIRED_FIELDS.issubset(raw)
            or set(raw) - _LINK_REQUIRED_FIELDS - _LINK_OPTIONAL_FIELDS
            or raw.get("contract") != LINK_CONTRACT
        ):
            raise SpecificationVerificationReceiptError("verification link contract/fields are invalid")
        link = {key: raw[key] for key in _LINK_REQUIRED_FIELDS}
        section_id = raw.get("section_id", "")
        if section_id not in (None, ""):
            link["section_id"] = _section_id(section_id, "link.section_id")
        for field in ("verification_id","project_id","request_id","route","requirement_id","task_id","test_case_id","runtime_execution_id","executor_id","artifact_store_id","artifact_id"):
            link[field] = _text(link[field],f"link.{field}")
        for field in ("contribution_digest_sha256","evidence_digest_sha256","verification_link_digest_sha256"):
            link[field] = _sha(link[field],f"link.{field}")
        if not _REQ.fullmatch(link["requirement_id"]) or link["route"] not in {"A","B","C"}:
            raise SpecificationVerificationReceiptError("verification link requirement or route is invalid")
        if isinstance(link["claim_generation"],bool) or not isinstance(link["claim_generation"],int) or link["claim_generation"] < 1:
            raise SpecificationVerificationReceiptError("claim_generation must be a positive integer")
        if type(link["execution_identity_verified"]) is not bool or type(link["artifact_readback_verified"]) is not bool:
            raise SpecificationVerificationReceiptError("verification evidence flags must be boolean")
        if not link["execution_identity_verified"] or not link["artifact_readback_verified"]:
            raise SpecificationVerificationReceiptError("verification link lacks verified identity/readback")
        if link["terminal_status"] not in {"SUCCEEDED","FAILED","CANCELLED"} or link["result"] not in {"PASS","FAIL","BLOCKED"}:
            raise SpecificationVerificationReceiptError("verification link terminal status/result is invalid")
        if link["result"] == "PASS" and link["terminal_status"] != "SUCCEEDED":
            raise SpecificationVerificationReceiptError("PASS requires a SUCCEEDED task")
        if compute_verification_link_digest(link) != link["verification_link_digest_sha256"]:
            raise SpecificationVerificationReceiptError("verification link digest mismatch")
        case = case_by_id.get(link["test_case_id"])
        if case is None or (
            link["project_id"], link["request_id"], link["route"],
            link["requirement_id"], link["contribution_digest_sha256"],
            link.get("section_id", ""),
        ) != (
            project_id, request_id, route,
            case["requirement_id"], case["contribution_digest_sha256"],
            case.get("section_id", ""),
        ):
            raise SpecificationVerificationReceiptError("verification link is detached from its planned case")
        normalized_links.append(link)
    normalized_links.sort(key=lambda item:item["test_case_id"])
    if [item["test_case_id"] for item in links] != [item["test_case_id"] for item in normalized_links]:
        raise SpecificationVerificationReceiptError("verification links must be sorted by test_case_id")
    if len({item["test_case_id"] for item in normalized_links}) != len(normalized_links) or len({item["task_id"] for item in normalized_links}) != len(normalized_links) or len({item["verification_id"] for item in normalized_links}) != len(normalized_links):
        raise SpecificationVerificationReceiptError("verification case/task/verification IDs must be unique")
    requirements = sorted({case["requirement_id"] for case in cases})
    covered = sorted({item["requirement_id"] for item in normalized_links if item["result"]=="PASS" and item["terminal_status"]=="SUCCEEDED" and item["execution_identity_verified"] and item["artifact_readback_verified"]})
    uncovered = sorted(set(requirements)-set(covered))
    all_passed = all(item["result"]=="PASS" and item["terminal_status"]=="SUCCEEDED" and item["execution_identity_verified"] and item["artifact_readback_verified"] for item in normalized_links)
    expected_status = "SUCCEEDED" if all_passed else "COMPLETED_WITH_FAILURES"
    if receipt["planned_case_count"] != len(cases) or receipt["completed_case_count"] != len(normalized_links):
        raise SpecificationVerificationReceiptError("planned/completed counts do not match")
    if receipt["verification_execution_status"] != expected_status:
        raise SpecificationVerificationReceiptError("verification execution status does not match links")
    if receipt["covered_requirement_ids"] != covered or receipt["uncovered_requirement_ids"] != uncovered:
        raise SpecificationVerificationReceiptError("requirement coverage does not match links")
    if receipt["all_cases_passed_with_verified_evidence"] is not all_passed:
        raise SpecificationVerificationReceiptError("all-cases-passed flag does not match links")
    if receipt["scc_review_status"] != "PENDING_SCC_REVIEW":
        raise SpecificationVerificationReceiptError("receipt cannot change SCC review status")
    if any(receipt[field] is not False for field in ("approval_granted","snapshot_created","execution_authorized")):
        raise SpecificationVerificationReceiptError("verification receipt grants no approval, Snapshot or execution authority")
    return {
        "contract":RECEIPT_CONTRACT,"project_id":project_id,"request_id":request_id,"route":route,
        "specification_artifact_id":artifact_id,"specification_artifact_content_digest_sha256":artifact_digest,
        "source_bundle_digest_sha256":bundle_digest,"specification_plan_digest_sha256":spec_plan_digest,
        "verification_plan_digest_sha256":plan_digest,"runner_assignments":dict(sorted(receipt["runner_assignments"].items())),
        "planned_case_count":len(cases),"completed_case_count":len(normalized_links),
        "verification_execution_status":expected_status,"verification_links":normalized_links,
        "covered_requirement_ids":covered,"uncovered_requirement_ids":uncovered,
        "all_cases_passed_with_verified_evidence":all_passed,"scc_review_status":"PENDING_SCC_REVIEW",
        "approval_granted":False,"snapshot_created":False,"execution_authorized":False,
    }


def compute_receipt_idempotency_key(receipt: Mapping[str, Any]) -> str:
    return sha256_digest({
        "project_id":receipt["project_id"],"request_id":receipt["request_id"],"route":receipt["route"],
        "specification_artifact_id":receipt["specification_artifact_id"],
        "source_bundle_digest_sha256":receipt["source_bundle_digest_sha256"],
        "verification_plan_digest_sha256":receipt["verification_plan_digest_sha256"],
    })


def compute_receipt_digest_sha256(receipt: Mapping[str, Any], *, submitted_by: str) -> str:
    return sha256_digest({"receipt":dict(receipt),"submitted_by":_text(submitted_by,"submitted_by")})
