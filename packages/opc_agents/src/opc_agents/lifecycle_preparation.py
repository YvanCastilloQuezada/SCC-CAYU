"""Digest-bound adapter from the canonical SCC lifecycle context to OPC preparation.

This adapter is preparation-only. It does not persist a dossier, authorize, dispatch,
enqueue CAYU work, or advance the lifecycle. SCC remains the authority boundary.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
import json
import re
from typing import Any
from collections.abc import Mapping, Iterable, Callable

from .agent_director import ContextOverlay, ProjectContext
from .agent_lifecycle import AgentIntake
from .prompt_validation import PromptManifestValidator
from .agent_preparation import (
    AgentPreparationError,
    GovernedAgentPreparation,
    PreparedAgentWork,
)


class LifecyclePreparationError(ValueError):
    """Raised when SCC lifecycle context cannot be bound to OPC preparation."""


MAX_LIFECYCLE_CONTEXT_BYTES = 65536


@dataclass(frozen=True)
class LifecyclePreparationEvidence:
    schema_version: int
    preparation_id: str
    principal_id: str
    request_id: str
    stage_id: str
    project_id: str
    objective_id: str
    plan_id: str
    plan_revision: int
    task_id: str
    context_digest: str
    need_assessment_digest: str
    selected_agents: tuple[str, ...]
    selection_rationale: str
    manifest_ids: tuple[str, ...]
    manifest_digests: tuple[str, ...]
    assignment_context_digests: tuple[str, ...]
    prompt_tests_passed: tuple[bool, ...]
    prompt_validation_policy: Mapping[str, Any] | None
    prompt_validation_evaluator: Mapping[str, str]
    prompt_validation_results: tuple[Mapping[str, Any], ...]
    model_profile_ref: str
    policy_ref: str
    tools_ref: str
    readiness: str
    requires_scc_approval: bool
    evidence_digest: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class LifecyclePreparationResult:
    prepared_work: PreparedAgentWork
    evidence: LifecyclePreparationEvidence


def _canonical_digest(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _required(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise LifecyclePreparationError(f"{field} must be a non-empty string")
    return value.strip()


def _context_payload(context: Any) -> dict[str, Any]:
    if not callable(getattr(context, "to_dict", None)):
        raise LifecyclePreparationError(
            "assembled_context must be an AssembledLifecycleContext with to_dict()"
        )
    value = context.to_dict()
    if not isinstance(value, dict):
        raise LifecyclePreparationError("assembled lifecycle context must serialize to a mapping")
    return value


@dataclass(frozen=True)
class LifecyclePreparationInputs:
    """Trusted OPC domain inputs resolved by the server composition root."""

    intake: AgentIntake
    project_context: ProjectContext
    overlays: Mapping[str, ContextOverlay]
    model_profile_ref: str
    policy_ref: str
    tools_ref: str
    requested_agents: tuple[str, ...] = ()
    approved_prompt_policy: Mapping[str, Any] | None = None
    project_definitions: tuple[Any, ...] = ()


def build_lifecycle_preparation_adapter(
    input_provider: Callable[[Any], LifecyclePreparationInputs],
    *,
    preparation: GovernedAgentPreparation | None = None,
) -> Callable[[Any], LifecyclePreparationResult]:
    """Build the server-side callback consumed by SCC's authenticated API.

    The provider is trusted deployment code. It must resolve classification,
    overlays, model profile, policy and tool references from authoritative
    repositories/configuration; it must not copy these fields from HTTP input
    or ask a model to invent them.
    """
    if not callable(input_provider):
        raise TypeError("input_provider must be callable")

    def adapter(assembled_context: Any) -> LifecyclePreparationResult:
        inputs = input_provider(assembled_context)
        if not isinstance(inputs, LifecyclePreparationInputs):
            raise LifecyclePreparationError(
                "trusted input provider must return LifecyclePreparationInputs"
            )
        return prepare_lifecycle_work(
            assembled_context=assembled_context,
            intake=inputs.intake,
            project_context=inputs.project_context,
            overlays=inputs.overlays,
            model_profile_ref=inputs.model_profile_ref,
            policy_ref=inputs.policy_ref,
            tools_ref=inputs.tools_ref,
            requested_agents=inputs.requested_agents,
            approved_prompt_policy=inputs.approved_prompt_policy,
            require_approved_prompt_policy=True,
            project_definitions=inputs.project_definitions,
            preparation=preparation,
        )

    return adapter


def prepare_lifecycle_work(
    *,
    assembled_context: Any,
    intake: AgentIntake,
    project_context: ProjectContext,
    overlays: Mapping[str, ContextOverlay],
    model_profile_ref: str,
    policy_ref: str,
    tools_ref: str,
    requested_agents: Iterable[str] = (),
    project_definitions=(),
    approved_prompt_policy: Mapping[str, Any] | None = None,
    require_approved_prompt_policy: bool = False,
    preparation: GovernedAgentPreparation | None = None,
) -> LifecyclePreparationResult:
    """Bind one trusted SCC context to existing OPC selection and prompt compilation.

    The ProjectContext supplies OPC's domain-specific classification fields. Its
    project/request identity must match the assembled SCC context. All SCC context
    records are additionally embedded as explicitly untrusted evidence in the same
    ProjectContext object consumed by both AgentDirector selection and compilation.
    """
    payload = _context_payload(assembled_context)
    claimed_digest = _required(payload.get("context_digest"), "context_digest")
    if not re.fullmatch(r"[0-9a-f]{64}", claimed_digest):
        raise LifecyclePreparationError("context_digest must be a lowercase SHA-256 digest")

    digest_payload = dict(payload)
    digest_payload.pop("context_digest", None)
    actual_digest = _canonical_digest(digest_payload)
    if actual_digest != claimed_digest:
        raise LifecyclePreparationError("assembled lifecycle context digest mismatch")

    principal_id = _required(payload.get("principal_id"), "principal_id")
    request_id = _required(payload.get("request_id"), "request_id")
    stage_id = _required(payload.get("stage_id"), "stage_id")
    if stage_id != "PREPARACION_ENCARGO":
        raise LifecyclePreparationError("agent preparation is permitted only at PREPARACION_ENCARGO")
    project = payload.get("project")
    objective = payload.get("objective")
    plan = payload.get("plan_revision")
    task = payload.get("current_task")
    if not all(isinstance(item, dict) for item in (project, objective, plan, task)):
        raise LifecyclePreparationError("project, objective, plan_revision and current_task are required mappings")

    project_id = _required(project.get("project_id"), "project.project_id")
    objective_id = _required(objective.get("objective_id"), "objective.objective_id")
    plan_id = _required(plan.get("plan_id"), "plan_revision.plan_id")
    task_id = _required(task.get("task_id"), "current_task.task_id")
    if objective.get("project_id") != project_id or plan.get("project_id") != project_id:
        raise LifecyclePreparationError("project, objective and plan revision scope mismatch")
    if plan.get("objective_id") != objective_id:
        raise LifecyclePreparationError("plan revision does not belong to the assembled objective")
    if plan.get("status") != "PUBLISHED":
        raise LifecyclePreparationError("only a PUBLISHED plan revision can be prepared")
    if task.get("project_id") != project_id:
        raise LifecyclePreparationError("current task belongs to another project")
    plan_task_ids = {
        item.get("task_id") for item in payload.get("plan_tasks", ())
        if isinstance(item, dict)
    }
    if task_id not in plan_task_ids:
        raise LifecyclePreparationError("current task is not part of the exact published plan revision")

    if not isinstance(intake, AgentIntake) or not isinstance(project_context, ProjectContext):
        raise TypeError("intake and project_context must use the existing OPC typed contracts")
    if intake.project_id != project_id or project_context.project_id != project_id:
        raise LifecyclePreparationError("OPC intake/context project_id differs from SCC context")
    if intake.intake_id != request_id or project_context.request_id != request_id:
        raise LifecyclePreparationError("OPC intake/context request_id differs from SCC request_id")

    # Include the complete canonical SCC context, including provenance-bearing memory
    # and scoped Copilot history. It is labelled untrusted data in the prompt layer.
    lifecycle_context_json = json.dumps(
        {key: value for key, value in payload.items() if key != "context_digest"},
        ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False,
    )
    if len(lifecycle_context_json.encode("utf-8")) > MAX_LIFECYCLE_CONTEXT_BYTES:
        raise LifecyclePreparationError(
            "assembled lifecycle context exceeds the 64 KiB prompt-evidence limit; "
            "reduce the selected memory/history window and assemble a new digest"
        )
    evidence_segments = ("SCC_LIFECYCLE_CONTEXT_JSON=" + lifecycle_context_json,)
    source_marker = f"scc:lifecycle-context-sha256:{claimed_digest}"
    bound_context = replace(
        project_context,
        lifecycle_context=evidence_segments,
        lifecycle_context_digest=claimed_digest,
        authoritative_sources=tuple(dict.fromkeys(
            (*project_context.authoritative_sources, source_marker)
        )),
    )

    task_title = _required(task.get("title"), "current_task.title")
    task_description = task.get("description")
    if not isinstance(task_description, str):
        raise LifecyclePreparationError("current_task.description must be a string")
    canonical_task_description = task_title + (": " + task_description if task_description.strip() else "")

    runner = preparation or GovernedAgentPreparation()
    try:
        prepared = runner.prepare(
            intake=intake,
            context=bound_context,
            task_description=canonical_task_description,
            overlays=overlays,
            model_profile_ref=_required(model_profile_ref, "model_profile_ref"),
            policy_ref=_required(policy_ref, "policy_ref"),
            tools_ref=_required(tools_ref, "tools_ref"),
            requested_agents=requested_agents,
            project_definitions=project_definitions,
            approved_prompt_policy=approved_prompt_policy,
            prompt_validator=PromptManifestValidator(),
            require_approved_prompt_policy=require_approved_prompt_policy,
        )
    except AgentPreparationError as exc:
        raise LifecyclePreparationError(str(exc)) from exc

    bound_context_digest = _canonical_digest(asdict(bound_context))
    if any(item.context_digest_sha256 != bound_context_digest for item in prepared.assignments):
        raise LifecyclePreparationError("Agent Director assignment does not bind the exact lifecycle-enriched context")
    if any(claimed_digest not in item.layers.get("project_context", "") for item in prepared.manifests):
        raise LifecyclePreparationError("prompt manifest does not contain the authoritative SCC context digest")
    if prepared.readiness == "PREPARED_PENDING_SCC_APPROVAL":
        if not prepared.manifests or len(prepared.manifests) != len(prepared.assignments):
            raise LifecyclePreparationError("prepared assignments and prompt manifests are incomplete")
        if not all(item.passed for item in prepared.prompt_tests):
            raise LifecyclePreparationError("structural prompt validation did not pass")
        if require_approved_prompt_policy:
            if approved_prompt_policy is None or len(prepared.prompt_validation_results) != len(prepared.manifests):
                raise LifecyclePreparationError("every manifest requires an SCC-approved prompt policy evaluation")
            if not all(item.passed for item in prepared.prompt_validation_results):
                raise LifecyclePreparationError("SCC prompt validation policy did not pass for every manifest")

    evidence_payload = {
        "schema_version": 1,
        "principal_id": principal_id,
        "request_id": request_id,
        "stage_id": stage_id,
        "project_id": project_id,
        "objective_id": objective_id,
        "plan_id": plan_id,
        "plan_revision": plan.get("revision"),
        "task_id": task_id,
        "context_digest": claimed_digest,
        "need_assessment_digest": prepared.need_assessment.assessment_digest,
        "selected_agents": tuple(prepared.director_decision.selected_agents),
        "selection_rationale": prepared.director_decision.rationale,
        "manifest_ids": tuple(item.manifest_id for item in prepared.manifests),
        "manifest_digests": tuple(item.digest_sha256 for item in prepared.manifests),
        "assignment_context_digests": tuple(item.context_digest_sha256 for item in prepared.assignments),
        "prompt_tests_passed": tuple(item.passed for item in prepared.prompt_tests),
        "prompt_validation_policy": None if approved_prompt_policy is None else {
            "resource_id": approved_prompt_policy.get("resource_id"),
            "revision": approved_prompt_policy.get("revision"),
            "content_digest": approved_prompt_policy.get("content_digest"),
            "approval_decision_id": approved_prompt_policy.get("approval", {}).get("decision_id"),
        },
        "prompt_validation_evaluator": {
            "evaluator_id": PromptManifestValidator.evaluator_id,
            "evaluator_version": PromptManifestValidator.evaluator_version,
        },
        "prompt_validation_results": tuple(
            {"manifest_id": item.manifest_id, "manifest_digest": item.manifest_digest,
             "result_digest": item.result_digest, "passed": item.passed}
            for item in prepared.prompt_validation_results
        ),
        "model_profile_ref": model_profile_ref,
        "policy_ref": policy_ref,
        "tools_ref": tools_ref,
        "readiness": prepared.readiness,
        "requires_scc_approval": True,
    }
    # Identity covers the complete prepared output, not only the source context.
    # A changed selector result, manifest or policy therefore creates a new record.
    preparation_id = "prep-" + _canonical_digest(evidence_payload)[:24]
    evidence_payload["preparation_id"] = preparation_id
    evidence = LifecyclePreparationEvidence(
        **evidence_payload,
        evidence_digest=_canonical_digest(evidence_payload),
    )
    return LifecyclePreparationResult(prepared_work=prepared, evidence=evidence)
