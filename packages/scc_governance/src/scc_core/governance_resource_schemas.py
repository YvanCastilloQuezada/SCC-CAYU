"""Strict domain validation for SCC-governed OPC resources.

Persistence integrity and business-domain validity are deliberately separate:
GovernanceResourceStore remains a generic immutable revision registry, while this
module validates the two resource types before they can be consumed by OPC.
"""
from __future__ import annotations

import re
from typing import Any, Mapping

from .errors import ValidationError

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def _object(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValidationError(f"{field} must be an object")
    return value


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} must be a non-empty string")
    return value.strip()


def _strings(value: Any, field: str, *, nonempty: bool = False) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(v, str) or not v.strip() for v in value):
        raise ValidationError(f"{field} must be an array of non-empty strings")
    if len(value) != len(set(value)):
        raise ValidationError(f"{field} must not contain duplicates")
    if nonempty and not value:
        raise ValidationError(f"{field} must not be empty")
    return value


def _exact_keys(value: Mapping[str, Any], required: set[str], optional: set[str], field: str) -> None:
    missing = required - set(value)
    extra = set(value) - required - optional
    if missing:
        raise ValidationError(f"{field} missing fields: {', '.join(sorted(missing))}")
    if extra:
        raise ValidationError(f"{field} contains unsupported fields: {', '.join(sorted(extra))}")


def _provenance(value: Any, field: str) -> None:
    item = _object(value, field)
    required = {"source_type", "source_ref", "source_version", "author_principal", "recorded_at"}
    _exact_keys(item, required, {"source_digest"}, field)
    for key in required:
        _text(item[key], f"{field}.{key}")
    if "source_digest" in item and not _DIGEST.fullmatch(_text(item["source_digest"], f"{field}.source_digest")):
        raise ValidationError(f"{field}.source_digest must be lowercase SHA-256")


def validate_project_profile(content: Any, *, project_id: str) -> dict[str, Any]:
    """Validate the strict v1 Project Profile contract; does not approve it."""
    item = _object(content, "project profile")
    required = {
        "schema_version", "profile_id", "project_id", "domain", "software_kind",
        "product_typology", "industry", "jurisdiction", "project_phase",
        "objectives", "user_groups", "scale", "criticality", "constraints",
        "risks", "assumptions", "unknowns", "provenance",
    }
    _exact_keys(item, required, {"source_refs"}, "project profile")
    if item["schema_version"] != "1.0.0":
        raise ValidationError("project profile schema_version must be 1.0.0")
    if _text(item["project_id"], "project_id") != project_id:
        raise ValidationError("project profile project scope mismatch")
    for key in ("profile_id", "domain", "software_kind", "product_typology",
                "industry", "jurisdiction", "project_phase", "scale", "criticality"):
        _text(item[key], key)
    if item["criticality"] not in {"LOW", "NORMAL", "HIGH", "SAFETY_CRITICAL"}:
        raise ValidationError("unsupported project profile criticality")
    for key in ("objectives", "user_groups", "constraints", "risks", "assumptions", "unknowns"):
        _strings(item[key], key, nonempty=(key == "objectives"))
    provenance = _object(item["provenance"], "provenance")
    authority_fields = {"domain", "software_kind", "product_typology", "industry",
                        "jurisdiction", "project_phase", "objectives", "user_groups",
                        "scale", "criticality", "constraints", "risks", "assumptions"}
    if set(provenance) != authority_fields:
        raise ValidationError("project profile provenance must cover every authority-bearing field exactly")
    for field, source in provenance.items():
        _provenance(source, f"provenance.{field}")
    if "source_refs" in item:
        _strings(item["source_refs"], "source_refs")
    return item


def validate_preparation_bundle(content: Any, *, project_id: str) -> dict[str, Any]:
    """Validate strict v1 preparation controls; does not approve or grant tools."""
    item = _object(content, "preparation bundle")
    required = {"schema_version", "bundle_id", "project_id", "agents",
                "model_profile_ref", "policy_ref", "tools_ref",
                "prompt_validation_policy_ref", "effective_from"}
    _exact_keys(item, required, {"effective_until"}, "preparation bundle")
    if item["schema_version"] != "1.0.0":
        raise ValidationError("preparation bundle schema_version must be 1.0.0")
    if _text(item["project_id"], "project_id") != project_id:
        raise ValidationError("preparation bundle project scope mismatch")
    for key in ("bundle_id", "model_profile_ref", "policy_ref", "tools_ref",
                "prompt_validation_policy_ref", "effective_from"):
        _text(item[key], key)
    if item.get("effective_until") is not None:
        _text(item["effective_until"], "effective_until")
    if not isinstance(item["agents"], list) or not item["agents"]:
        raise ValidationError("preparation bundle agents must be a non-empty array")
    seen: set[str] = set()
    for index, raw in enumerate(item["agents"]):
        agent = _object(raw, f"agents[{index}]")
        fields = {"agent_id", "catalog_version", "overlay_version", "priorities",
                  "mandatory_requirements", "exclusions", "deliverables",
                  "acceptance_criteria", "source_refs", "source_provenance"}
        _exact_keys(agent, fields, set(), f"agents[{index}]")
        agent_id = _text(agent["agent_id"], f"agents[{index}].agent_id")
        if agent_id in seen:
            raise ValidationError("preparation bundle agent_id values must be unique")
        seen.add(agent_id)
        if not _SEMVER.fullmatch(_text(agent["catalog_version"], "catalog_version")):
            raise ValidationError("catalog_version must be semantic version X.Y.Z")
        if not _SEMVER.fullmatch(_text(agent["overlay_version"], "overlay_version")):
            raise ValidationError("overlay_version must be semantic version X.Y.Z")
        for key in ("priorities", "deliverables", "acceptance_criteria"):
            _strings(agent[key], f"agents[{index}].{key}", nonempty=True)
        for key in ("mandatory_requirements", "exclusions", "source_refs"):
            _strings(agent[key], f"agents[{index}].{key}")
        provenance = _object(agent["source_provenance"], f"agents[{index}].source_provenance")
        if set(provenance) != {"priorities", "mandatory_requirements", "exclusions",
                               "deliverables", "acceptance_criteria"}:
            raise ValidationError("overlay provenance must cover every overlay field exactly")
        for field, source in provenance.items():
            _provenance(source, f"agents[{index}].source_provenance.{field}")
    return item


_PROMPT_POLICY_CHECKS = frozenset({
    "identity_layer_present",
    "project_context_present",
    "specialized_directives_present",
    "task_and_acceptance_present",
    "authority_boundary_present",
    "untrusted_input_boundary_present",
    "no_permission_escalation",
    "project_scope_bound",
    "manifest_digest_valid",
})


def _aware_timestamp(value: Any, field: str) -> Any:
    from datetime import datetime

    raw = _text(value, field)
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValidationError(f"{field} must include an explicit timezone")
    return parsed


def validate_prompt_validation_policy(content: Any, *, project_id: str) -> dict[str, Any]:
    """Validate the closed v1 prompt policy contract; does not approve or evaluate it."""
    item = _object(content, "prompt validation policy")
    required = {
        "schema_version", "policy_id", "project_id", "evaluator_id",
        "evaluator_version", "checks", "effective_from", "effective_until",
        "provenance",
    }
    _exact_keys(item, required, set(), "prompt validation policy")
    if item["schema_version"] != "1.0.0":
        raise ValidationError("prompt validation policy schema_version must be 1.0.0")
    if _text(item["project_id"], "project_id") != project_id:
        raise ValidationError("prompt validation policy project scope mismatch")
    _text(item["policy_id"], "policy_id")
    if _text(item["evaluator_id"], "evaluator_id") != "opc.prompt_manifest_validator":
        raise ValidationError("unsupported prompt validation evaluator_id")
    if not _SEMVER.fullmatch(_text(item["evaluator_version"], "evaluator_version")):
        raise ValidationError("evaluator_version must be semantic version X.Y.Z")
    start = _aware_timestamp(item["effective_from"], "effective_from")
    end = None if item["effective_until"] is None else _aware_timestamp(
        item["effective_until"], "effective_until"
    )
    if end is not None and end <= start:
        raise ValidationError("effective_until must be later than effective_from")
    checks = item["checks"]
    if not isinstance(checks, list) or not checks:
        raise ValidationError("prompt validation policy checks must be a non-empty array")
    seen: set[str] = set()
    for index, raw in enumerate(checks):
        check = _object(raw, f"checks[{index}]")
        _exact_keys(check, {"check_id", "required", "parameters"}, set(), f"checks[{index}]")
        check_id = _text(check["check_id"], f"checks[{index}].check_id")
        if check_id not in _PROMPT_POLICY_CHECKS:
            raise ValidationError(f"unsupported prompt validation check: {check_id}")
        if check_id in seen:
            raise ValidationError("prompt validation check IDs must be unique")
        seen.add(check_id)
        if check["required"] is not True:
            raise ValidationError("all v1 prompt validation checks must be required")
        parameters = _object(check["parameters"], f"checks[{index}].parameters")
        if parameters:
            raise ValidationError("v1 prompt validation check parameters must be empty")
    if seen != _PROMPT_POLICY_CHECKS:
        missing = sorted(_PROMPT_POLICY_CHECKS - seen)
        raise ValidationError(
            "prompt validation policy must cover the exact v1 check set; missing: "
            + ", ".join(missing)
        )
    _provenance(item["provenance"], "provenance")
    return item


def validate_governance_resource(resource_type: str, content: Any, *, project_id: str) -> dict[str, Any]:
    if resource_type == "project_profile_revision":
        return validate_project_profile(content, project_id=project_id)
    if resource_type == "preparation_bundle_revision":
        return validate_preparation_bundle(content, project_id=project_id)
    if resource_type == "prompt_validation_policy_revision":
        return validate_prompt_validation_policy(content, project_id=project_id)
    raise ValidationError("unsupported governance resource type")
