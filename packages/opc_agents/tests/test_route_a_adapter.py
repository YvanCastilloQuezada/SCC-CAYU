"""Pruebas del adaptador Ruta A."""

import pytest
from opc_agents.specification_bundle import SpecificationBundle
from opc_agents.route_a_adapter import RouteAAdapter, ROUTE_A_REQUIRED_SECTIONS
from opc_agents.specification_contribution import (
    SpecificationContribution, SpecificationRequirement,
    assemble_specification_bundle,
)


def _make_bundle(
    sections=None,
    route="A",
    project_id="proj-1",
    request_id="req-1",
):
    """Helper para crear bundles de prueba."""
    if sections is None:
        sections = list(ROUTE_A_REQUIRED_SECTIONS)
    
    contributions = []
    for i, section in enumerate(sections):
        contributions.append({
            "project_id": project_id,
            "request_id": request_id,
            "route": route,
            "section": section,
            "agent": f"agent-{i}",
            "requirements": [
                {
                    "id": f"{section.upper()}-001",
                    "description": f"Requisito de {section}",
                    "acceptance_criteria": [f"Criterio {section} 1"],
                }
            ],
        })
    
    return SpecificationBundle.assemble(contributions, plan_digest="test-plan-123")


def test_valid_route_a_bundle():
    """Bundle completo de Ruta A pasa validación."""
    bundle = _make_bundle()
    adapter = RouteAAdapter()
    result = adapter.validate(bundle)
    
    assert result.is_valid
    assert result.route == "A"
    assert len(result.validation_errors) == 0
    assert result.requirements_count == len(ROUTE_A_REQUIRED_SECTIONS)
    assert result.acceptance_criteria_count == len(ROUTE_A_REQUIRED_SECTIONS)


def test_reject_wrong_route():
    """Rechaza bundle de ruta incorrecta."""
    bundle = _make_bundle(route="B")
    adapter = RouteAAdapter()
    result = adapter.validate(bundle)
    
    assert not result.is_valid
    assert any("Ruta incorrecta" in e for e in result.validation_errors)


def test_reject_missing_sections():
    """Rechaza bundle con secciones faltantes."""
    bundle = _make_bundle(sections=["functional", "technical"])
    adapter = RouteAAdapter()
    result = adapter.validate(bundle)
    
    assert not result.is_valid
    assert len(result.missing_sections) > 0
    assert any("Secciones faltantes" in e for e in result.validation_errors)


def test_reject_empty_requirements_in_section():
    """Rechaza sección sin requisitos."""
    contributions = []
    for section in ROUTE_A_REQUIRED_SECTIONS:
        contributions.append({
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": section,
            "agent": "agent",
            "requirements": [],  # Vacío
        })
    
    bundle = SpecificationBundle.assemble(contributions, plan_digest="test")
    adapter = RouteAAdapter()
    result = adapter.validate(bundle)
    
    assert not result.is_valid
    assert any("no tiene requisitos" in e for e in result.validation_errors)


def test_reject_no_acceptance_criteria():
    """Rechaza bundle sin criterios de aceptación."""
    contributions = []
    for section in ROUTE_A_REQUIRED_SECTIONS:
        contributions.append({
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": section,
            "agent": "agent",
            "requirements": [
                {"id": f"{section}-001", "description": "req"}
                # Sin acceptance_criteria
            ],
        })
    
    bundle = SpecificationBundle.assemble(contributions, plan_digest="test")
    adapter = RouteAAdapter()
    result = adapter.validate(bundle)
    
    assert not result.is_valid
    assert any("criterios de aceptación" in e for e in result.validation_errors)


def test_extract_requirements_by_section():
    """Extrae requisitos organizados por sección."""
    bundle = _make_bundle(sections=["functional", "technical"])
    adapter = RouteAAdapter()
    by_section = adapter.extract_requirements_by_section(bundle)
    
    assert "functional" in by_section
    assert "technical" in by_section
    assert len(by_section["functional"]) == 1
    assert by_section["functional"][0]["id"] == "FUNCTIONAL-001"


def test_generate_a1_evidence():
    """Genera evidencia válida para fase A1."""
    bundle = _make_bundle()
    adapter = RouteAAdapter()
    evidence = adapter.generate_a1_evidence(bundle)
    
    assert evidence["phase"] == "A1"
    assert evidence["project_id"] == "proj-1"
    assert evidence["route"] == "A"
    assert evidence["status"] == "READY"
    assert evidence["bundle_digest"] == bundle.bundle_digest
    assert len(evidence["sections_received"]) == len(ROUTE_A_REQUIRED_SECTIONS)


def test_custom_required_sections():
    """Permite definir secciones requeridas personalizadas."""
    custom_sections = {"functional", "technical"}
    adapter = RouteAAdapter(required_sections=custom_sections)
    bundle = _make_bundle(sections=["functional", "technical"])
    result = adapter.validate(bundle)
    
    assert result.is_valid


def test_one_specialist_contribution_can_cover_all_route_a_sections_with_typed_requirements():
    requirements = tuple(
        SpecificationRequirement(
            requirement_id=f"REQ-{index:03d}",
            statement=f"Verifiable requirement for {section}.",
            requirement_type="FUNCTIONAL",
            priority="MUST",
            source_refs=("evidence:source-001",),
            acceptance_criteria=(f"Acceptance criterion for {section}.",),
            verification_method="Automated test",
            section_id=section,
        )
        for index, section in enumerate(sorted(ROUTE_A_REQUIRED_SECTIONS), start=1)
    )
    contribution = SpecificationContribution(
        contract=SpecificationContribution.CONTRACT,
        project_id="project-typed-sections",
        request_id="request-typed-sections",
        route="A",
        contributor_agent_id="sdlc.business_analyst",
        contribution_id="contribution:business-analysis",
        scope="Multi-section requirements contribution.",
        requirements=requirements,
        evidence_refs=("evidence:source-001",),
    )
    bundle = assemble_specification_bundle((contribution,))
    result = RouteAAdapter().validate(bundle)

    assert result.is_valid, result.validation_errors
    assert result.missing_sections == set()
    extracted = RouteAAdapter().extract_requirements_by_section(bundle)
    assert set(extracted) == ROUTE_A_REQUIRED_SECTIONS
    assert all(len(extracted[section]) == 1 for section in ROUTE_A_REQUIRED_SECTIONS)
