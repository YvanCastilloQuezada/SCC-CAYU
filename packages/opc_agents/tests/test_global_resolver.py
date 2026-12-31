"""
Pruebas del Resolvedor Global (Prioridad 3)
Valida la detección de anomalías usando list_transitions (API real).
"""
import pytest
from opc_agents.global_resolver import GlobalResolver, AnomalyType

class MockGovernanceStore:
    """Mock que simula list_transitions con diferentes escenarios."""
    
    def __init__(self, transitions=None):
        self.transitions = transitions or []
    
    def list_transitions(self, *, credential: str, project_id: str):
        return tuple(self.transitions)

@pytest.fixture
def empty_store():
    """Store sin transiciones."""
    return MockGovernanceStore([])

@pytest.fixture
def resolver_empty(empty_store):
    return GlobalResolver(governance_store=empty_store)

@pytest.fixture
def resolver_with_rejected():
    """Store con una transición REJECTED."""
    store = MockGovernanceStore([
        {
            "route": "A",
            "stage": 1,
            "decision": "REJECTED",
            "dossier_digest_sha256": "a" * 64,
            "project_id": "PRJ-001"
        }
    ])
    return GlobalResolver(governance_store=store)

@pytest.fixture
def resolver_with_valid():
    """Store con una transición APPROVED válida."""
    store = MockGovernanceStore([
        {
            "route": "A",
            "stage": 1,
            "decision": "APPROVED",
            "dossier_digest_sha256": "b" * 64,
            "project_id": "PRJ-001"
        }
    ])
    return GlobalResolver(governance_store=store)

@pytest.fixture
def resolver_with_conflict():
    """Store con decisiones contradictorias (APPROVED + REJECTED)."""
    store = MockGovernanceStore([
        {
            "route": "A",
            "stage": 1,
            "decision": "REJECTED",
            "dossier_digest_sha256": "a" * 64,
            "project_id": "PRJ-001"
        },
        {
            "route": "A",
            "stage": 1,
            "decision": "APPROVED",
            "dossier_digest_sha256": "b" * 64,
            "project_id": "PRJ-001"
        }
    ])
    return GlobalResolver(governance_store=store)

@pytest.fixture
def resolver_with_missing_digest():
    """Store con transición pero sin hash válido."""
    store = MockGovernanceStore([
        {
            "route": "A",
            "stage": 1,
            "decision": "APPROVED",
            "dossier_digest_sha256": "",  # Hash vacío
            "project_id": "PRJ-001"
        }
    ])
    return GlobalResolver(governance_store=store)

def test_detect_missing_evidence_no_state(resolver_empty):
    """Debe reportar ausencia de evidencia si no hay transiciones."""
    reports = resolver_empty.scan_project("A", "PRJ-001", 1)
    
    missing_reports = [r for r in reports if r.anomaly_type == AnomalyType.MISSING_EVIDENCE]
    assert len(missing_reports) == 1
    assert missing_reports[0].severity == "BLOCKING"
    assert "No existe estado registrado" in missing_reports[0].description

def test_detect_missing_evidence_no_digest(resolver_with_missing_digest):
    """Debe reportar ausencia de hash si el dossier_digest_sha256 está vacío."""
    reports = resolver_with_missing_digest.scan_project("A", "PRJ-001", 1)
    
    missing_reports = [r for r in reports if r.anomaly_type == AnomalyType.MISSING_EVIDENCE]
    assert len(missing_reports) == 1
    assert "carece de hash de dossier válido" in missing_reports[0].description

def test_detect_decision_conflict_rejected(resolver_with_rejected):
    """Debe bloquear el avance si la decisión fue REJECTED."""
    reports = resolver_with_rejected.scan_project("A", "PRJ-001", 1)
    
    conflict_reports = [r for r in reports if r.anomaly_type == AnomalyType.DECISION_CONFLICT]
    assert len(conflict_reports) == 1
    assert conflict_reports[0].severity == "BLOCKING"
    assert "decisión de no-aceptación" in conflict_reports[0].description

def test_detect_decision_conflict_contradictory(resolver_with_conflict):
    """Debe detectar decisiones contradictorias (APPROVED + REJECTED)."""
    reports = resolver_with_conflict.scan_project("A", "PRJ-001", 1)
    
    conflict_reports = [r for r in reports if r.anomaly_type == AnomalyType.DECISION_CONFLICT]
    assert len(conflict_reports) == 1
    assert "decisiones contradictorias" in conflict_reports[0].description

def test_clean_scan_passes(resolver_with_valid):
    """No debe reportar anomalías si el estado es válido y aprobado."""
    reports = resolver_with_valid.scan_project("A", "PRJ-001", 1)
    assert len(reports) == 0, f"Se esperaban 0 reportes, pero se encontraron: {reports}"
