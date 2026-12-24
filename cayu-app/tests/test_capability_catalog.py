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


def test_selector_plans_ordered_composition_and_preserves_one_authorization():
    catalog = CapabilityCatalog([
        CapabilityDescriptor("coder", "opencode", frozenset({"edit"}), "1"),
        CapabilityDescriptor("model", "ik-llama.cpp", frozenset({"infer"}), "1"),
    ])
    authorization = _scope("coder", "model", operations=("edit", "infer"))
    plans = CapabilitySelector(catalog).select_sequence(
        [CapabilityRequest("edit"), CapabilityRequest("infer")],
        authorization,
    )
    assert [plan.selected.capability_id for plan in plans] == ["coder", "model"]
    assert {plan.authorization_ref for plan in plans} == {"scc-auth-001"}
    assert {plan.scope_digest for plan in plans} == {"sha256:scope"}


def test_selector_rejects_entire_composition_when_any_step_is_unauthorized():
    catalog = CapabilityCatalog([
        CapabilityDescriptor("coder", "opencode", frozenset({"edit"}), "1"),
        CapabilityDescriptor("model", "ik-llama.cpp", frozenset({"infer"}), "1"),
    ])
    with pytest.raises(CapabilitySelectionError, match="outside SCC authorization"):
        CapabilitySelector(catalog).select_sequence(
            [CapabilityRequest("edit"), CapabilityRequest("delete")],
            _scope("coder", "model", operations=("edit", "infer")),
        )


def test_selector_uses_priority_then_stable_id_for_equal_route_rank():
    catalog = CapabilityCatalog([
        CapabilityDescriptor("z-model", "external", frozenset({"infer"}), "1", priority=10),
        CapabilityDescriptor("b-model", "external", frozenset({"infer"}), "1", priority=5),
        CapabilityDescriptor("a-model", "external", frozenset({"infer"}), "1", priority=5),
    ])
    plan = CapabilitySelector(catalog).select(
        CapabilityRequest("infer"),
        _scope("z-model", "b-model", "a-model"),
    )
    assert plan.selected.capability_id == "a-model"


def test_selector_can_narrow_candidates_without_widening_scc_allowlist():
    catalog = CapabilityCatalog([
        CapabilityDescriptor("local", "ik-llama.cpp", frozenset({"infer"}), "1"),
        CapabilityDescriptor("remote", "external", frozenset({"infer"}), "1"),
    ])
    plan = CapabilitySelector(catalog).select(
        CapabilityRequest("infer", required_capability_ids=frozenset({"remote"})),
        _scope("local", "remote"),
    )
    assert plan.selected.capability_id == "remote"

    with pytest.raises(CapabilitySelectionError, match="no enabled"):
        CapabilitySelector(catalog).select(
            CapabilityRequest("infer", required_capability_ids=frozenset({"remote"})),
            _scope("local"),
        )
