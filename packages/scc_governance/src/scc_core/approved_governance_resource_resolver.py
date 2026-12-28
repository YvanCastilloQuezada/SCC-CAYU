"""Read-only resolver for approved, provenance-verified SCC resource revisions.

All authority-bearing dependencies are injected by the host. No default source
registry, approver policy, identity provider, or permission grant is created here.
"""
from __future__ import annotations

from typing import Any, Callable

from .errors import AuthorizationError, NotFoundError, ValidationError
from .governance_resources import GovernanceResourceStore
from .governance_resource_schemas import validate_governance_resource
from .store import SQLiteStore


class ApprovedGovernanceResourceResolver:
    """Resolve only current, schema-valid, approved revisions with verified sources.

    source_resolver(source_type, source_ref, source_version) must return a trusted
    source record containing source_type, source_ref, source_version and, where
    the provenance declares source_digest, the exact source_digest.
    """

    def __init__(
        self,
        store: SQLiteStore,
        resources: GovernanceResourceStore,
        *,
        source_resolver: Callable[[str, str, str], dict[str, Any] | None],
    ) -> None:
        if not isinstance(store, SQLiteStore):
            raise TypeError("store must be the canonical SQLiteStore")
        if not isinstance(resources, GovernanceResourceStore):
            raise TypeError("resources must be the canonical GovernanceResourceStore")
        if resources.database != store.database:
            raise ValueError("resource resolver must share the canonical SCC database")
        if not callable(source_resolver):
            raise TypeError("trusted source_resolver is required")
        self._store = store
        self._resources = resources
        self._source_resolver = source_resolver

    def resolve(
        self, *, project_id: str, resource_type: str, resource_id: str,
        revision: int | None = None,
    ) -> dict[str, Any]:
        current = self._resources.resolve_current(project_id, resource_type, resource_id)
        if current is None:
            raise NotFoundError("governance resource does not exist")
        if revision is not None and current["revision"] != revision:
            raise AuthorizationError("requested governance revision is no longer current")
        binding = self._resources.validate_revision(
            project_id=project_id, resource_type=resource_type,
            resource_id=resource_id, revision=current["revision"],
        )
        self._verify_provenance(resource_type, binding["content"])
        latest = self._resources.resolve_current(project_id, resource_type, resource_id)
        if latest is None or (
            latest["revision"], latest["content_digest"]
        ) != (binding["revision"], binding["content_digest"]):
            raise AuthorizationError("governance resource changed during resolution")
        approval = self._store.resolve_governance_approval(
            project_id=project_id, resource_type=resource_type,
            resource_id=resource_id, revision=binding["revision"],
            content_digest=binding["content_digest"],
        )
        if approval is None:
            raise AuthorizationError("exact governance resource revision has no live approval")
        return {
            **binding,
            "approval": approval,
            "resolution": "APPROVED_CURRENT_REVISION_READ_ONLY",
        }

    def _verify_one(self, source: dict[str, Any], field: str) -> None:
        resolved = self._source_resolver(
            source["source_type"], source["source_ref"], source["source_version"],
        )
        if not isinstance(resolved, dict):
            raise ValidationError(f"{field} source reference cannot be resolved")
        for key in (
            "source_type", "source_ref", "source_version",
            "author_principal", "recorded_at",
        ):
            if resolved.get(key) != source[key]:
                raise ValidationError(f"{field} source binding mismatch: {key}")
        expected_digest = source.get("source_digest")
        if expected_digest is not None and resolved.get("source_digest") != expected_digest:
            raise ValidationError(f"{field} source digest mismatch")

    def _verify_provenance(self, resource_type: str, content: dict[str, Any]) -> None:
        if resource_type == "project_profile_revision":
            for field, source in content["provenance"].items():
                self._verify_one(source, f"provenance.{field}")
            declared_refs = set(content.get("source_refs", []))
            required_refs = {source["source_ref"] for source in content["provenance"].values()}
            if declared_refs and not required_refs.issubset(declared_refs):
                raise ValidationError("project profile source_refs omit provenance sources")
            return
        if resource_type == "preparation_bundle_revision":
            for index, agent in enumerate(content["agents"]):
                for field, source in agent["source_provenance"].items():
                    self._verify_one(source, f"agents[{index}].source_provenance.{field}")
                declared_refs = set(agent["source_refs"])
                required_refs = {
                    source["source_ref"] for source in agent["source_provenance"].values()
                }
                if not required_refs.issubset(declared_refs):
                    raise ValidationError(
                        f"agents[{index}].source_refs omit overlay provenance sources"
                    )
            return
        if resource_type == "prompt_validation_policy_revision":
            self._verify_one(content["provenance"], "provenance")
            return
        validate_governance_resource(resource_type, content, project_id=content.get("project_id", ""))
