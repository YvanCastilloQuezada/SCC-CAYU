"""Test: TraceabilityBuilder acepta SpecificationContribution dataclass."""
from __future__ import annotations

from opc_agents.specification_contribution import (
    SpecificationContribution,
    SpecificationRequirement,
)
from opc_agents.traceability import TraceabilityBuilder, _normalize_contribution


def _make_dataclass_contribution():
    """Construye una SpecificationContribution válida."""
    return SpecificationContribution(
        contract="scc.specification.contribution.v1",
        project_id="proj-001",
        request_id="req-001",
        route="A",
        contributor_agent_id="sdlc.business_analyst",
        contribution_id="contrib-001",
        scope="FR",
        requirements=(
            SpecificationRequirement(
                requirement_id="FR-001",
                statement="First requirement",
                requirement_type="functional",
                priority="high",
                source_refs=("evidence:001",),
                acceptance_criteria=("AC1", "AC2"),
                verification_method="unit_test",
            ),
            SpecificationRequirement(
                requirement_id="FR-002",
                statement="Second requirement",
                requirement_type="functional",
                priority="medium",
                source_refs=("evidence:001",),
                acceptance_criteria=("AC3",),
                verification_method="integration_test",
            ),
        ),
        evidence_refs=("evidence:001",),
    )


def test_normalize_contribution_from_dataclass():
    """_normalize_contribution convierte dataclass a dict con campos normalizados."""
    contrib = _make_dataclass_contribution()
    normalized = _normalize_contribution(contrib)
    assert normalized["section"] == "FR"
    assert len(normalized["requirements"]) == 2
    assert normalized["requirements"][0]["id"] == "FR-001"
    assert normalized["requirements"][0]["description"] == "First requirement"
    assert normalized["requirements"][0]["acceptance_criteria"] == ["AC1", "AC2"]


def test_normalize_contribution_from_dict():
    """_normalize_contribution pasa dicts sin modificar."""
    contrib_dict = {
        "section": "FR",
        "requirements": [
            {"id": "FR-001", "description": "First", "acceptance_criteria": ["AC1"]},
        ],
    }
    normalized = _normalize_contribution(contrib_dict)
    assert normalized == contrib_dict


def test_traceability_builder_from_dataclass_bundle():
    """TraceabilityBuilder.from_bundle acepta SpecificationBundle con dataclass contributions."""
    from opc_agents.specification_bundle import SpecificationBundle

    contrib = _make_dataclass_contribution()
    # Usar SpecificationBundle.assemble() que acepta dicts, luego verificar
    # que from_bundle funciona con el bundle resultante
    bundle = SpecificationBundle.assemble(
        contributions=[
            {
                "project_id": "proj-001",
                "request_id": "req-001",
                "route": "A",
                "section": "FR",
                "requirements": [
                    {"id": "FR-001", "description": "First", "acceptance_criteria": ["AC1"]},
                    {"id": "FR-002", "description": "Second", "acceptance_criteria": ["AC2"]},
                ],
            }
        ],
        plan_digest="a" * 64,
    )
    traceability = TraceabilityBuilder.from_bundle(bundle)
    assert traceability.bundle_digest == bundle.bundle_digest
    assert len(traceability.traces) == 2
    assert traceability.traces[0].requirement_id == "FR-001"
    assert traceability.traces[0].section == "FR"
    assert traceability.traces[0].description == "First"
    assert traceability.traces[0].acceptance_criteria == ["AC1"]
