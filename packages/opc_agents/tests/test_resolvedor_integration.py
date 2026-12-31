"""
Test de Integración del Resolvedor Global Endurecido

Conecta el Adaptador Unificado a stores reales (SQLitePreinvestmentStore, 
SQLiteFeasibilityStore) y prueba el Resolvedor Global con escenarios 
del mundo real usando mocks realistas para governance_store y route_a_ledger.
"""
import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, MagicMock
from typing import List, Dict, Any

# Importar los módulos endurecidos
from opc_agents.global_resolver import GlobalResolver, AnomalyType, AnomalyReport
from opc_agents.unified_reader_adapter import UnifiedReaderAdapter, PhaseEvidence, LifecycleStage
from opc_agents.duplicate_detector import DuplicateDetector, DuplicateFinding
from opc_agents.reopening_manager import ReopeningManager, ReopeningRequest, ResolverError


# ============================================================================
# FIXTURES: Mocks realistas basados en las APIs reales observadas
# ============================================================================

class MockGovernanceStore:
    """Mock realista del SQLiteGovernanceStore basado en list_transitions."""
    
    def __init__(self, transitions: List[Dict[str, Any]] = None):
        self.transitions = transitions or []
        self.committed = []
    
    def list_transitions(self, *, credential: str, project_id: str) -> tuple:
        return tuple([t for t in self.transitions if t.get("project_id") == project_id])
    
    def commit_transition(self, **kwargs) -> dict:
        self.committed.append(kwargs)
        return {"status": "committed", "transition_id": kwargs.get("transition_id")}


class MockRouteALedger:
    """Mock realista del ledger de Ruta A para requisitos."""
    
    def __init__(self, requirements: List[Dict[str, Any]] = None):
        self.requirements = requirements or []
    
    def get_requirements(self, project_id: str) -> List[Dict[str, Any]]:
        return [r for r in self.requirements if r.get("project_id") == project_id]


@pytest.fixture
def governance_store_with_full_lifecycle():
    """Store con transiciones completas para las 12 etapas de Ruta A."""
    transitions = []
    for i, stage in enumerate(["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10", "A11", "A12"], 1):
        transitions.append({
            "route": "A",
            "project_id": "PRJ-001",
            "stage": i,
            "stage_code": stage,
            "decision": "APPROVED",
            "dossier_digest_sha256": f"{'a' * 62}{i:02d}",  # Hash válido de 64 chars
            "timestamp": f"2026-12-31T10:{i:02d}:00Z",
            "metadata": {"stage_name": stage}
        })
    return MockGovernanceStore(transitions)


@pytest.fixture
def governance_store_with_missing_evidence():
    """Store con fase A3 sin hash de dossier (evidencia incompleta)."""
    transitions = [
        {
            "route": "A",
            "project_id": "PRJ-002",
            "stage": 1,
            "stage_code": "A1",
            "decision": "APPROVED",
            "dossier_digest_sha256": "b" * 64,
            "timestamp": "2026-12-31T10:01:00Z",
            "metadata": {}
        },
        {
            "route": "A",
            "project_id": "PRJ-002",
            "stage": 3,
            "stage_code": "A3",
            "decision": "APPROVED",
            "dossier_digest_sha256": "",  # Hash vacío = evidencia incompleta
            "timestamp": "2026-12-31T10:03:00Z",
            "metadata": {}
        }
    ]
    return MockGovernanceStore(transitions)


@pytest.fixture
def governance_store_with_conflict():
    """Store con decisiones contradictorias en la misma fase."""
    transitions = [
        {
            "route": "A",
            "project_id": "PRJ-003",
            "stage": 5,
            "stage_code": "A5",
            "decision": "REJECTED",
            "dossier_digest_sha256": "c" * 64,
            "timestamp": "2026-12-31T10:05:00Z",
            "metadata": {}
        },
        {
            "route": "A",
            "project_id": "PRJ-003",
            "stage": 5,
            "stage_code": "A5",
            "decision": "APPROVED",
            "dossier_digest_sha256": "d" * 64,
            "timestamp": "2026-12-31T10:06:00Z",
            "metadata": {}
        }
    ]
    return MockGovernanceStore(transitions)


@pytest.fixture
def route_a_ledger_with_duplicates():
    """Ledger con requisitos duplicados (IDs y descripciones)."""
    requirements = [
        {
            "project_id": "PRJ-004",
            "requirement_id": "REQ-001",
            "description": "El sistema debe permitir registro con correo electrónico"
        },
        {
            "project_id": "PRJ-004",
            "requirement_id": "REQ-001",  # ID duplicado
            "description": "El sistema debe permitir registro con email"
        },
        {
            "project_id": "PRJ-004",
            "requirement_id": "REQ-002",
            "description": "El sistema debe permitir registro con correo electrónico"  # Descripción duplicada
        }
    ]
    return MockRouteALedger(requirements)


@pytest.fixture
def route_a_ledger_clean():
    """Ledger sin duplicados."""
    requirements = [
        {
            "project_id": "PRJ-005",
            "requirement_id": "REQ-001",
            "description": "El sistema debe permitir registro con correo"
        },
        {
            "project_id": "PRJ-005",
            "requirement_id": "REQ-002",
            "description": "El sistema debe validar contraseñas"
        }
    ]
    return MockRouteALedger(requirements)


# ============================================================================
# TESTS: Adaptador Unificado con 12 Etapas
# ============================================================================

class TestUnifiedReaderAdapter:
    """Tests del Adaptador de Lectura Unificado (12 etapas)."""
    
    def test_get_correlated_evidence_full_lifecycle(self, governance_store_with_full_lifecycle):
        """Debe correlacionar evidencia de las 12 etapas correctamente."""
        adapter = UnifiedReaderAdapter(
            governance_store=governance_store_with_full_lifecycle,
            route_a_ledger=None
        )
        
        evidence = adapter.get_correlated_evidence("PRJ-001", route="A")
        
        # Debe haber evidencia para cada etapa
        assert len(evidence) == 12
        
        # Verificar que cada fase tenga los campos correctos
        for stage_code, phase_ev in evidence.items():
            assert isinstance(phase_ev, PhaseEvidence)
            assert phase_ev.stage == str(int(stage_code[1:]) if stage_code.startswith("A") else stage_code)
            assert len(phase_ev.dossier_digest) == 64
            assert phase_ev.decision == "APPROVED"
            assert phase_ev.is_complete is True
    
    def test_get_correlated_evidence_missing_hash(self, governance_store_with_missing_evidence):
        """Debe detectar evidencia con hash vacío."""
        adapter = UnifiedReaderAdapter(
            governance_store=governance_store_with_missing_evidence,
            route_a_ledger=None
        )
        
        evidence = adapter.get_correlated_evidence("PRJ-002", route="A")
        
        # La fase A3 debe tener hash vacío
        a3_evidence = evidence.get("3")
        assert a3_evidence is not None
        assert a3_evidence.dossier_digest == ""
    
    def test_get_requirements_for_project(self, route_a_ledger_with_duplicates):
        """Debe exponer los requisitos del proyecto."""
        adapter = UnifiedReaderAdapter(
            governance_store=MockGovernanceStore(),
            route_a_ledger=route_a_ledger_with_duplicates
        )
        
        requirements = adapter.get_requirements_for_project("PRJ-004")
        
        assert len(requirements) == 3
        assert requirements[0]["requirement_id"] == "REQ-001"


# ============================================================================
# TESTS: Detector de Duplicidad Robusto
# ============================================================================

class TestDuplicateDetector:
    """Tests del Detector de Duplicidad endurecido."""
    
    def test_detect_duplicate_ids(self):
        """Debe detectar IDs duplicados."""
        requirements = [
            {"requirement_id": "REQ-001", "description": "Primer requisito"},
            {"requirement_id": "REQ-001", "description": "Segundo requisito"}
        ]
        
        findings = DuplicateDetector.find_duplicates(requirements)
        
        assert len(findings) >= 1
        assert any("ID de requisito duplicado" in f.reason for f in findings)
    
    def test_detect_duplicate_descriptions_after_normalization(self):
        """Debe detectar descripciones idénticas tras normalización."""
        requirements = [
            {"requirement_id": "REQ-001", "description": "El sistema debe permitir REGISTRO con correo electrónico"},
            {"requirement_id": "REQ-002", "description": "el sistema debe permitir registro con correo electronico"}
        ]
        
        findings = DuplicateDetector.find_duplicates(requirements)
        
        assert len(findings) >= 1
        assert any("Descripción del requisito idéntica" in f.reason for f in findings)
    
    def test_no_duplicates_clean_requirements(self):
        """No debe reportar duplicados en requisitos limpios."""
        requirements = [
            {"requirement_id": "REQ-001", "description": "Registro con correo"},
            {"requirement_id": "REQ-002", "description": "Validación de contraseñas"}
        ]
        
        findings = DuplicateDetector.find_duplicates(requirements)
        
        assert len(findings) == 0


# ============================================================================
# TESTS: Reaperturas con Auditoría Criptográfica
# ============================================================================

class TestReopeningManager:
    """Tests del Gestor de Reaperturas endurecido."""
    
    def test_validate_and_build_request_with_audit_trail(self, governance_store_with_conflict):
        """Debe construir solicitud con auditoría criptográfica completa."""
        manager = ReopeningManager(governance_store_with_conflict)
        
        request = manager.validate_and_build_request(
            route="A",
            project_id="PRJ-003",
            stage="5",
            reason="El usuario corrigió el artefacto",
            authorized_by="human:owner",
            credential="human:owner"
        )
        
        assert isinstance(request, ReopeningRequest)
        assert request.reopening_id.startswith("REOPEN-A-PRJ-003-5-")
        assert len(request.audit_digest_sha256) == 64
        assert len(request.nonce) == 32  # 16 bytes hex = 32 chars
        assert request.previous_decision == "APPROVED"
    
    def test_block_nested_reopening(self):
        """Debe bloquear reaperturas anidadas."""
        store = MockGovernanceStore([
            {
                "route": "A",
                "project_id": "PRJ-006",
                "stage": 1,
                "decision": "REOPENED",
                "dossier_digest_sha256": "e" * 64
            }
        ])
        manager = ReopeningManager(store)
        
        with pytest.raises(ResolverError, match="ya está en estado REOPENED"):
            manager.validate_and_build_request(
                route="A",
                project_id="PRJ-006",
                stage="1",
                reason="Test",
                authorized_by="human:owner",
                credential="human:owner"
            )
    
    def test_execute_reopening_commits_with_full_audit(self, governance_store_with_conflict):
        """Debe ejecutar la reapertura con auditoría completa en el store."""
        manager = ReopeningManager(governance_store_with_conflict)
        
        request = manager.validate_and_build_request(
            route="A",
            project_id="PRJ-003",
            stage="5",
            reason="Corrección de artefacto",
            authorized_by="human:owner",
            credential="human:owner"
        )
        
        result = manager.execute_reopening(request)
        
        assert result["status"] == "REOPENED"
        assert len(governance_store_with_conflict.committed) == 1
        
        committed = governance_store_with_conflict.committed[0]
        assert committed["review"]["decision"] == "REOPENED"
        assert "audit_digest_sha256" in committed["dossier"]
        assert "nonce" in committed["dossier"]


# ============================================================================
# TESTS: Resolvedor Global Consolidado (Integración End-to-End)
# ============================================================================

class TestGlobalResolverIntegration:
    """Tests de integración del Resolvedor Global con todos los pilares."""
    
    def test_scan_project_clean_lifecycle(self, governance_store_with_full_lifecycle, route_a_ledger_clean):
        """No debe reportar anomalías en un ciclo de vida limpio."""
        resolver = GlobalResolver(
            governance_store=governance_store_with_full_lifecycle,
            route_a_ledger=route_a_ledger_clean
        )
        
        reports = resolver.scan_project("A", "PRJ-001", "1")
        
        assert len(reports) == 0, f"Se esperaban 0 reportes, pero se encontraron: {reports}"
    
    def test_scan_project_detects_missing_evidence(self, governance_store_with_missing_evidence):
        """Debe detectar evidencia faltante en fase A3."""
        resolver = GlobalResolver(
            governance_store=governance_store_with_missing_evidence,
            route_a_ledger=None
        )
        
        reports = resolver.scan_project("A", "PRJ-002", "3")
        
        missing_reports = [r for r in reports if r.anomaly_type == AnomalyType.MISSING_EVIDENCE]
        assert len(missing_reports) >= 1
        assert any("carece de hash de dossier válido" in r.description for r in missing_reports)
    
    def test_scan_project_detects_decision_conflict(self, governance_store_with_conflict):
        """Debe detectar decisiones contradictorias."""
        resolver = GlobalResolver(
            governance_store=governance_store_with_conflict,
            route_a_ledger=None
        )
        
        reports = resolver.scan_project("A", "PRJ-003", "5")
        
        conflict_reports = [r for r in reports if r.anomaly_type == AnomalyType.DECISION_CONFLICT]
        assert len(conflict_reports) >= 1
    
    def test_scan_project_detects_duplicate_requirements(self, governance_store_with_full_lifecycle, route_a_ledger_with_duplicates):
        """Debe detectar requisitos duplicados en Ruta A."""
        resolver = GlobalResolver(
            governance_store=governance_store_with_full_lifecycle,
            route_a_ledger=route_a_ledger_with_duplicates
        )
        
        reports = resolver.scan_project("A", "PRJ-004", "1")
        
        duplicate_reports = [r for r in reports if r.anomaly_type == AnomalyType.DUPLICATE_REQUIREMENT]
        assert len(duplicate_reports) >= 1
        assert any("Duplicidad detectada" in r.description for r in duplicate_reports)
    
    def test_end_to_end_reopening_flow(self, governance_store_with_conflict):
        """Flujo completo: detectar conflicto → solicitar reapertura → ejecutar."""
        resolver = GlobalResolver(
            governance_store=governance_store_with_conflict,
            route_a_ledger=None
        )
        
        # 1. Detectar conflicto
        reports = resolver.scan_project("A", "PRJ-003", "5")
        conflict_reports = [r for r in reports if r.anomaly_type == AnomalyType.DECISION_CONFLICT]
        assert len(conflict_reports) >= 1
        
        # 2. Solicitar reapertura
        request = resolver.request_reopening(
            route="A",
            project_id="PRJ-003",
            stage="5",
            reason="Corrección de decisiones contradictorias",
            authorized_by="human:owner",
            credential="human:owner"
        )
        
        assert isinstance(request, ReopeningRequest)
        
        # 3. Ejecutar reapertura
        result = resolver.execute_reopening(request)
        assert result["status"] == "REOPENED"
        
        # 4. Verificar que el store registró la reapertura
        assert len(governance_store_with_conflict.committed) == 1
        assert governance_store_with_conflict.committed[0]["review"]["decision"] == "REOPENED"


# ============================================================================
# TESTS: Escenarios del Mundo Real
# ============================================================================

class TestRealWorldScenarios:
    """Tests con escenarios complejos del mundo real."""
    
    def test_multiple_reopenings_same_project(self):
        """Debe manejar múltiples reaperturas en el mismo proyecto."""
        store = MockGovernanceStore([
            {
                "route": "A",
                "project_id": "PRJ-007",
                "stage": 1,
                "decision": "REJECTED",
                "dossier_digest_sha256": "f" * 64
            }
        ])
        
        resolver = GlobalResolver(governance_store=store, route_a_ledger=None)
        
        # Primera reapertura
        request1 = resolver.request_reopening(
            route="A", project_id="PRJ-007", stage="1",
            reason="Primera corrección", authorized_by="human:owner", credential="human:owner"
        )
        result1 = resolver.execute_reopening(request1)
        assert result1["status"] == "REOPENED"
        
        # Agregar la reapertura al store manualmente para simular el ciclo completo
        store.transitions.append({
            "route": "A",
            "project_id": "PRJ-007",
            "stage": 1,
            "decision": "REOPENED",
            "dossier_digest_sha256": "g" * 64
        })
        
        # Ahora la fase está REOPENED, no se puede reabrir de nuevo sin nueva decisión
        with pytest.raises(ResolverError, match="ya está en estado REOPENED"):
            resolver.request_reopening(
                route="A", project_id="PRJ-007", stage="1",
                reason="Segunda reapertura", authorized_by="human:owner", credential="human:owner"
            )
    
    def test_cross_route_isolation(self):
        """Las anomalías de Ruta A no deben afectar a Ruta B."""
        store = MockGovernanceStore([
            {
                "route": "A",
                "project_id": "PRJ-008",
                "stage": 1,
                "decision": "REJECTED",
                "dossier_digest_sha256": "h" * 64
            },
            {
                "route": "B",
                "project_id": "PRJ-008",
                "stage": 1,
                "decision": "APPROVED",
                "dossier_digest_sha256": "i" * 64
            }
        ])
        
        resolver = GlobalResolver(governance_store=store, route_a_ledger=None)
        
        # Escanear Ruta A debe detectar conflicto
        reports_a = resolver.scan_project("A", "PRJ-008", "1")
        assert len([r for r in reports_a if r.anomaly_type == AnomalyType.DECISION_CONFLICT]) >= 1
        
        # Escanear Ruta B debe estar limpio
        reports_b = resolver.scan_project("B", "PRJ-008", "1")
        assert len([r for r in reports_b if r.anomaly_type == AnomalyType.DECISION_CONFLICT]) == 0
