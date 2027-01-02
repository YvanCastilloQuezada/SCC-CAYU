"""
Pruebas de Reaperturas Controladas (Pilar 3 del Resolvedor Global)
Valida la lógica de validación y construcción de solicitudes de reapertura.
"""
import pytest
from opc_agents.global_resolver import (
    GlobalResolver, AnomalyType, ResolverError, ReopeningRequest
)

class MockGovernanceStore:
    """Mock que simula list_transitions y commit_transition."""
    
    def __init__(self, transitions=None):
        self.transitions = transitions or []
        self.committed = []
    
    def list_transitions(self, *, credential: str, project_id: str):
        return tuple(self.transitions)
    
    def commit_transition(self, **kwargs):
        self.committed.append(kwargs)
        return {"status": "committed", "transition_id": kwargs.get("transition_id")}

@pytest.fixture
def store_with_rejected():
    """Store con una fase cerrada con REJECTED."""
    return MockGovernanceStore([
        {
            "route": "A",
            "stage": 1,
            "decision": "REJECTED",
            "dossier_digest_sha256": "a" * 64,
            "project_id": "PRJ-001"
        }
    ])

@pytest.fixture
def store_with_approved():
    """Store con una fase cerrada con APPROVED (cambio de opinión)."""
    return MockGovernanceStore([
        {
            "route": "A",
            "stage": 1,
            "decision": "APPROVED",
            "dossier_digest_sha256": "b" * 64,
            "project_id": "PRJ-001"
        }
    ])

@pytest.fixture
def store_with_reopened():
    """Store con una fase ya reabierta."""
    return MockGovernanceStore([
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
            "decision": "REOPENED",
            "dossier_digest_sha256": "c" * 64,
            "project_id": "PRJ-001"
        }
    ])

@pytest.fixture
def empty_store():
    """Store sin transiciones."""
    return MockGovernanceStore([])

def test_request_reopening_valid_rejected(store_with_rejected):
    """Debe permitir solicitar reapertura de una fase con REJECTED."""
    resolver = GlobalResolver(governance_store=store_with_rejected)
    
    request = resolver.request_reopening(
        route="A",
        project_id="PRJ-001",
        stage=1,
        reason="El usuario corrigió el artefacto",
        authorized_by="human:owner",
        credential="human:owner"
    )
    
    assert isinstance(request, ReopeningRequest)
    assert request.route == "A"
    assert request.project_id == "PRJ-001"
    assert request.stage == 1
    assert request.previous_decision == "REJECTED"
    assert request.reopening_id.startswith("REOPEN-A-PRJ-001-1-")
    assert len(request.audit_digest_sha256) == 64

def test_request_reopening_valid_approved(store_with_approved):
    """Debe permitir solicitar reapertura de una fase con APPROVED (cambio de opinión)."""
    resolver = GlobalResolver(governance_store=store_with_approved)
    
    request = resolver.request_reopening(
        route="A",
        project_id="PRJ-001",
        stage=1,
        reason="El usuario cambió de opinión",
        authorized_by="human:owner",
        credential="human:owner"
    )
    
    assert request.previous_decision == "APPROVED"
    assert "cambió de opinión" in request.reason

def test_request_reopening_fails_no_history(empty_store):
    """Debe fallar si la fase no tiene historial."""
    resolver = GlobalResolver(governance_store=empty_store)
    
    with pytest.raises(ResolverError, match="no existe historial"):
        resolver.request_reopening(
            route="A",
            project_id="PRJ-001",
            stage=1,
            reason="Test",
            authorized_by="human:owner",
            credential="human:owner"
        )

def test_request_reopening_fails_already_reopened(store_with_reopened):
    """Debe fallar si la fase ya está reabierta."""
    resolver = GlobalResolver(governance_store=store_with_reopened)
    
    with pytest.raises(ResolverError, match="REOPENED"):
        resolver.request_reopening(
            route="A",
            project_id="PRJ-001",
            stage=1,
            reason="Test",
            authorized_by="human:owner",
            credential="human:owner"
        )

def test_request_reopening_fails_empty_reason(store_with_rejected):
    """Debe fallar si la razón está vacía."""
    resolver = GlobalResolver(governance_store=store_with_rejected)
    
    with pytest.raises(ResolverError, match="razón.*vacía"):
        resolver.request_reopening(
            route="A",
            project_id="PRJ-001",
            stage=1,
            reason="",
            authorized_by="human:owner",
            credential="human:owner"
        )

def test_request_reopening_fails_empty_authorized(store_with_rejected):
    """Debe fallar si el autorizado está vacío."""
    resolver = GlobalResolver(governance_store=store_with_rejected)
    
    with pytest.raises(ResolverError, match="autorizado.*vacío"):
        resolver.request_reopening(
            route="A",
            project_id="PRJ-001",
            stage=1,
            reason="Test",
            authorized_by="",
            credential="human:owner"
        )

def test_execute_reopening_commits_to_store(store_with_rejected):
    """Debe registrar la reapertura en el governance_store."""
    resolver = GlobalResolver(governance_store=store_with_rejected)
    
    request = resolver.request_reopening(
        route="A",
        project_id="PRJ-001",
        stage=1,
        reason="El usuario corrigió el artefacto",
        authorized_by="human:owner",
        credential="human:owner"
    )
    
    result = resolver.execute_reopening(request)
    
    assert result["status"] == "REOPENED"
    assert result["reopening_id"] == request.reopening_id
    assert result["previous_decision"] == "REJECTED"
    assert len(store_with_rejected.committed) == 1
    
    # Verificar que se llamó a commit_transition con los parámetros correctos
    committed = store_with_rejected.committed[0]
    assert committed["route"] == "A"
    assert committed["project_id"] == "PRJ-001"
    assert committed["stage"] == 1
    assert committed["review"]["decision"] == "REOPENED"
    assert committed["dossier"]["type"] == "REOPENING_REQUEST"

def test_reopened_phase_no_longer_shows_conflict(store_with_reopened):
    """Una fase reabierta no debe mostrar conflictos de decisión."""
    resolver = GlobalResolver(governance_store=store_with_reopened)
    
    reports = resolver.scan_project("A", "PRJ-001", 1)
    
    conflict_reports = [r for r in reports if r.anomaly_type == AnomalyType.DECISION_CONFLICT]
    assert len(conflict_reports) == 0, \
        f"Una fase reabierta no debe mostrar conflictos, pero se encontró: {conflict_reports}"
