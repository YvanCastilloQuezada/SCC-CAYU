"""Fixture for a canonical Route A (new product) project intake.

Builds a minimal valid event for ``build_project_intake`` and returns the
resulting ``ProjectIntake``. It does not decide lifecycle phases, does not
execute agents, and does not authorize anything.
"""
from __future__ import annotations

from typing import Any

from .project_intake import ProjectIntake, ProjectKind, build_project_intake


def build_route_a_intake_event(
    *,
    project_id: str,
    request_id: str,
    description: str,
) -> dict[str, Any]:
    if not isinstance(project_id, str) or not project_id.strip():
        raise ValueError("project_id must be a non-empty string")
    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("request_id must be a non-empty string")
    if not isinstance(description, str) or not description.strip():
        raise ValueError("description must be a non-empty string")
    return {
        "project_id": project_id,
        "request_id": request_id,
        "project_kind": ProjectKind.NEW.value,
        "description": description,
    }


def build_route_a_intake(
    *,
    project_id: str,
    request_id: str,
    description: str,
) -> ProjectIntake:
    event = build_route_a_intake_event(
        project_id=project_id,
        request_id=request_id,
        description=description,
    )
    intake = build_project_intake(event)
    if intake.lifecycle_route != "A":
        raise ValueError(
            f"expected Route A intake, got {intake.lifecycle_route!r}"
        )
    return intake
