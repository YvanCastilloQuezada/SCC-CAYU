"""Pruebas de adaptadores Ruta B y C."""

import pytest
from opc_agents.specification_bundle import SpecificationBundle
from opc_agents.route_b_adapter import RouteBAdapter, ROUTE_B_REQUIRED_SECTIONS
from opc_agents.route_c_adapter import RouteCAdapter, ROUTE_C_REQUIRED_SECTIONS


# ===== HELPERS =====

def _make_route_b_bundle(sections=None, project_id="proj-1", request_id="req-1"):
    """Helper para crear bundles de Ruta B."""
    if sections is None:
        sections = list(ROUTE_B_REQUIRED_SECTIONS)
    
    contributions = []
    for i, section in enumerate(sections):
        reqs = [{"id": f"{section.upper()}-001", "description": f"Req de {section}"}]
        contributions.append({
            "project_id": project_id,
            "request_id": request_id,
            "route": "B",
            "section": section,
            "agent": f"agent-{i}",
            "requirements": reqs,
        })
    
    return SpecificationBundle.assemble(contributions, plan_digest="test-b-123")


def _make_route_c_bundle(sections=None, project_id="proj-1", request_id="req-1"):
    """Helper para crear bundles de Ruta C."""
    if sections is None:
        sections = list(ROUTE_C_REQUIRED_SECTIONS)
    
    contributions = []
    for i, section in enumerate(sections):
        reqs = [{"id": f"{section.upper()}-001", "description": f"Req de {section}"}]
        workstream = "NEW" if "new" in section else "EXISTING" if "existing" in section else "SHARED"
        contributions.append({
            "project_id": project_id,
            "request_id": request_id,
            "route": "C",
            "section": section,
            "agent": f"agent-{i}",
            "workstream": workstream,
            "requirements": reqs,
        })
    
    return SpecificationBundle.assemble(contributions, plan_digest="test-c-123")


# ===== RUTA B =====

def test_route_b_valid_bundle():
    """Bundle completo de Ruta B pasa validación."""
    bundle = _make_route_b_bundle()
    adapter = RouteBAdapter()
    result = adapter.validate(bundle)
    
    assert result.is_valid
    assert result.route == "B"
    assert len(result.validation_errors) == 0
    assert result.baseline_modules_count > 0
    assert result.impact_items_count > 0
    assert result.migration_steps_count > 0


def test_route_b_reject_wrong_route():
    """Rechaza bundle de ruta incorrecta."""
    bundle = _make_route_b_bundle()
    # Forzar ruta incorrecta reconstruyendo
    contributions = []
    for c in bundle.contributions:
        c_copy = dict(c)
        c_copy["route"] = "A"
        contributions.append(c_copy)
    
    bad_bundle = SpecificationBundle.assemble(contributions, plan_digest="test")
    adapter = RouteBAdapter()
    result = adapter.validate(bad_bundle)
    
    assert not result.is_valid
    assert any("Ruta incorrecta" in e for e in result.validation_errors)


def test_route_b_reject_missing_sections():
    """Rechaza bundle con secciones faltantes."""
    bundle = _make_route_b_bundle(sections=["baseline_as_is", "impact_analysis"])
    adapter = RouteBAdapter()
    result = adapter.validate(bundle)
    
    assert not result.is_valid
    assert len(result.missing_sections) > 0


def test_route_b_extract_baseline_modules():
    """Extrae módulos del baseline AS-IS."""
    bundle = _make_route_b_bundle()
    adapter = RouteBAdapter()
    modules = adapter.extract_baseline_modules(bundle)
    
    assert len(modules) > 0
    assert modules[0]["id"] == "BASELINE_AS_IS-001"


def test_route_b_generate_b1_evidence():
    """Genera evidencia válida para fase B1."""
    bundle = _make_route_b_bundle()
    adapter = RouteBAdapter()
    evidence = adapter.generate_b1_evidence(bundle)
    
    assert evidence["phase"] == "B1"
    assert evidence["project_id"] == "proj-1"
    assert evidence["route"] == "B"
    assert evidence["status"] == "READY"


# ===== RUTA C =====

def test_route_c_valid_bundle():
    """Bundle completo de Ruta C pasa validación."""
    bundle = _make_route_c_bundle()
    adapter = RouteCAdapter()
    result = adapter.validate(bundle)
    
    assert result.is_valid
    assert result.route == "C"
    assert len(result.validation_errors) == 0
    assert len(result.workstreams_defined) > 0
    assert result.interfaces_count > 0


def test_route_c_reject_wrong_route():
    """Rechaza bundle de ruta incorrecta."""
    contributions = []
    for section in ROUTE_C_REQUIRED_SECTIONS:
        contributions.append({
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",  # Incorrecta
            "section": section,
            "agent": "agent",
            "workstream": "NEW",
            "requirements": [{"id": f"{section}-001", "description": "req"}],
        })
    
    bundle = SpecificationBundle.assemble(contributions, plan_digest="test")
    adapter = RouteCAdapter()
    result = adapter.validate(bundle)
    
    assert not result.is_valid
    assert any("Ruta incorrecta" in e for e in result.validation_errors)


def test_route_c_reject_missing_sections():
    """Rechaza bundle con secciones faltantes."""
    bundle = _make_route_c_bundle(sections=["new_capability", "existing_assets"])
    adapter = RouteCAdapter()
    result = adapter.validate(bundle)
    
    assert not result.is_valid
    assert len(result.missing_sections) > 0


def test_route_c_extract_by_workstream():
    """Extrae contribuciones por workstream."""
    bundle = _make_route_c_bundle()
    adapter = RouteCAdapter()
    
    new_items = adapter.extract_by_workstream(bundle, "NEW")
    existing_items = adapter.extract_by_workstream(bundle, "EXISTING")
    shared_items = adapter.extract_by_workstream(bundle, "SHARED")
    
    assert len(new_items) > 0
    assert len(existing_items) > 0
    assert len(shared_items) > 0


def test_route_c_reject_invalid_workstream():
    """Rechaza workstream inválido."""
    adapter = RouteCAdapter()
    
    with pytest.raises(ValueError, match="Workstream inválido"):
        adapter.extract_by_workstream(
            _make_route_c_bundle(), "INVALID"
        )


def test_route_c_generate_c1_evidence():
    """Genera evidencia válida para fase C1."""
    bundle = _make_route_c_bundle()
    adapter = RouteCAdapter()
    evidence = adapter.generate_c1_evidence(bundle)
    
    assert evidence["phase"] == "C1"
    assert evidence["project_id"] == "proj-1"
    assert evidence["route"] == "C"
    assert evidence["status"] == "READY"
    assert len(evidence["workstreams"]) > 0
