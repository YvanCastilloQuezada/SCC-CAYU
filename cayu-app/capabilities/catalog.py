"""CAYU-owned capability catalog and deterministic, authorization-scoped planner.

This module plans capability use only. It does not execute tools, authenticate SCC
decisions, or grant permissions. Production callers must construct
AuthorizationScope only after validating the corresponding SCC authorization at
an authenticated admission boundary.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


class CapabilitySelectionError(RuntimeError):
    """Raised when no capability plan satisfies the task and its constraints."""


@dataclass(frozen=True, slots=True)
class CapabilityDescriptor:
    capability_id: str
    route: str
    operations: frozenset[str]
    version: str
    enabled: bool = True
    available: bool = True
    priority: int = 100

    def __post_init__(self) -> None:
        if not self.capability_id.strip() or not self.route.strip() or not self.version.strip():
            raise ValueError("capability_id, route and version must not be empty")
        if not self.operations or any(not item.strip() for item in self.operations):
            raise ValueError("a capability must declare non-empty operations")


@dataclass(frozen=True, slots=True)
class AuthorizationScope:
    """Verified SCC authorization projection; never accept raw user input here."""
    authorization_ref: str
    allowed_capability_ids: frozenset[str]
    allowed_operations: frozenset[str]
    scope_digest: str

    def __post_init__(self) -> None:
        if not self.authorization_ref.strip() or not self.scope_digest.strip():
            raise ValueError("authorization_ref and scope_digest are required")
        if not self.allowed_capability_ids or not self.allowed_operations:
            raise ValueError("authorization scope must explicitly allow capabilities and operations")


@dataclass(frozen=True, slots=True)
class CapabilityRequest:
    operation: str
    preferred_routes: tuple[str, ...] = ()
    required_capability_ids: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if not self.operation.strip():
            raise ValueError("operation must not be empty")


@dataclass(frozen=True, slots=True)
class CapabilityPlan:
    authorization_ref: str
    scope_digest: str
    operation: str
    selected: CapabilityDescriptor


class CapabilityCatalog:
    """In-memory process catalog. Persistence/discovery is an adapter concern."""
    def __init__(self, descriptors: Iterable[CapabilityDescriptor] = ()) -> None:
        self._items: dict[str, CapabilityDescriptor] = {}
        for descriptor in descriptors:
            self.register(descriptor)

    def register(self, descriptor: CapabilityDescriptor) -> None:
        if descriptor.capability_id in self._items:
            raise ValueError(f"capability already registered: {descriptor.capability_id}")
        self._items[descriptor.capability_id] = descriptor

    def replace(self, descriptor: CapabilityDescriptor) -> None:
        if descriptor.capability_id not in self._items:
            raise KeyError(descriptor.capability_id)
        self._items[descriptor.capability_id] = descriptor

    def get(self, capability_id: str) -> CapabilityDescriptor | None:
        return self._items.get(capability_id)

    def list(self) -> tuple[CapabilityDescriptor, ...]:
        return tuple(sorted(self._items.values(), key=lambda item: item.capability_id))


class CapabilitySelector:
    """Select one eligible capability per operation; never dispatches it."""
    def __init__(self, catalog: CapabilityCatalog) -> None:
        self._catalog = catalog

    def select(self, request: CapabilityRequest, authorization: AuthorizationScope) -> CapabilityPlan:
        if request.operation not in authorization.allowed_operations:
            raise CapabilitySelectionError(
                f"operation {request.operation!r} is outside SCC authorization "
                f"{authorization.authorization_ref!r}"
            )

        candidates = [
            item for item in self._catalog.list()
            if item.enabled and item.available
            and request.operation in item.operations
            and item.capability_id in authorization.allowed_capability_ids
            and (not request.required_capability_ids
                 or item.capability_id in request.required_capability_ids)
        ]
        if not candidates:
            raise CapabilitySelectionError(
                f"no enabled, available and authorized capability supports "
                f"operation {request.operation!r}"
            )

        route_rank = {route: index for index, route in enumerate(request.preferred_routes)}
        candidates.sort(key=lambda item: (
            route_rank.get(item.route, len(route_rank)),
            item.priority,
            item.capability_id,
        ))
        return CapabilityPlan(
            authorization_ref=authorization.authorization_ref,
            scope_digest=authorization.scope_digest,
            operation=request.operation,
            selected=candidates[0],
        )

    def select_sequence(
        self,
        requests: Iterable[CapabilityRequest],
        authorization: AuthorizationScope,
    ) -> tuple[CapabilityPlan, ...]:
        """Plan an ordered composition; any unauthorized step rejects the whole plan."""
        steps = tuple(requests)
        if not steps:
            raise CapabilitySelectionError("a capability composition must contain at least one step")
        return tuple(self.select(step, authorization) for step in steps)
