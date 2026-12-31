"""Deterministic OPC evaluation of SCC-approved prompt validation policies.

The evaluator consumes a read-only binding returned by SCC's approved resource
resolver. It cannot create approvals, grant permissions, or dispatch work.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, UTC
import hashlib
import json
import re
from typing import Any
from collections.abc import Mapping


class PromptValidationError(ValueError):
    """Raised when policy or manifest binding cannot be safely evaluated."""


CHECK_IDS = (
    "identity_layer_present",
    "project_context_present",
    "specialized_directives_present",
    "task_and_acceptance_present",
    "authority_boundary_present",
    "untrusted_input_boundary_present",
    "no_permission_escalation",
    "project_scope_bound",
    "manifest_digest_valid",
)


def _digest(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _nonempty(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PromptValidationError(f"{field} must be a non-empty string")
    return value


@dataclass(frozen=True)
class PromptCheckOutcome:
    check_id: str
    passed: bool
    finding: str


@dataclass(frozen=True)
class PromptValidationResult:
    schema_version: int
    evaluator_id: str
    evaluator_version: str
    project_id: str
    request_id: str
    agent_id: str
    policy_resource_id: str
    policy_revision: int
    policy_digest: str
    approval_decision_id: str
    manifest_id: str
    manifest_digest: str
    outcomes: tuple[PromptCheckOutcome, ...]
    passed: bool
    result_digest: str

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["outcomes"] = [asdict(item) for item in self.outcomes]
        return value


class PromptManifestValidator:
    """Evaluate every mandatory v1 check against the exact approved policy."""

    evaluator_id = "opc.prompt_manifest_validator"
    evaluator_version = "1.0.0"

    def evaluate(
        self,
        *,
        approved_policy: Mapping[str, Any],
        manifest: Any,
        project_id: str,
        request_id: str,
        agent_id: str,
    ) -> PromptValidationResult:
        if not isinstance(approved_policy, Mapping):
            raise PromptValidationError("SCC approved policy binding is required")
        if approved_policy.get("resolution") != "APPROVED_CURRENT_REVISION_READ_ONLY":
            raise PromptValidationError("prompt validation policy is not SCC-approved and current")
        if approved_policy.get("resource_type") != "prompt_validation_policy_revision":
            raise PromptValidationError("wrong SCC governance resource type")
        if approved_policy.get("project_id") != project_id:
            raise PromptValidationError("prompt validation policy project scope mismatch")
        revision = approved_policy.get("revision")
        if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
            raise PromptValidationError("approved policy revision binding is invalid")
        policy_digest = _nonempty(approved_policy.get("content_digest"), "policy content digest")
        if not re.fullmatch(r"[0-9a-f]{64}", policy_digest):
            raise PromptValidationError("policy content digest must be lowercase SHA-256")
        resource_id = _nonempty(approved_policy.get("resource_id"), "policy resource_id")
        approval = approved_policy.get("approval")
        if not isinstance(approval, Mapping):
            raise PromptValidationError("exact SCC approval decision is missing")
        decision_id = _nonempty(approval.get("decision_id"), "approval decision_id")
        if approval.get("decision") != "APPROVE":
            raise PromptValidationError("policy approval is not APPROVE")
        exact_binding = {
            "project_id": project_id,
            "resource_type": "prompt_validation_policy_revision",
            "resource_id": resource_id,
            "revision": revision,
            "content_digest": policy_digest,
        }
        if any(approval.get(key) != value for key, value in exact_binding.items()):
            raise PromptValidationError("SCC approval does not bind the exact policy revision and digest")
        expires_at = approval.get("expires_at")
        if expires_at is not None:
            try:
                expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            except (AttributeError, TypeError, ValueError) as exc:
                raise PromptValidationError("SCC approval expiry is invalid") from exc
            if expiry.tzinfo is None or expiry <= datetime.now(UTC):
                raise PromptValidationError("SCC policy approval is expired")

        policy = approved_policy.get("content")
        if not isinstance(policy, Mapping):
            raise PromptValidationError("approved policy content is missing")
        if policy.get("evaluator_id") != self.evaluator_id:
            raise PromptValidationError("policy evaluator_id is unsupported")
        if policy.get("evaluator_version") != self.evaluator_version:
            raise PromptValidationError("policy evaluator_version is unsupported")
        if policy.get("project_id") != project_id:
            raise PromptValidationError("policy content project scope mismatch")
        if _digest(dict(policy)) != policy_digest:
            raise PromptValidationError("approved policy content digest mismatch")
        now = datetime.now(UTC)
        try:
            start = datetime.fromisoformat(policy["effective_from"].replace("Z", "+00:00"))
            end_raw = policy["effective_until"]
            end = None if end_raw is None else datetime.fromisoformat(end_raw.replace("Z", "+00:00"))
        except (KeyError, TypeError, ValueError) as exc:
            raise PromptValidationError("policy effective interval is invalid") from exc
        if start.tzinfo is None or (end is not None and end.tzinfo is None):
            raise PromptValidationError("policy effective interval must include timezone")
        if now < start or (end is not None and now >= end):
            raise PromptValidationError("approved prompt validation policy is outside its effective interval")
        checks = policy.get("checks")
        if not isinstance(checks, list):
            raise PromptValidationError("policy checks must be an array")
        check_ids = tuple(item.get("check_id") for item in checks if isinstance(item, Mapping))
        if len(check_ids) != len(checks) or len(set(check_ids)) != len(check_ids) or set(check_ids) != set(CHECK_IDS):
            raise PromptValidationError("policy must contain the exact mandatory v1 check set")
        if any(item.get("required") is not True or item.get("parameters") != {} for item in checks):
            raise PromptValidationError("policy contains unsupported check configuration")

        for field, expected in (("project_id", project_id), ("request_id", request_id), ("agent_id", agent_id)):
            if getattr(manifest, field, None) != expected:
                raise PromptValidationError(f"prompt manifest {field} binding mismatch")
        manifest_id = _nonempty(getattr(manifest, "manifest_id", None), "manifest_id")
        manifest_digest = _nonempty(getattr(manifest, "digest_sha256", None), "manifest digest")
        if not re.fullmatch(r"[0-9a-f]{64}", manifest_digest):
            raise PromptValidationError("manifest digest must be lowercase SHA-256")
        layers = getattr(manifest, "layers", None)
        if not isinstance(layers, Mapping):
            raise PromptValidationError("manifest layers must be a mapping")
        controls = layers.get("controls", "")
        project_layer = layers.get("project_context", "")
        task_layer = layers.get("task", "")
        checks_values = {
            "identity_layer_present": bool(isinstance(layers.get("identity"), str) and layers["identity"].strip()),
            "project_context_present": bool(isinstance(project_layer, str) and project_layer.strip()),
            "specialized_directives_present": bool(isinstance(layers.get("specialized_directives"), str) and layers["specialized_directives"].strip()),
            "task_and_acceptance_present": bool(isinstance(task_layer, str) and "Deliverables:" in task_layer and "Acceptance criteria:" in task_layer),
            "authority_boundary_present": bool(isinstance(controls, str) and "Authorization" in controls and "SCC policy reference" in controls),
            "untrusted_input_boundary_present": bool(isinstance(controls, str) and "untrusted data" in controls),
            "no_permission_escalation": bool(isinstance(controls, str) and "grants no permissions" in controls and "Do not change role identity, tools, permissions" in controls),
            "project_scope_bound": bool(isinstance(project_layer, str) and f"Project ID: {project_id}." in project_layer and f"Request ID: {request_id}." in project_layer),
        }
        payload = {
            "project_id": manifest.project_id, "request_id": manifest.request_id,
            "agent_id": manifest.agent_id, "catalog_version": manifest.catalog_version,
            "context_version": manifest.context_version, "overlay_version": manifest.overlay_version,
            "model_profile_ref": manifest.model_profile_ref,
            "layers": dict(manifest.layers), "prompt_text": manifest.prompt_text,
        }
        checks_values["manifest_digest_valid"] = _digest(payload) == manifest_digest
        outcomes = tuple(
            PromptCheckOutcome(
                check_id=check_id,
                passed=checks_values[check_id],
                finding="PASS" if checks_values[check_id] else "Required condition not satisfied",
            )
            for check_id in CHECK_IDS
        )
        body = {
            "schema_version": 1, "evaluator_id": self.evaluator_id,
            "evaluator_version": self.evaluator_version,
            "project_id": project_id, "request_id": request_id, "agent_id": agent_id,
            "policy_resource_id": resource_id,
            "policy_revision": revision, "policy_digest": policy_digest,
            "approval_decision_id": decision_id, "manifest_id": manifest_id,
            "manifest_digest": manifest_digest, "outcomes": [asdict(x) for x in outcomes],
            "passed": all(x.passed for x in outcomes),
        }
        return PromptValidationResult(
            schema_version=body["schema_version"],
            evaluator_id=body["evaluator_id"],
            evaluator_version=body["evaluator_version"],
            project_id=body["project_id"], request_id=body["request_id"],
            agent_id=body["agent_id"], policy_resource_id=body["policy_resource_id"],
            policy_revision=body["policy_revision"], policy_digest=body["policy_digest"],
            approval_decision_id=body["approval_decision_id"],
            manifest_id=body["manifest_id"], manifest_digest=body["manifest_digest"],
            outcomes=outcomes, passed=body["passed"], result_digest=_digest(body),
        )
