"""CAYU workflow for executing one Director-assigned specification specialist.

The workflow returns a structured contribution only. Validation and SCC approval
remain separate boundaries; it never creates a route dossier or Snapshot.
"""
from __future__ import annotations

import json
from typing import Any
from collections.abc import AsyncIterator, Mapping

from cayu.workflows import WorkflowBase, WorkflowSpec, step

from .agent_director import AgentAssignment, AgentDirector, PromptManifest


CONTRIBUTION_OUTPUT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "contract", "project_id", "request_id", "route", "contributor_agent_id",
        "contribution_id", "scope", "requirements", "evidence_refs",
        "dependencies", "workstream_id", "workstream_kind", "existing_asset_id",
        "assumptions", "unknowns", "version",
    ],
    "properties": {
        "contract": {"const": "scc.specification.contribution.v1"},
        "project_id": {"type": "string", "minLength": 1},
        "request_id": {"type": "string", "minLength": 1},
        "route": {"type": "string", "enum": ["A", "B", "C"]},
        "contributor_agent_id": {"type": "string", "minLength": 1},
        "contribution_id": {"type": "string", "minLength": 1},
        "scope": {"type": "string", "minLength": 1},
        "requirements": {
            "type": "array", "minItems": 1,
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["requirement_id", "statement", "requirement_type",
                             "priority", "source_refs", "acceptance_criteria",
                             "verification_method", "component_refs", "depends_on"],
                "properties": {
                    "requirement_id": {"type": "string", "pattern": "^[A-Z][A-Z0-9]*-[0-9]{3,}$"},
                    "statement": {"type": "string", "minLength": 1},
                    "requirement_type": {"type": "string", "minLength": 1},
                    "priority": {"type": "string", "minLength": 1},
                    "source_refs": {"type": "array", "minItems": 1, "uniqueItems": True, "items": {"type": "string", "minLength": 1}},
                    "acceptance_criteria": {"type": "array", "minItems": 1, "uniqueItems": True, "items": {"type": "string", "minLength": 1}},
                    "verification_method": {"type": "string", "minLength": 1},
                    "component_refs": {"type": "array", "uniqueItems": True, "items": {"type": "string", "minLength": 1}},
                    "depends_on": {"type": "array", "uniqueItems": True, "items": {"type": "string", "minLength": 1}},
                    "section_id": {"type": "string", "minLength": 1},
                },
            },
        },
        "evidence_refs": {"type": "array", "minItems": 1, "uniqueItems": True, "items": {"type": "string", "minLength": 1}},
        "dependencies": {"type": "array", "uniqueItems": True, "items": {"type": "string", "minLength": 1}},
        "workstream_id": {"type": "string"},
        "workstream_kind": {"type": "string"},
        "existing_asset_id": {"type": "string"},
        "assumptions": {"type": "array", "uniqueItems": True, "items": {"type": "string", "minLength": 1}},
        "unknowns": {"type": "array", "uniqueItems": True, "items": {"type": "string", "minLength": 1}},
        "version": {"type": "string", "pattern": "^[0-9]+\\.[0-9]+\\.[0-9]+$"},
        "artifact_type": {"type": "string", "minLength": 1},
        "artifact_payload": {"type": "object", "minProperties": 1},
    },
}


def _structured_output(result: Any) -> Mapping[str, Any]:
    output = getattr(result, "output", None)
    if isinstance(output, Mapping):
        return dict(output)
    raw = getattr(result, "text", None)
    if isinstance(raw, str) and raw.strip():
        parsed = json.loads(raw)
        if isinstance(parsed, Mapping):
            return dict(parsed)
    raise RuntimeError("CAYU specialist step returned no structured contribution")


class SpecificationContributionWorkflow(WorkflowBase):
    """Execute one immutable Agent Director assignment as one CAYU workflow."""

    spec = WorkflowSpec(
        name="scc-specification-contribution",
        metadata={
            "contract": "scc.specification.contribution.v1",
            "single_specialist_assignment": True,
            "scc_approval": False,
            "external_side_effects": False,
        },
    )

    def __init__(self, app, *, request: Mapping[str, Any], spec=None, journal_factory=None):
        super().__init__(app, spec=spec or self.spec, journal_factory=journal_factory)
        if not isinstance(request, Mapping):
            raise TypeError("request must be an object")
        self.request = dict(request)

    async def run(self, session_id: str) -> AsyncIterator[Any]:
        request = self.request
        required = ("project_id", "request_id", "route", "section_id", "agent_id")
        if any(not isinstance(request.get(key), str) or not request[key].strip() for key in required):
            raise ValueError("project, request, route, section and agent identity are required")
        manifest_data = request.get("prompt_manifest")
        assignment_data = request.get("assignment")
        if not isinstance(manifest_data, Mapping) or not isinstance(assignment_data, Mapping):
            raise ValueError("Director prompt manifest and assignment are required")
        manifest = PromptManifest(**dict(manifest_data))
        assignment = AgentAssignment(**dict(assignment_data))
        if not AgentDirector.verify_manifest(manifest):
            raise ValueError("Agent Director prompt manifest digest is invalid")
        expected = (
            request["project_id"], request["request_id"], request["agent_id"],
            assignment.task_id, manifest.manifest_id, manifest.digest_sha256,
        )
        actual = (
            assignment.project_id, assignment.request_id, assignment.agent_id,
            assignment.task_id, assignment.prompt_manifest_id,
            assignment.prompt_manifest_digest_sha256,
        )
        if expected[0:3] != actual[0:3] or expected[4:] != actual[4:]:
            raise ValueError("Director assignment does not match its prompt manifest or task scope")
        if assignment.task_id != request.get("task_id", assignment.task_id):
            raise ValueError("CAYU task identity differs from Director assignment")
        if manifest.project_id != request["project_id"] or manifest.request_id != request["request_id"]:
            raise ValueError("prompt manifest project/request mismatch")
        if manifest.agent_id != request["agent_id"]:
            raise ValueError("prompt manifest agent mismatch")

        ctx = self.context(session_id)
        yield await ctx.start({
            "contract": "scc.specification.contribution.v1",
            "project_id": request["project_id"],
            "request_id": request["request_id"],
            "route": request["route"],
            "section_id": request["section_id"],
            "agent_id": request["agent_id"],
            "manifest_digest_sha256": manifest.digest_sha256,
        })
        result = await step(
            ctx,
            agent=request["agent_id"],
            step_id=f"specification-{request['section_id']}",
            prompt=manifest.prompt_text,
            schema=CONTRIBUTION_OUTPUT_SCHEMA,
        )
        contribution = dict(_structured_output(result))
        if (
            contribution.get("project_id") != request["project_id"]
            or contribution.get("request_id") != request["request_id"]
            or contribution.get("route") != request["route"]
            or contribution.get("contributor_agent_id") != request["agent_id"]
        ):
            raise RuntimeError("specialist contribution identity does not match assigned scope")
        yield await ctx.completed({
            "contract": "scc.specification.execution-result.v1",
            "project_id": request["project_id"],
            "request_id": request["request_id"],
            "route": request["route"],
            "section_id": request["section_id"],
            "agent_id": request["agent_id"],
            "assignment_task_id": assignment.task_id,
            "manifest_id": manifest.manifest_id,
            "manifest_digest_sha256": manifest.digest_sha256,
            "contribution": contribution,
        })
