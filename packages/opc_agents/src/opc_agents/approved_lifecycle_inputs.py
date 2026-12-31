"""Approved D3-D resources -> existing OPC lifecycle input contract.

This provider is deliberately incomplete without trusted SCC intake and source
resolution dependencies. It consumes approved immutable resources; it does not
create revisions, approvals, identities, model profiles, policies or tool grants.
"""
from __future__ import annotations

from datetime import datetime, UTC
from typing import Any
from collections.abc import Callable

from scc_core.approved_governance_resource_resolver import ApprovedGovernanceResourceResolver
from .agent_director import AgentDirector, ContextOverlay, ProjectContext
from .agent_lifecycle import AgentIntake
from .lifecycle_preparation import LifecyclePreparationError, LifecyclePreparationInputs


def _utc(value: str, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise LifecyclePreparationError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise LifecyclePreparationError(f"{field} must include a timezone")
    return parsed.astimezone(UTC)


def build_approved_lifecycle_input_provider(
    *,
    resolver: ApprovedGovernanceResourceResolver,
    profile_resource_id: str,
    bundle_resource_id: str,
    prompt_validation_policy_resource_id: str,
    intake_resolver: Callable[[dict[str, Any]], AgentIntake],
    capability_resolver: Callable[[str, str, str], dict[str, Any] | None],
    director: AgentDirector | None = None,
) -> Callable[[Any], LifecyclePreparationInputs]:
    """Build read-only inputs from exact approved profile/bundle revisions.

    The intake resolver must read an existing trusted SCC/OPC intake record for
    the assembled request. It may not construct intake from HTTP or model output.
    Profile and bundle resource IDs are deployment configuration, not request data.
    """
    if not isinstance(resolver, ApprovedGovernanceResourceResolver):
        raise TypeError("approved governance resource resolver is required")
    for name, value in (
        ("profile_resource_id", profile_resource_id),
        ("bundle_resource_id", bundle_resource_id),
        ("prompt_validation_policy_resource_id", prompt_validation_policy_resource_id),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be configured")
    if not callable(intake_resolver):
        raise TypeError("trusted intake_resolver is required")
    if not callable(capability_resolver):
        raise TypeError("trusted capability_resolver is required for model, policy and tools")
    agent_director = director or AgentDirector()

    def provide(assembled_context: Any) -> LifecyclePreparationInputs:
        to_dict = getattr(assembled_context, "to_dict", None)
        if not callable(to_dict):
            raise LifecyclePreparationError("assembled context must expose to_dict()")
        payload = to_dict()
        if not isinstance(payload, dict):
            raise LifecyclePreparationError("assembled context must serialize to an object")
        project = payload.get("project")
        if not isinstance(project, dict):
            raise LifecyclePreparationError("assembled context has no canonical project")
        project_id = project.get("project_id")
        request_id = payload.get("request_id")
        if not isinstance(project_id, str) or not project_id.strip():
            raise LifecyclePreparationError("canonical project_id is missing")
        if not isinstance(request_id, str) or not request_id.strip():
            raise LifecyclePreparationError("canonical request_id is missing")

        profile = resolver.resolve(
            project_id=project_id,
            resource_type="project_profile_revision",
            resource_id=profile_resource_id,
        )
        bundle = resolver.resolve(
            project_id=project_id,
            resource_type="preparation_bundle_revision",
            resource_id=bundle_resource_id,
        )
        prompt_validation_policy = resolver.resolve(
            project_id=project_id,
            resource_type="prompt_validation_policy_revision",
            resource_id=prompt_validation_policy_resource_id,
        )
        profile_content = profile["content"]
        bundle_content = bundle["content"]

        now = datetime.now(UTC)
        effective_from = _utc(bundle_content["effective_from"], "bundle.effective_from")
        effective_until = bundle_content.get("effective_until")
        if now < effective_from:
            raise LifecyclePreparationError("approved preparation bundle is not effective yet")
        if effective_until is not None and now >= _utc(effective_until, "bundle.effective_until"):
            raise LifecyclePreparationError("approved preparation bundle has expired")

        catalog_version = agent_director.registry.version
        overlays: dict[str, ContextOverlay] = {}
        for item in bundle_content["agents"]:
            if item["catalog_version"] != catalog_version:
                raise LifecyclePreparationError(
                    "approved bundle catalog_version differs from the installed OPC catalog"
                )
            if item["agent_id"] not in agent_director.registry.ids():
                raise LifecyclePreparationError(
                    f"approved bundle agent is absent from installed OPC catalog: {item['agent_id']}"
                )
            overlays[item["agent_id"]] = ContextOverlay(
                agent_id=item["agent_id"],
                priorities=tuple(item["priorities"]),
                mandatory_requirements=tuple(item["mandatory_requirements"]),
                exclusions=tuple(item["exclusions"]),
                deliverables=tuple(item["deliverables"]),
                acceptance_criteria=tuple(item["acceptance_criteria"]),
                source_refs=tuple(item["source_refs"]),
                overlay_version=item["overlay_version"],
            )

        profile_provenance_refs = tuple(dict.fromkeys(
            source["source_ref"] for source in profile_content["provenance"].values()
        ))
        project_context = ProjectContext(
            project_id=project_id,
            request_id=request_id,
            domain=profile_content["domain"],
            software_kind=profile_content["software_kind"],
            product_typology=profile_content["product_typology"],
            industry=profile_content["industry"],
            jurisdiction=profile_content["jurisdiction"],
            project_phase=profile_content["project_phase"],
            objectives=tuple(profile_content["objectives"]),
            user_groups=tuple(profile_content["user_groups"]),
            scale=profile_content["scale"],
            criticality=profile_content["criticality"],
            constraints=tuple(profile_content["constraints"]),
            risks=tuple(profile_content["risks"]),
            assumptions=tuple(profile_content["assumptions"]),
            unknowns=tuple(profile_content["unknowns"]),
            authoritative_sources=profile_provenance_refs,
        )

        capability_refs = {}
        for kind in ("model_profile", "policy", "tools"):
            ref = bundle_content[f"{kind}_ref"]
            resolved = capability_resolver(kind, ref, project_id)
            if not isinstance(resolved, dict):
                raise LifecyclePreparationError(f"approved {kind} reference cannot be resolved")
            if resolved.get("ref") != ref or resolved.get("project_id") != project_id:
                raise LifecyclePreparationError(f"approved {kind} reference scope or identity mismatch")
            if resolved.get("status") != "APPROVED":
                raise LifecyclePreparationError(f"approved {kind} reference is not in APPROVED state")
            for required in ("version", "approval_ref"):
                value = resolved.get(required)
                if not isinstance(value, str) or not value.strip():
                    raise LifecyclePreparationError(
                        f"approved {kind} reference lacks exact {required} binding"
                    )
            digest = resolved.get("content_digest")
            if not isinstance(digest, str) or len(digest) != 64 or any(
                char not in "0123456789abcdef" for char in digest
            ):
                raise LifecyclePreparationError(f"approved {kind} reference has no verified SHA-256 digest")
            capability_refs[kind] = resolved

        intake = intake_resolver(payload)
        if not isinstance(intake, AgentIntake):
            raise LifecyclePreparationError("intake_resolver must return an existing AgentIntake")
        if (intake.project_id, intake.intake_id) != (project_id, request_id):
            raise LifecyclePreparationError("trusted intake does not match canonical project/request")

        return LifecyclePreparationInputs(
            intake=intake,
            project_context=project_context,
            overlays=overlays,
            model_profile_ref=capability_refs["model_profile"]["ref"],
            policy_ref=capability_refs["policy"]["ref"],
            tools_ref=capability_refs["tools"]["ref"],
            approved_prompt_policy=prompt_validation_policy,
            requested_agents=tuple(overlays),
        )

    return provide
