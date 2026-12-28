"""Common specification contribution contract for OPC Agents.

This module defines the shape of a specialist contribution and validates it.
It does not invoke models, does not dispatch to CAYU, and does not create a
second orchestrator. It is the contract that the multi-agent assembler will
consume once the CAYU invocation is wired.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any


class ContributionError(ValueError):
    """Raised when a specialist contribution does not satisfy the contract."""


@dataclass(frozen=True)
class SourceRef:
    source_id: str
    source_ref: str
    content_digest: str


@dataclass(frozen=True)
class Requirement:
    requirement_id: str
    text: str
    source_ref: str
    acceptance_criterion: str
    verification_method: str
    depends_on: tuple[str, ...] = ()


@dataclass(frozen=True)
class Contribution:
    contribution_id: str
    project_id: str
    request_id: str
    route: str
    section_id: str
    specialist_agent_id: str
    requirements: tuple[Requirement, ...]
    sources: tuple[SourceRef, ...]
    workstream_id: str | None = None
    digest_sha256: str = field(default="")


def canonical_json(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    )


def canonical_digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def _contribution_body(contribution: Contribution) -> dict[str, Any]:
    return {
        "contribution_id": contribution.contribution_id,
        "project_id": contribution.project_id,
        "request_id": contribution.request_id,
        "route": contribution.route,
        "section_id": contribution.section_id,
        "specialist_agent_id": contribution.specialist_agent_id,
        "requirements": [
            {
                "requirement_id": r.requirement_id,
                "text": r.text,
                "source_ref": r.source_ref,
                "acceptance_criterion": r.acceptance_criterion,
                "verification_method": r.verification_method,
                "depends_on": list(r.depends_on),
            }
            for r in contribution.requirements
        ],
        "sources": [
            {
                "source_id": s.source_id,
                "source_ref": s.source_ref,
                "content_digest": s.content_digest,
            }
            for s in contribution.sources
        ],
        "workstream_id": contribution.workstream_id,
    }


def contribution_digest(contribution: Contribution) -> str:
    return canonical_digest(_contribution_body(contribution))


def validate_contribution(contribution: Contribution) -> Contribution:
    if contribution.route not in {"A", "B", "C"}:
        raise ContributionError(f"route must be A, B or C, got {contribution.route!r}")
    if contribution.route == "C" and not (contribution.workstream_id or "").strip():
        raise ContributionError("Route C contribution requires a workstream_id")
    if not contribution.requirements:
        raise ContributionError("contribution must include at least one requirement")
    seen_ids: set[str] = set()
    source_refs = {s.source_ref for s in contribution.sources}
    for req in contribution.requirements:
        if not req.requirement_id.strip():
            raise ContributionError("requirement_id must be a non-empty string")
        if req.requirement_id in seen_ids:
            raise ContributionError(f"duplicate requirement_id: {req.requirement_id}")
        seen_ids.add(req.requirement_id)
        if not req.text.strip():
            raise ContributionError(f"{req.requirement_id}: text is required")
        if not req.source_ref.strip() or req.source_ref not in source_refs:
            raise ContributionError(
                f"{req.requirement_id}: source_ref must reference a declared source"
            )
        if not req.acceptance_criterion.strip():
            raise ContributionError(f"{req.requirement_id}: acceptance_criterion is required")
        if not req.verification_method.strip():
            raise ContributionError(f"{req.requirement_id}: verification_method is required")
    for req in contribution.requirements:
        for dependency in req.depends_on:
            if dependency not in seen_ids:
                raise ContributionError(
                    f"{req.requirement_id}: depends_on unknown requirement {dependency!r}"
                )
    digest = contribution_digest(contribution)
    if contribution.digest_sha256 and contribution.digest_sha256 != digest:
        raise ContributionError("contribution digest_sha256 does not match its content")
    return Contribution(
        contribution_id=contribution.contribution_id,
        project_id=contribution.project_id,
        request_id=contribution.request_id,
        route=contribution.route,
        section_id=contribution.section_id,
        specialist_agent_id=contribution.specialist_agent_id,
        requirements=contribution.requirements,
        sources=contribution.sources,
        workstream_id=contribution.workstream_id,
        digest_sha256=digest,
    )


__all__ = [
    "Contribution",
    "ContributionError",
    "Requirement",
    "SourceRef",
    "canonical_digest",
    "canonical_json",
    "contribution_digest",
    "validate_contribution",
]
