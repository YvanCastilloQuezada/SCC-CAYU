import pytest
from opc_agents.specification_bundle import SpecificationBundle

def test_assemble_valid_contributions():
    """Ensamblaje exitoso con contribuciones válidas."""
    contributions = [
        {
            'project_id': 'proj-1',
            'request_id': 'req-1',
            'route': 'A',
            'section': 'functional',
            'agent': 'functional-specialist',
            'requirements': [{'id': 'FR-001', 'description': '...'}],
        },
        {
            'project_id': 'proj-1',
            'request_id': 'req-1',
            'route': 'A',
            'section': 'technical',
            'agent': 'technical-specialist',
            'requirements': [{'id': 'TR-001', 'description': '...'}],
        },
    ]
    
    bundle = SpecificationBundle.assemble(contributions, plan_digest='abc123')
    
    assert bundle.project_id == 'proj-1'
    assert bundle.route == 'A'
    assert len(bundle.contributions) == 2
    assert len(bundle.bundle_digest) == 64

def test_reject_duplicate_requirement_ids():
    """Rechaza contribuciones con IDs de requisitos duplicados."""
    contributions = [
        {
            'project_id': 'proj-1',
            'request_id': 'req-1',
            'route': 'A',
            'section': 'functional',
            'agent': 'agent-1',
            'requirements': [{'id': 'FR-001', 'description': '...'}],
        },
        {
            'project_id': 'proj-1',
            'request_id': 'req-1',
            'route': 'A',
            'section': 'technical',
            'agent': 'agent-2',
            'requirements': [{'id': 'FR-001', 'description': '...'}],  # Duplicado
        },
    ]
    
    with pytest.raises(ValueError, match="IDs de requisitos duplicados"):
        SpecificationBundle.assemble(contributions, plan_digest='abc123')

def test_reject_inconsistent_identities():
    """Rechaza contribuciones de diferentes proyectos/rutas."""
    contributions = [
        {
            'project_id': 'proj-1',
            'request_id': 'req-1',
            'route': 'A',
            'section': 'functional',
            'agent': 'agent-1',
            'requirements': [],
        },
        {
            'project_id': 'proj-2',  # Diferente proyecto
            'request_id': 'req-1',
            'route': 'A',
            'section': 'technical',
            'agent': 'agent-2',
            'requirements': [],
        },
    ]
    
    with pytest.raises(ValueError, match="identidades inconsistentes"):
        SpecificationBundle.assemble(contributions, plan_digest='abc123')
