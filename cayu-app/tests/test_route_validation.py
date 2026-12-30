"""Test: Route-specific validation in execute_specification_plan."""
from __future__ import annotations

import logging
import pytest
from opc_agents.specification_bundle import SpecificationBundle
from operations.specification_coordinator import _validate_bundle_for_route, SpecificationCoordinationError


def _make_bundle_with_sections(route: str, sections: list[str]) -> SpecificationBundle:
    """Create a bundle with the specified sections."""
    contributions = []
    
    # Para Route C, necesitamos definir workstreams
    workstream_map = {
        "new_capability": "NEW",
        "existing_assets": "EXISTING",
        "shared_interfaces": "SHARED",
        "integration_plan": "NEW",
        "workstream_new": "NEW",
        "workstream_existing": "EXISTING",
        "workstream_shared": "SHARED",
        "acceptance_global": "NEW",
    }
    
    for i, section in enumerate(sections):
        contribution = {
            "project_id": "proj-001",
            "request_id": "req-001",
            "route": route,
            "section": section,
            "requirements": [
                {"id": f"REQ-{section.upper()}-{i:03d}", "description": f"Requirement for {section}", "acceptance_criteria": ["AC1"]},
            ],
        }
        
        # Añadir workstream para Route C
        if route == "C" and section in workstream_map:
            contribution["workstream"] = workstream_map[section]
        
        contributions.append(contribution)
    
    return SpecificationBundle.assemble(
        contributions=contributions,
        plan_digest="a" * 64,
    )


# Route A requires: functional, technical, data, security, ux, operations, testing, acceptance
ROUTE_A_SECTIONS = ["functional", "technical", "data", "security", "ux", "operations", "testing", "acceptance"]

# Route B requires: baseline_as_is, impact_analysis, dependencies, technical_debt, specification_to_be, migration_plan, rollback_plan, regression_tests
ROUTE_B_SECTIONS = ["baseline_as_is", "impact_analysis", "dependencies", "technical_debt", "specification_to_be", "migration_plan", "rollback_plan", "regression_tests"]

# Route C requires: new_capability, existing_assets, shared_interfaces, integration_plan, workstream_new, workstream_existing, workstream_shared, acceptance_global
ROUTE_C_SECTIONS = ["new_capability", "existing_assets", "shared_interfaces", "integration_plan", "workstream_new", "workstream_existing", "workstream_shared", "acceptance_global"]


def test_route_a_validation_passes():
    """Route A validation passes for a bundle with all required sections."""
    bundle = _make_bundle_with_sections("A", ROUTE_A_SECTIONS)
    # Should not raise
    _validate_bundle_for_route(bundle, "A")


def test_route_b_validation_passes():
    """Route B validation passes for a bundle with all required sections."""
    bundle = _make_bundle_with_sections("B", ROUTE_B_SECTIONS)
    # Should not raise
    _validate_bundle_for_route(bundle, "B")


def test_route_c_validation_passes():
    """Route C validation passes for a bundle with all required sections and workstreams."""
    bundle = _make_bundle_with_sections("C", ROUTE_C_SECTIONS)
    # Should not raise
    _validate_bundle_for_route(bundle, "C")


def test_unknown_route_raises_error():
    """Unknown route raises SpecificationCoordinationError."""
    bundle = _make_bundle_with_sections("A", ["functional"])
    with pytest.raises(SpecificationCoordinationError, match="Unknown route"):
        _validate_bundle_for_route(bundle, "X")


def test_route_a_validation_warns_with_missing_sections(caplog):
    """Route A validation logs a warning (non-blocking) when required sections are missing."""
    # Create bundle with only one section (missing 7 others)
    bundle = _make_bundle_with_sections("A", ["functional"])
    
    with caplog.at_level(logging.WARNING):
        # Should NOT raise, but should log a warning
        _validate_bundle_for_route(bundle, "A")
        
    assert any("Route A validation warnings (non-blocking)" in record.message for record in caplog.records)
    assert any("Secciones faltantes" in record.message for record in caplog.records)


def test_route_b_validation_warns_with_missing_sections(caplog):
    """Route B validation logs a warning (non-blocking) when required sections are missing."""
    bundle = _make_bundle_with_sections("B", ["baseline_as_is"])
    
    with caplog.at_level(logging.WARNING):
        _validate_bundle_for_route(bundle, "B")
        
    assert any("Route B validation warnings (non-blocking)" in record.message for record in caplog.records)


def test_route_c_validation_warns_with_missing_sections(caplog):
    """Route C validation logs a warning (non-blocking) when required sections are missing."""
    bundle = _make_bundle_with_sections("C", ["new_capability"])
    
    with caplog.at_level(logging.WARNING):
        _validate_bundle_for_route(bundle, "C")
        
    assert any("Route C validation warnings (non-blocking)" in record.message for record in caplog.records)
