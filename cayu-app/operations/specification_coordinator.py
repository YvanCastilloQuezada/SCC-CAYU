"""Coordinate a complete Agent Director specification plan through native CAYU.

This module reuses the existing TaskStore, specialist task/worker contracts,
bundle assembler and environment ArtifactStore. It does not approve, freeze,
authorize or dispatch a specification.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import time
from collections.abc import Mapping
from dataclasses import asdict
from typing import Any

from cayu.artifacts import ArtifactScope

from opc_agents.specification_analysis import SpecificationBaseline
from opc_agents.specification_contribution import (
    SpecificationContribution,
    SpecificationRequirement,
    assemble_specification_bundle,
)
from opc_agents.specification_prompt_plan import SpecificationPromptPlan
from opc_agents.specification_test_cases import derive_specification_test_cases
from opc_agents.specification_analysis import analyze_specification_bundle
from opc_agents.design_package_bridge import build_requirements_artifact_payload

from operations.specification_tasks import create_specification_contribution_task


class SpecificationCoordinationError(RuntimeError):
    """The complete Director plan could not be assembled and durably published."""


# Backwards-compatible alias retained for existing coordinator callers/tests.
SpecificationCoordinatorError = SpecificationCoordinationError


def _status(task: Any) -> str:
    value = getattr(task, "status", None)
    return str(getattr(value, "value", value)).lower()


def _typed_contribution(raw: Any) -> SpecificationContribution:
    if not isinstance(raw, Mapping):
        raise SpecificationCoordinationError("task result contribution must be an object")
    try:
        requirements = tuple(
            SpecificationRequirement(**dict(item))
            for item in raw["requirements"]
        )
        return SpecificationContribution(
            contract=raw["contract"],
            project_id=raw["project_id"],
            request_id=raw["request_id"],
            route=raw["route"],
            contributor_agent_id=raw["contributor_agent_id"],
            contribution_id=raw["contribution_id"],
            scope=raw["scope"],
            requirements=requirements,
            evidence_refs=tuple(raw["evidence_refs"]),
            dependencies=tuple(raw.get("dependencies", ())),
            workstream_id=raw.get("workstream_id", ""),
            workstream_kind=raw.get("workstream_kind", ""),
            existing_asset_id=raw.get("existing_asset_id", ""),
            assumptions=tuple(raw.get("assumptions", ())),
            unknowns=tuple(raw.get("unknowns", ())),
            version=raw.get("version", "1.0.0"),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise SpecificationCoordinationError(
            f"stored specialist contribution violates its contract: {exc}"
        ) from exc



def _normalize_task_traceability(
    bundle: Any,
    verification_cases: list[Any],
    task_traceability: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    """Validate exact task→contribution→requirement→planned-case coverage.

    This records planning only. Runtime execution evidence is accepted through
    the separate verification-link contract after a real runner and artifact
    readback have supplied their authoritative identities.
    """
    contributions_by_digest = {
        item.digest_sha256: item for item in bundle.contributions
    }
    if len(contributions_by_digest) != len(bundle.contributions):
        raise SpecificationCoordinationError("specialist contribution digests must be unique")
    cases_by_requirement: dict[tuple[str, str], list[str]] = {}
    for case in verification_cases:
        key = (case.contribution_digest_sha256, case.requirement_id)
        cases_by_requirement.setdefault(key, []).append(case.test_case_id)

    normalized: list[dict[str, Any]] = []
    seen_task_ids: set[str] = set()
    seen_contribution_digests: set[str] = set()
    for link in task_traceability or []:
        if not isinstance(link, dict):
            raise SpecificationCoordinationError("task traceability entry must be an object")
        task_id = link.get("task_id")
        contribution_digest = link.get("contribution_digest_sha256")
        contribution = contributions_by_digest.get(contribution_digest)
        requirement_ids = link.get("requirement_ids")
        if (
            not isinstance(task_id, str) or not task_id.strip()
            or task_id in seen_task_ids
            or contribution is None
            or contribution_digest in seen_contribution_digests
            or link.get("contribution_id") != contribution.contribution_id
            or not isinstance(requirement_ids, list)
            or not all(isinstance(item, str) and item.strip() for item in requirement_ids)
        ):
            raise SpecificationCoordinationError(
                "task traceability identity is invalid, duplicated or detached from its contribution"
            )
        expected_requirement_ids = {item.requirement_id for item in contribution.requirements}
        supplied_requirement_ids = set(requirement_ids)
        if (
            len(supplied_requirement_ids) != len(requirement_ids)
            or supplied_requirement_ids != expected_requirement_ids
        ):
            raise SpecificationCoordinationError(
                f"task {task_id} requirement traceability does not exactly cover its contribution"
            )
        executor_id = link.get("executor_id")
        claim_generation = link.get("claim_generation")
        if (
            not isinstance(executor_id, str) or not executor_id.strip()
            or isinstance(claim_generation, bool)
            or not isinstance(claim_generation, int) or claim_generation < 1
        ):
            raise SpecificationCoordinationError(
                f"task {task_id} traceability executor identity or claim generation is invalid"
            )
        for field in ("section_id", "agent_id", "manifest_id", "manifest_digest_sha256"):
            value = link.get(field)
            if not isinstance(value, str) or not value.strip():
                raise SpecificationCoordinationError(
                    f"task {task_id} traceability {field} must be non-empty"
                )
        planned_case_ids = sorted(
            case_id
            for requirement_id in sorted(supplied_requirement_ids)
            for case_id in cases_by_requirement.get((contribution_digest, requirement_id), [])
        )
        if not planned_case_ids:
            raise SpecificationCoordinationError(
                f"task {task_id} has no requirement-to-verification-case traceability"
            )
        seen_task_ids.add(task_id)
        seen_contribution_digests.add(contribution_digest)
        normalized.append({
            "task_id": task_id,
            "executor_id": executor_id,
            "claim_generation": claim_generation,
            "section_id": link["section_id"],
            "agent_id": link["agent_id"],
            "manifest_id": link["manifest_id"],
            "manifest_digest_sha256": link["manifest_digest_sha256"],
            "contribution_id": contribution.contribution_id,
            "contribution_digest_sha256": contribution_digest,
            "requirement_ids": sorted(supplied_requirement_ids),
            "planned_verification_case_ids": planned_case_ids,
            "verification_execution_status": "NOT_EXECUTED",
            "scc_review_status": "PENDING_SCC_REVIEW",
        })
    if task_traceability is not None and len(normalized) != len(bundle.contributions):
        raise SpecificationCoordinationError(
            "task traceability does not cover every specialist contribution exactly once"
        )
    return normalized

def _bundle_payload(
    bundle: Any,
    plan: SpecificationPromptPlan,
    *,
    task_traceability: list[dict[str, Any]] | None = None,
    baseline: SpecificationBaseline | None = None,
    change_intent: str | None = None,
) -> dict[str, Any]:
    analysis = analyze_specification_bundle(
        bundle, baseline=baseline, change_intent=change_intent,
    )
    if analysis.status == "BLOCKED":
        raise SpecificationCoordinationError(
            "specification consistency analysis blocked convergence"
        )
    typed_verification_cases = []
    for contribution in bundle.contributions:
        typed_verification_cases.extend(
            derive_specification_test_cases(
                contribution.requirements,
                project_id=contribution.project_id,
                request_id=contribution.request_id,
                route=contribution.route,
                contribution_digest_sha256=contribution.digest_sha256,
            )
        )
    verification_cases = [asdict(case) for case in typed_verification_cases]
    normalized_traceability = _normalize_task_traceability(
        bundle, typed_verification_cases, task_traceability,
    )

    design_artifact = build_requirements_artifact_payload(
        bundle, analysis, tuple(typed_verification_cases)
    )
    design_artifact_request = design_artifact.api_body(bundle.project_id)
    return {
        "contract": "scc.specification.bundle.v1",
        "project_id": bundle.project_id,
        "request_id": bundle.request_id,
        "route": bundle.route,
        "plan_digest_sha256": plan.digest_sha256,
        "catalog_version": plan.catalog_version,
        "contributions": [
            item.canonical_payload() for item in bundle.contributions
        ],
        "requirement_ids": list(bundle.requirement_ids),
        "verification_plan_contract": "scc.specification.verification-plan.v1",
        "verification_cases": verification_cases,
        "verification_case_count": len(verification_cases),
        "planned_verification_case_ids": sorted(case["test_case_id"] for case in verification_cases),
        "verification_execution_status": "NOT_EXECUTED",
        "scc_review_status": "PENDING_SCC_REVIEW",
        "task_traceability_contract": "scc.specification.task-traceability.v1",
        "task_traceability": normalized_traceability,
        "task_traceability_count": len(normalized_traceability),
        "scc_design_artifact_request": design_artifact_request,
        "consistency_analysis": asdict(analysis),
        "consistency_status": analysis.status,
        "impact_analysis_status": analysis.impact_status,
        "impact_analysis_findings": [asdict(item) for item in analysis.impact_findings],
        "impact_items": list(analysis.impact_items),
        "compatibility_findings": list(analysis.compatibility_findings),
        "regression_cases": list(analysis.regression_cases),
        "baseline_ref": analysis.baseline_ref,
        "baseline_digest_sha256": analysis.baseline_digest_sha256,
        "change_intent": analysis.change_intent,
        "consistency_digest_sha256": analysis.digest_sha256,
        "bundle_digest_sha256": bundle.digest_sha256,
        "governance_status": "PENDING_SCC_REVIEW",
        "approval_granted": False,
        "snapshot_created": False,
        "execution_authorized": False,
    }


async def execute_specification_plan(
    app: Any,
    plan: SpecificationPromptPlan,
    *,
    environment_name: str = "local",
    timeout_seconds: float = 3600.0,
    poll_interval_seconds: float = 0.25,
    scc_design_client: Any | None = None,
    baseline: SpecificationBaseline | None = None,
    change_intent: str | None = None,
) -> dict[str, Any]:
    """Enqueue every Director assignment, collect exact results and publish one bundle.

    A native CAYU specification worker must be running separately (normally through
    the configured CAYU supervisor). This coordinator never runs a second worker.
    """
    if app.task_store is None:
        raise SpecificationCoordinationError("CAYU TaskStore is unavailable")
    if not isinstance(plan, SpecificationPromptPlan) or not plan.entries:
        raise SpecificationCoordinationError("a non-empty Director specification plan is required")
    if timeout_seconds <= 0 or poll_interval_seconds <= 0:
        raise ValueError("timeout and poll interval must be positive")

    expected_ids: set[str] = set()
    entries_by_task: dict[str, Any] = {}
    for entry in plan.entries:
        assignment = asdict(entry.assignment)
        task_id = assignment.get("task_id")
        if not isinstance(task_id, str) or not task_id.strip():
            raise SpecificationCoordinationError("Director assignment has no task_id")
        if task_id in expected_ids:
            raise SpecificationCoordinationError("Director plan contains duplicate task IDs")
        if entry.route != plan.route:
            raise SpecificationCoordinationError("Director entry route does not match plan")
        expected_ids.add(task_id)
        entries_by_task[task_id] = entry
        await create_specification_contribution_task(
            app,
            route=entry.route,
            section_id=entry.section_id,
            agent_id=entry.agent_id,
            prompt_manifest=asdict(entry.manifest),
            assignment=assignment,
        )

    deadline = time.monotonic() + timeout_seconds
    completed: dict[str, Any] = {}
    while len(completed) != len(expected_ids):
        for task_id in sorted(expected_ids - completed.keys()):
            task = await app.task_store.load_task(task_id)
            if task is None:
                raise SpecificationCoordinationError(
                    f"expected specialist task disappeared: {task_id}"
                )
            status = _status(task)
            if status in {"failed", "cancelled", "canceled", "rejected"}:
                # Preserve the durable task failure reason at the coordinator
                # boundary. Do not dump task input, prompts or model output.
                failure_detail = (
                    getattr(task, "error", None)
                    or getattr(task, "failure_reason", None)
                    or getattr(task, "last_error", None)
                )
                if isinstance(failure_detail, Mapping):
                    failure_detail = failure_detail.get("message") or failure_detail.get("error")
                if not isinstance(failure_detail, str) or not failure_detail.strip():
                    failure_detail = "no durable failure detail exposed by TaskStore"
                raise SpecificationCoordinationError(
                    f"specialist task {task_id} ended with status {status}: {failure_detail[:500]}"
                )
            if status in {"completed", "succeeded", "success"}:
                completed[task_id] = task
        if len(completed) == len(expected_ids):
            break
        if time.monotonic() >= deadline:
            missing = sorted(expected_ids - completed.keys())
            raise SpecificationCoordinationError(
                "timed out waiting for specialist assignments: " + ", ".join(missing)
            )
        await asyncio.sleep(poll_interval_seconds)

    contributions: list[SpecificationContribution] = []
    task_traceability: list[dict[str, Any]] = []
    for task_id in sorted(expected_ids):
        task = completed[task_id]
        result = getattr(task, "result", None)
        entry = entries_by_task[task_id]
        if not isinstance(result, Mapping):
            raise SpecificationCoordinationError(f"completed task {task_id} has no result object")
        expected = {
            "contract": "scc.specification.execution-result.v1",
            "project_id": plan.project_id,
            "request_id": plan.request_id,
            "route": plan.route,
            "section_id": entry.section_id,
            "agent_id": entry.agent_id,
            "assignment_task_id": task_id,
            "manifest_id": entry.manifest.manifest_id,
            "manifest_digest_sha256": entry.manifest.digest_sha256,
        }
        for key, value in expected.items():
            if result.get(key) != value:
                raise SpecificationCoordinationError(
                    f"task {task_id} result {key} does not match the immutable Director plan"
                )
        contribution = _typed_contribution(result.get("contribution"))
        if (
            contribution.project_id != plan.project_id
            or contribution.request_id != plan.request_id
            or contribution.route != plan.route
            or contribution.contributor_agent_id != entry.agent_id
        ):
            raise SpecificationCoordinationError(
                f"task {task_id} contribution identity differs from its Director assignment"
            )
        executor_id = result.get("executor_id")
        claim_generation = result.get("claim_generation")
        if (
            not isinstance(executor_id, str) or not executor_id.strip()
            or isinstance(claim_generation, bool)
            or not isinstance(claim_generation, int) or claim_generation < 1
        ):
            raise SpecificationCoordinationError(
                f"task {task_id} result lacks a valid CAYU executor identity and claim generation"
            )
        contributions.append(contribution)
        task_traceability.append({
            "task_id": task_id,
            "executor_id": executor_id,
            "claim_generation": claim_generation,
            "section_id": entry.section_id,
            "agent_id": entry.agent_id,
            "manifest_id": entry.manifest.manifest_id,
            "manifest_digest_sha256": entry.manifest.digest_sha256,
            "contribution_id": contribution.contribution_id,
            "contribution_digest_sha256": contribution.digest_sha256,
            "requirement_ids": [item.requirement_id for item in contribution.requirements],
        })

    try:
        bundle = assemble_specification_bundle(contributions)
    except Exception as exc:
        raise SpecificationCoordinationError(f"specialist bundle validation failed: {exc}") from exc

    payload = _bundle_payload(
        bundle, plan, task_traceability=task_traceability,
        baseline=baseline, change_intent=change_intent,
    )
    content = json.dumps(
        payload, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    content_digest = hashlib.sha256(content).hexdigest()
    identity = (
        f"{plan.project_id}:{plan.request_id}:{plan.route}:{plan.digest_sha256}"
    ).encode("utf-8")
    artifact_id = "art_" + hashlib.sha256(identity).hexdigest()[:32]

    try:
        environment = app.get_environment(environment_name).environment
        artifact_store = environment.artifact_store
    except Exception as exc:
        raise SpecificationCoordinationError(
            f"CAYU environment {environment_name!r} has no accessible ArtifactStore"
        ) from exc
    if artifact_store is None:
        raise SpecificationCoordinationError(
            f"CAYU environment {environment_name!r} has no ArtifactStore"
        )

    try:
        metadata = await artifact_store.put_bytes(
            content,
            artifact_id=artifact_id,
            filename="specification-bundle.json",
            content_type="application/json",
            scope=ArtifactScope.ENVIRONMENT,
            environment_name=environment_name,
            agent_name="scc-specification-coordinator",
            metadata={
                "contract": payload["contract"],
                "project_id": plan.project_id,
                "request_id": plan.request_id,
                "route": plan.route,
                "plan_digest_sha256": plan.digest_sha256,
                "bundle_digest_sha256": bundle.digest_sha256,
                "content_digest_sha256": content_digest,
                "governance_status": "PENDING_SCC_REVIEW",
            },
        )
        if metadata.id != artifact_id or metadata.size_bytes != len(content):
            raise SpecificationCoordinationError("ArtifactStore returned inconsistent bundle metadata")
        readback = await artifact_store.read_bytes(artifact_id, max_bytes=len(content) + 1)
        if readback.truncated or readback.content != content:
            raise SpecificationCoordinationError("specification bundle readback bytes differ")
        if hashlib.sha256(readback.content).hexdigest() != content_digest:
            raise SpecificationCoordinationError("specification bundle readback digest differs")
        stored_metadata = readback.metadata.metadata
        if (
            readback.metadata.id != artifact_id
            or stored_metadata.get("plan_digest_sha256") != plan.digest_sha256
            or stored_metadata.get("bundle_digest_sha256") != bundle.digest_sha256
            or stored_metadata.get("content_digest_sha256") != content_digest
        ):
            raise SpecificationCoordinationError("specification bundle readback identity metadata differs")
    except SpecificationCoordinationError:
        raise
    except Exception as exc:
        raise SpecificationCoordinationError(
            f"durable specification bundle publication/readback failed: {exc}"
        ) from exc

    design_artifact_id = None
    if scc_design_client is not None:
        submit_design_artifact = getattr(
            scc_design_client, "record_design_artifact", None
        )
        if not callable(submit_design_artifact):
            raise SpecificationCoordinationError(
                "SCC design client does not implement record_design_artifact"
            )
        try:
            response = await submit_design_artifact(
                payload["scc_design_artifact_request"]
            )
        except Exception as exc:
            raise SpecificationCoordinationError(
                f"SCC Design Package publication failed: {type(exc).__name__}"
            ) from exc
        if not isinstance(response, Mapping):
            raise SpecificationCoordinationError(
                "SCC Design Package response must be an object"
            )
        design_artifact_id = response.get("artifact_id")
        if not isinstance(design_artifact_id, str) or not design_artifact_id.strip():
            raise SpecificationCoordinationError(
                "SCC Design Package response omitted artifact_id"
            )

    return {
        "contract": "scc.specification.publication-receipt.v1",
        "project_id": plan.project_id,
        "request_id": plan.request_id,
        "route": plan.route,
        "plan_digest_sha256": plan.digest_sha256,
        "bundle_digest_sha256": bundle.digest_sha256,
        "artifact_id": artifact_id,
        "artifact_store_id": artifact_store.id,
        "scc_design_artifact_id": design_artifact_id,
        "scc_design_artifact_content_digest_sha256": hashlib.sha256(json.dumps(
            payload["scc_design_artifact_request"]["content"],
            ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")).hexdigest(),
        "scc_design_artifact_evidence_refs": sorted(set(
            payload["scc_design_artifact_request"]["evidence_refs"]
        )),
        "scc_design_artifact_persisted": design_artifact_id is not None,
        "content_digest_sha256": content_digest,
        "contribution_count": len(contributions),
        "requirement_count": len(bundle.requirement_ids),
        "verification_case_count": len(payload["verification_cases"]),
        "task_traceability_contract": payload["task_traceability_contract"],
        "task_traceability_count": payload["task_traceability_count"],
        "task_traceability_digest_sha256": hashlib.sha256(json.dumps(
            payload["task_traceability"], ensure_ascii=False,
            sort_keys=True, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")).hexdigest(),
        "verification_plan_contract": payload["verification_plan_contract"],
        "consistency_status": payload["consistency_status"],
        "consistency_digest_sha256": payload["consistency_digest_sha256"],
        "impact_analysis_status": payload["impact_analysis_status"],
        "impact_analysis_findings": payload["impact_analysis_findings"],
        "baseline_digest_sha256": payload["baseline_digest_sha256"],
        "readback_verified": True,
        "governance_status": "PENDING_SCC_REVIEW",
        "approval_granted": False,
        "snapshot_created": False,
        "execution_authorized": False,
    }
