import pytest

from capabilities.catalog import (
    AuthorizationScope, CapabilityCatalog, CapabilityDescriptor,
    CapabilityRequest, CapabilitySelectionError, CapabilitySelector,
)


def _scope(*capability_ids, operations=("infer",)):
    return AuthorizationScope(
        authorization_ref="scc-auth-001",
        allowed_capability_ids=frozenset(capability_ids),
        allowed_operations=frozenset(operations),
        scope_digest="sha256:scope",
    )


def test_selector_chooses_preferred_route_within_scc_scope():
    catalog = CapabilityCatalog([
        CapabilityDescriptor("ik-local", "ik-llama.cpp", frozenset({"infer"}), "1"),
        CapabilityDescriptor("external", "external-provider", frozenset({"infer"}), "1"),
    ])
    plan = CapabilitySelector(catalog).select(
        CapabilityRequest("infer", preferred_routes=("ik-llama.cpp",)),
        _scope("ik-local", "external"),
    )
    assert plan.selected.capability_id == "ik-local"
    assert plan.authorization_ref == "scc-auth-001"
    assert plan.scope_digest == "sha256:scope"


def test_selector_never_selects_capability_outside_authorized_allowlist():
    catalog = CapabilityCatalog([
        CapabilityDescriptor("opencode", "opencode", frozenset({"code"}), "1")
    ])
    with pytest.raises(CapabilitySelectionError, match="no enabled"):
        CapabilitySelector(catalog).select(
            CapabilityRequest("code"), _scope("ik-local", operations=("code",))
        )


def test_selector_blocks_operation_outside_scc_authorization():
    catalog = CapabilityCatalog([
        CapabilityDescriptor("ik-local", "ik-llama.cpp", frozenset({"infer"}), "1")
    ])
    with pytest.raises(CapabilitySelectionError, match="outside SCC authorization"):
        CapabilitySelector(catalog).select(
            CapabilityRequest("code"), _scope("ik-local", operations=("infer",))
        )


def test_selector_skips_unavailable_or_disabled_capabilities():
    catalog = CapabilityCatalog([
        CapabilityDescriptor("down", "ik-llama.cpp", frozenset({"infer"}), "1", available=False),
        CapabilityDescriptor("disabled", "ik-llama.cpp", frozenset({"infer"}), "1", enabled=False),
        CapabilityDescriptor("healthy", "external", frozenset({"infer"}), "1"),
    ])
    plan = CapabilitySelector(catalog).select(
        CapabilityRequest("infer"), _scope("down", "disabled", "healthy")
    )
    assert plan.selected.capability_id == "healthy"


def test_catalog_rejects_duplicate_ids():
    descriptor = CapabilityDescriptor("same", "route", frozenset({"infer"}), "1")
    catalog = CapabilityCatalog([descriptor])
    with pytest.raises(ValueError, match="already registered"):
        catalog.register(descriptor)


def test_authorization_scope_requires_explicit_allowlists():
    with pytest.raises(ValueError, match="explicitly allow"):
        _scope()
