"""Common, route-aware contract for specialist-produced product specifications.

This is a transient validated interchange contract. It deliberately does not add
persistence, approvals, Snapshot creation, authorization, or a second lifecycle.
Route-specific dossier builders remain authoritative for their native contracts.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from collections.abc import Iterable


class SpecificationContributionError(ValueError):
    """Raised when a specialist contribution violates the shared contract."""


def _required(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SpecificationContributionError(f"{field} must be non-empty")
    return value.strip()


def _items(values: Iterable[str], field: str, *, required: bool = True) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise SpecificationContributionError(f"{field} must be a collection")
    result = tuple(_required(value, field) for value in values)
    if len(result) != len(set(result)):
        raise SpecificationContributionError(f"{field} must not contain duplicates")
    if required and not result:
        raise SpecificationContributionError(f"{field} must not be empty")
    return result


@dataclass(frozen=True)
class SpecificationRequirement:
    requirement_id: str
    statement: str
    requirement_type: str
    priority: str
    source_refs: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    verification_method: str
    component_refs: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = ()
    interface_refs: tuple[str, ...] = ()
    component_dependency_refs: tuple[str, ...] = ()
    migration_steps: tuple[str, ...] = ()
    rollback_steps: tuple[str, ...] = ()
    component_dependency_set_declared: bool = False
    section_id: str = ""

    def __post_init__(self) -> None:
        for field in ("requirement_id", "statement", "requirement_type",
                      "priority", "verification_method"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        if not re.fullmatch(r"[A-Z][A-Z0-9]*-[0-9]{3,}", self.requirement_id):
            raise SpecificationContributionError("requirement_id must use a stable typed ID, e.g. FR-001")
        object.__setattr__(self, "source_refs", _items(self.source_refs, "source_refs"))
        object.__setattr__(self, "acceptance_criteria",
                           _items(self.acceptance_criteria, "acceptance_criteria"))
        for field in (
            "component_refs", "depends_on", "interface_refs",
            "component_dependency_refs", "migration_steps", "rollback_steps",
        ):
            object.__setattr__(
                self, field, _items(getattr(self, field), field, required=False)
            )
        if type(self.component_dependency_set_declared) is not bool:
            raise SpecificationContributionError("component_dependency_set_declared must be boolean")
        if not isinstance(self.section_id, str):
            raise SpecificationContributionError("section_id must be a string")
        object.__setattr__(self, "section_id", self.section_id.strip())


@dataclass(frozen=True)
class SpecificationContribution:
    contract: str
    project_id: str
    request_id: str
    route: str
    contributor_agent_id: str
    contribution_id: str
    scope: str
    requirements: tuple[SpecificationRequirement, ...]
    evidence_refs: tuple[str, ...]
    dependencies: tuple[str, ...] = ()
    workstream_id: str = ""
    workstream_kind: str = ""
    existing_asset_id: str = ""
    assumptions: tuple[str, ...] = ()
    unknowns: tuple[str, ...] = ()
    artifact_type: str = ""
    artifact_payload: dict | None = None
    version: str = "1.0.0"

    CONTRACT = "scc.specification.contribution.v1"

    def __post_init__(self) -> None:
        for field in ("project_id", "request_id", "contributor_agent_id",
                      "contribution_id", "scope", "version"):
            object.__setattr__(self, field, _required(getattr(self, field), field))
        if self.contract != self.CONTRACT:
            raise SpecificationContributionError("unsupported specification contribution contract")
        if self.route not in {"A", "B", "C"}:
            raise SpecificationContributionError("route must be A, B or C")
        if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", self.version):
            raise SpecificationContributionError("version must use semantic version X.Y.Z")
        if not self.requirements or any(not isinstance(item, SpecificationRequirement)
                                        for item in self.requirements):
            raise SpecificationContributionError("requirements must contain typed requirement records")
        ids = [item.requirement_id for item in self.requirements]
        if len(ids) != len(set(ids)):
            raise SpecificationContributionError("requirement IDs must be unique within a contribution")
        evidence = _items(self.evidence_refs, "evidence_refs")
        requirement_sources = {ref for item in self.requirements for ref in item.source_refs}
        if not requirement_sources.issubset(set(evidence)):
            raise SpecificationContributionError("every requirement source_ref must exist in evidence_refs")
        for item in self.requirements:
            if item.requirement_id in item.depends_on:
                raise SpecificationContributionError("a requirement cannot depend on itself")
        object.__setattr__(self, "evidence_refs", evidence)
        object.__setattr__(self, "dependencies",
                           _items(self.dependencies, "dependencies", required=False))
        object.__setattr__(self, "assumptions",
                           _items(self.assumptions, "assumptions", required=False))
        object.__setattr__(self, "unknowns",
                           _items(self.unknowns, "unknowns", required=False))
        if self.artifact_type:
            object.__setattr__(self, "artifact_type", _required(self.artifact_type, "artifact_type"))
            if not isinstance(self.artifact_payload, dict) or not self.artifact_payload:
                raise SpecificationContributionError("artifact_payload must be a non-empty object when artifact_type is set")
        elif self.artifact_payload is not None:
            raise SpecificationContributionError("artifact_type is required when artifact_payload is supplied")
        if self.route == "A" and any((self.workstream_id, self.workstream_kind, self.existing_asset_id)):
            raise SpecificationContributionError("Route A contributions cannot declare B/C scope fields")
        if self.route == "B":
            object.__setattr__(self, "existing_asset_id",
                               _required(self.existing_asset_id, "existing_asset_id"))
            if self.workstream_id or self.workstream_kind:
                raise SpecificationContributionError("Route B uses product/asset identity, not C workstreams")
        if self.route == "C":
            object.__setattr__(self, "workstream_id", _required(self.workstream_id, "workstream_id"))
            kind = _required(self.workstream_kind, "workstream_kind").upper()
            if kind not in {"NEW", "EXISTING", "SHARED"}:
                raise SpecificationContributionError("Route C workstream_kind is invalid")
            object.__setattr__(self, "workstream_kind", kind)
            if kind in {"EXISTING", "SHARED"}:
                object.__setattr__(self, "existing_asset_id",
                                   _required(self.existing_asset_id, "existing_asset_id"))

    def canonical_payload(self) -> dict:
        payload = asdict(self)
        if not self.artifact_type:
            payload.pop("artifact_type", None)
            payload.pop("artifact_payload", None)
        # Keep old v1 digests stable: the additive flag is serialized only when true.
        for requirement in payload["requirements"]:
            if not requirement.get("component_dependency_set_declared", False):
                requirement.pop("component_dependency_set_declared", None)
            # Additive section identity must not change legacy v1 digests.
            if not requirement.get("section_id", ""):
                requirement.pop("section_id", None)
        return payload

    @property
    def digest_sha256(self) -> str:
        raw = json.dumps(self.canonical_payload(), ensure_ascii=False,
                         sort_keys=True, separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class SpecificationBundle:
    project_id: str
    request_id: str
    route: str
    contributions: tuple[SpecificationContribution, ...]
    requirement_ids: tuple[str, ...]
    digest_sha256: str


def verify_specification_bundle(bundle: SpecificationBundle) -> bool:
    """Verify bundle metadata and recompute its canonical content digest."""
    if not isinstance(bundle, SpecificationBundle):
        return False
    if not bundle.contributions or any(
        not isinstance(item, SpecificationContribution) for item in bundle.contributions
    ):
        return False
    if any(
        (item.project_id, item.request_id, item.route)
        != (bundle.project_id, bundle.request_id, bundle.route)
        for item in bundle.contributions
    ):
        return False
    if bundle.route not in {"A", "B", "C"}:
        return False
    requirement_ids = tuple(sorted(
        requirement.requirement_id
        for contribution in bundle.contributions
        for requirement in contribution.requirements
    ))
    if len(requirement_ids) != len(set(requirement_ids)):
        return False
    if bundle.requirement_ids != requirement_ids:
        return False
    payload = {
        "project_id": bundle.project_id,
        "request_id": bundle.request_id,
        "route": bundle.route,
        "contributions": [
            item.canonical_payload()
            for item in sorted(bundle.contributions, key=lambda item: item.contribution_id)
        ],
    }
    raw = json.dumps(
        payload, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    )
    expected = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return isinstance(bundle.digest_sha256, str) and bundle.digest_sha256 == expected


def assemble_specification_bundle(
    contributions: Iterable[SpecificationContribution],
) -> SpecificationBundle:
    """Validate and deterministically combine contributions without approving them."""
    if isinstance(contributions, (str, bytes)):
        raise SpecificationContributionError("contributions must be a collection")
    items = tuple(contributions)
    if not items:
        raise SpecificationContributionError("at least one contribution is required")
    first = items[0]
    if any(not isinstance(item, SpecificationContribution) for item in items):
        raise SpecificationContributionError("all contributions must use the shared contract")
    if any((item.project_id, item.request_id, item.route) !=
           (first.project_id, first.request_id, first.route) for item in items):
        raise SpecificationContributionError("contributions must share project, request and route")
    contribution_ids = [item.contribution_id for item in items]
    if len(contribution_ids) != len(set(contribution_ids)):
        raise SpecificationContributionError("contribution IDs must be unique")
    requirement_ids = [req.requirement_id for item in items for req in item.requirements]
    if len(requirement_ids) != len(set(requirement_ids)):
        raise SpecificationContributionError("requirement IDs must be globally unique")
    all_requirement_ids = set(requirement_ids)
    for contribution in items:
        for requirement in contribution.requirements:
            if not set(requirement.depends_on).issubset(all_requirement_ids):
                raise SpecificationContributionError(
                    f"{requirement.requirement_id} references an unknown requirement dependency"
                )
    if first.route == "C":
        workstreams: dict[str, str] = {}
        assets: dict[str, str] = {}
        for item in items:
            prior_kind = workstreams.setdefault(item.workstream_id, item.workstream_kind)
            if prior_kind != item.workstream_kind:
                raise SpecificationContributionError("Route C workstream kind drift detected")
            if item.existing_asset_id:
                prior_asset = assets.setdefault(item.workstream_id, item.existing_asset_id)
                if prior_asset != item.existing_asset_id:
                    raise SpecificationContributionError("Route C workstream asset identity drift detected")
        kinds = set(workstreams.values())
        if not {"NEW", "EXISTING", "SHARED"}.issubset(kinds):
            raise SpecificationContributionError(
                "Route C bundle requires NEW, EXISTING and SHARED workstreams"
            )
    payload = {
        "project_id": first.project_id,
        "request_id": first.request_id,
        "route": first.route,
        "contributions": [item.canonical_payload() for item in sorted(
            items, key=lambda item: item.contribution_id
        )],
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False)
    return SpecificationBundle(
        project_id=first.project_id,
        request_id=first.request_id,
        route=first.route,
        contributions=tuple(sorted(items, key=lambda item: item.contribution_id)),
        requirement_ids=tuple(sorted(requirement_ids)),
        digest_sha256=hashlib.sha256(raw.encode("utf-8")).hexdigest(),
    )
