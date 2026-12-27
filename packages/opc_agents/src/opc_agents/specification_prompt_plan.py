"""Route-aware prompt planning for product-specification contributions.

Uses the existing OPC Agent Director to compile immutable, project-scoped prompts.
It does not invoke models, enqueue CAYU tasks, persist dossiers, or approve work.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

from .agent_director import (
    AgentAssignment,
    AgentDirector,
    ContextOverlay,
    ProjectContext,
    PromptManifest,
    PromptTestResult,
)


class SpecificationPlanningError(ValueError):
    """Invalid route-specific specialist assignment request."""


@dataclass(frozen=True)
class SpecificationSectionRequest:
    section_id: str
    title: str
    description: str
    agent_id: str
    deliverables: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    mandatory_requirements: tuple[str, ...] = ()
    source_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class SpecificationPromptEntry:
    route: str
    section_id: str
    agent_id: str
    manifest: PromptManifest
    assignment: AgentAssignment
    prompt_test: PromptTestResult


@dataclass(frozen=True)
class SpecificationPromptPlan:
    contract: str
    project_id: str
    request_id: str
    route: str
    catalog_version: str
    entries: tuple[SpecificationPromptEntry, ...]
    digest_sha256: str


def _text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SpecificationPlanningError(f"{field} must be non-empty")
    return value.strip()


def _strings(values: Iterable[str], field: str, *, required: bool = True) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise SpecificationPlanningError(f"{field} must be a collection")
    result = tuple(_text(item, field) for item in values)
    if len(result) != len(set(result)):
        raise SpecificationPlanningError(f"{field} must not contain duplicates")
    if required and not result:
        raise SpecificationPlanningError(f"{field} must not be empty")
    return result


def compile_specification_prompt_plan(
    context: ProjectContext,
    route: str,
    sections: Iterable[SpecificationSectionRequest],
    *,
    model_profile_ref: str,
    policy_ref: str,
    tools_ref: str,
    director: AgentDirector | None = None,
) -> SpecificationPromptPlan:
    """Compile one Director prompt/assignment per section using existing catalog roles."""
    if route not in {"A", "B", "C"}:
        raise SpecificationPlanningError("route must be A, B or C")
    if isinstance(sections, (str, bytes)):
        raise SpecificationPlanningError("sections must be a collection")
    requested = tuple(sections)
    if not requested:
        raise SpecificationPlanningError("at least one specification section is required")
    if any(not isinstance(item, SpecificationSectionRequest) for item in requested):
        raise SpecificationPlanningError("sections must use SpecificationSectionRequest")
    section_ids = [item.section_id for item in requested]
    if len(section_ids) != len(set(section_ids)):
        raise SpecificationPlanningError("section IDs must be unique")
    director = director or AgentDirector()
    entries: list[SpecificationPromptEntry] = []
    for section in requested:
        section_id = _text(section.section_id, "section_id")
        title = _text(section.title, "title")
        description = _text(section.description, "description")
        agent_id = _text(section.agent_id, "agent_id")
        deliverables = _strings(section.deliverables, "deliverables")
        criteria = _strings(section.acceptance_criteria, "acceptance_criteria")
        mandatory = _strings(
            section.mandatory_requirements, "mandatory_requirements", required=False
        )
        source_refs = _strings(section.source_refs, "source_refs", required=False)
        try:
            director.profile(agent_id)
        except Exception as exc:
            raise SpecificationPlanningError(
                f"section {section_id} references an agent outside the OPC catalog"
            ) from exc
        overlay = ContextOverlay(
            agent_id=agent_id,
            priorities=(f"Produce the {route} route section {section_id}: {title}.",),
            mandatory_requirements=mandatory,
            exclusions=(
                "Do not claim SCC approval, Snapshot freeze, authorization or dispatch.",
                "Do not invent missing facts, legal sources or evidence.",
                "Do not write outside the assigned section scope.",
            ),
            deliverables=deliverables,
            acceptance_criteria=criteria,
            source_refs=source_refs,
        )
        task_description = (
            f"Route {route} product specification section {section_id} ({title}). "
            f"{description} Return a structured specialist contribution conforming to "
            "scc.specification.contribution.v1. Include requirement IDs, source evidence "
            "references, acceptance criteria, verification methods, dependencies, "
            "assumptions and unknowns. Do not approve the result."
        )
        task_id = f"spec:{context.request_id}:{route}:{section_id}:{agent_id}"
        manifest, assignment, prompt_test = director.compile_prompt(
            context, agent_id, overlay, task_description,
            model_profile_ref=model_profile_ref,
            policy_ref=policy_ref,
            tools_ref=tools_ref,
            task_id=task_id,
        )
        if not prompt_test.passed or not director.verify_manifest(manifest):
            raise SpecificationPlanningError(
                f"Director prompt validation failed for section {section_id}: "
                f"{', '.join(prompt_test.failures)}"
            )
        entries.append(SpecificationPromptEntry(
            route=route, section_id=section_id, agent_id=agent_id,
            manifest=manifest, assignment=assignment, prompt_test=prompt_test,
        ))
    payload = {
        "contract": "scc.specification.prompt_plan.v1",
        "project_id": context.project_id,
        "request_id": context.request_id,
        "route": route,
        "catalog_version": director.registry.version,
        "entries": [
            {
                "section_id": entry.section_id,
                "agent_id": entry.agent_id,
                "manifest_id": entry.manifest.manifest_id,
                "manifest_digest_sha256": entry.manifest.digest_sha256,
                "assignment": asdict(entry.assignment),
            }
            for entry in entries
        ],
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return SpecificationPromptPlan(
        contract="scc.specification.prompt_plan.v1",
        project_id=context.project_id,
        request_id=context.request_id,
        route=route,
        catalog_version=director.registry.version,
        entries=tuple(entries),
        digest_sha256=digest,
    )
