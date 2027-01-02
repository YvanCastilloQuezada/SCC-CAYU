"""
Test End-to-End Real: Flujo Completo SCC-CAYU

Demuestra el ciclo completo funcionando:
1. Intake → IntakeGate (análisis de ambigüedad)
2. Generación de Dossier de Anteproyecto
3. PreinvestmentGate (validación + sellado criptográfico)
4. Persistencia en SQLitePreinvestmentStore
5. Generación de Dossier de Factibilidad
6. FeasibilityGate (validación + sellado criptográfico)
7. Persistencia en SQLiteFeasibilityStore
8. SQLiteUnifiedAdapter lee el historial
9. GlobalResolver escanea anomalías
10. Verificación de integridad criptográfica
"""
import pytest
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import Mock
from datetime import datetime, timezone

from opc_agents.intake_analyzer import IntakeAnalyzer, IntakeAnalysisResult, AmbiguitySeverity
from opc_agents.intake_gate import IntakeGate
from opc_agents.dossier_schemas import DossierSchemaRegistry, DossierType
from opc_agents.dossier_validator import DossierValidator
from opc_agents.dossier_integrity_service import DossierIntegrityService
from opc_agents.preinvestment_gate import PreinvestmentGate
from opc_agents.feasibility_gate import FeasibilityGate
from opc_agents.sqlite_unified_adapter import SQLiteUnifiedAdapter
from opc_agents.global_resolver import GlobalResolver, AnomalyType
# Clase auxiliar MockGovernance para el test E2E
class MockGovernanceStoreE2E:
    """Mock del governance_store que simula list_transitions desde historial real."""
    
    def __init__(self, history: dict):
        self.history = history
    
    def list_transitions(self, *, credential: str, project_id: str):
        transitions = []
        for stage, phase_history in self.history.items():
            transitions.append({
                "route": "A",
                "project_id": project_id,
                "stage": int(stage),
                "decision": phase_history.latest.decision,
                "dossier_digest_sha256": phase_history.latest.dossier_digest,
                "timestamp": phase_history.latest.timestamp,
                "metadata": phase_history.latest.metadata
            })
        return tuple(transitions)


@pytest.fixture
def real_sqlite_db(tmp_path):
    """Crea una base de datos SQLite real con schema completo."""
    db_path = tmp_path / "scc_cayu_e2e.db"
    conn = sqlite3.connect(str(db_path))
    
    # Crear tablas reales del sistema
    conn.executescript("""
        CREATE TABLE route_a_stage2_dossiers (
            dossier_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            request_id TEXT NOT NULL,
            stage INTEGER NOT NULL,
            digest_sha256 TEXT NOT NULL,
            content_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        
        CREATE TABLE route_a_stage2_reviews (
            review_id TEXT PRIMARY KEY,
            dossier_id TEXT NOT NULL,
            project_id TEXT NOT NULL,
            request_id TEXT NOT NULL,
            dossier_digest_sha256 TEXT NOT NULL,
            review_digest_sha256 TEXT NOT NULL,
            content_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        
        CREATE TABLE route_a_stage4_dossiers (
            dossier_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            request_id TEXT NOT NULL,
            stage INTEGER NOT NULL,
            digest_sha256 TEXT NOT NULL,
            content_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        
        CREATE TABLE route_a_stage4_reviews (
            review_id TEXT PRIMARY KEY,
            dossier_id TEXT NOT NULL,
            project_id TEXT NOT NULL,
            request_id TEXT NOT NULL,
            dossier_digest_sha256 TEXT NOT NULL,
            review_digest_sha256 TEXT NOT NULL,
            content_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
    """)
    
    conn.commit()
    conn.close()
    
    return str(db_path)


@pytest.fixture
def mock_intake_analyzer():
    """Mock del IntakeAnalyzer que simula DeepSeek R1."""
    analyzer = Mock(spec=IntakeAnalyzer)
    
    # Simular análisis de intake claro
    clear_analysis = IntakeAnalysisResult(
        intake_text="Intake claro",
        findings=[],
        overall_clarity_score=0.95,
        recommendation="PROCEED",
        reasoning_summary="Intake sin ambigüedades"
    )
    analyzer.analyze_intake.return_value = clear_analysis
    
    return analyzer


class TestE2EFullFlow:
    """Test End-to-End del flujo completo SCC-CAYU."""
    
    def test_complete_flow_from_intake_to_feasibility(self, real_sqlite_db, mock_intake_analyzer):
        """
        Flujo completo E2E:
        Intake → IntakeGate → Preinvestment → SQLite → Feasibility → SQLite → Resolver
        """
        project_id = "PRJ-E2E-001"
        request_id = "REQ-E2E-001"
        
        # ========================================================================
        # PASO 1: Intake y Análisis de Ambigüedad
        # ========================================================================
        intake_text = """
        El sistema debe permitir a los usuarios registrarse con correo electrónico
        y verificar su identidad mediante un código OTP de 6 dígitos enviado por SMS.
        El código expira en 5 minutos. Además, debe registrar la dirección IP y la
        huella digital del navegador por seguridad.
        """
        
        intake_gate = IntakeGate(mock_intake_analyzer)
        intake_result = intake_gate.evaluate(intake_text)
        
        assert intake_result.approved is True, f"Intake rechazado: {intake_result.reason}"
        assert intake_result.analysis.overall_clarity_score >= 0.9
        
        # ========================================================================
        # PASO 2: Generación de Dossier de Anteproyecto
        # ========================================================================
        preproject_dossier = {
            "dossier_id": "PP-E2E-2026-001",
            "project_id": project_id,
            "request_id": request_id,
            "technical_description": "Sistema de autenticación seguro con registro por correo electrónico, verificación OTP vía SMS con expiración de 5 minutos, y registro de IP y huella digital del navegador para auditoría de seguridad.",
            "estimated_budget": 85000.00,
            "currency": "PEN",
            "technical_risk": "MEDIUM",
            "market_risk": "LOW",
            "key_dependencies": ["Proveedor de SMS (Twilio/AWS SNS)", "Servicio de caché Redis"],
            "success_criteria": [
                "Tiempo de entrega OTP < 30 segundos",
                "Tasa de éxito de verificación > 95%",
                "Cero brechas de seguridad en auditoría"
            ],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        # ========================================================================
        # PASO 3: PreinvestmentGate (Validación + Sellado Criptográfico)
        # ========================================================================
        integrity_service = DossierIntegrityService()
        preinvestment_gate = PreinvestmentGate(integrity_service=integrity_service)
        
        preinvestment_result = preinvestment_gate.evaluate(
            preproject_dossier, 
            project_id,
            previous_dossier_id=None
        )
        
        assert preinvestment_result.approved is True, f"Anteproyecto rechazado: {preinvestment_result.reason}"
        assert preinvestment_result.integrity_seal is not None
        assert len(preinvestment_result.integrity_seal.content_digest_sha256) == 64
        
        # ========================================================================
        # PASO 4: Persistencia en SQLitePreinvestmentStore
        # ========================================================================
        conn = sqlite3.connect(real_sqlite_db)
        
        # Insertar dossier de anteproyecto
        conn.execute("""
            INSERT INTO route_a_stage2_dossiers 
            (dossier_id, project_id, request_id, stage, digest_sha256, content_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            preinvestment_result.integrity_seal.dossier_id,
            project_id,
            request_id,
            2,
            preinvestment_result.integrity_seal.content_digest_sha256,
            '{"status": "approved", "seal": "valid"}',
            preinvestment_result.integrity_seal.sealed_at
        ))
        
        # Insertar review de anteproyecto
        conn.execute("""
            INSERT INTO route_a_stage2_reviews
            (review_id, dossier_id, project_id, request_id, dossier_digest_sha256, review_digest_sha256, content_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            f"REVIEW-{preinvestment_result.integrity_seal.dossier_id}",
            preinvestment_result.integrity_seal.dossier_id,
            project_id,
            request_id,
            preinvestment_result.integrity_seal.content_digest_sha256,
            "b" * 64,
            '{"decision": "APPROVED", "notes": "Anteproyecto viable"}',
            preinvestment_result.integrity_seal.sealed_at
        ))
        
        conn.commit()
        
        # ========================================================================
        # PASO 5: Generación de Dossier de Factibilidad
        # ========================================================================
        feasibility_dossier = {
            "dossier_id": "F-E2E-2026-001",
            "project_id": project_id,
            "pre_feasibility_dossier_id": "PF-E2E-2026-001",
            "detailed_financial_model": {
                "npv": 125000.00,
                "irr": 18.5,
                "payback_period": 2.8
            },
            "npv": 125000.00,
            "irr": 18.5,
            "payback_period_years": 2.8,
            "roi_percentage": 47.0,
            "legal_feasibility": {
                "status": "OK",
                "notes": "Cumple con Ley de Protección de Datos Personales",
                "compliance_score": 0.95
            },
            "technical_feasibility": {
                "status": "OK",
                "notes": "Tecnología probada, proveedores confiables",
                "risk_score": 0.15
            },
            "operational_feasibility": {
                "status": "OK",
                "notes": "Equipo capacitado, procesos definidos",
                "readiness_score": 0.90
            },
            "environmental_feasibility": {
                "status": "OK",
                "notes": "Sistema digital, impacto ambiental mínimo",
                "impact_score": 0.05
            },
            "final_recommendation": "APPROVED",
            "executive_summary": "El proyecto de sistema de autenticación es técnica, económica, legal y ambientalmente viable. El NPV positivo de S/. 125,000 y el IRR de 18.5% superan la tasa de descuento del 12%. El payback de 2.8 años es aceptable para el sector. Se recomienda proceder con la inversión según el plan establecido.",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        # ========================================================================
        # PASO 6: FeasibilityGate (Validación + Sellado Criptográfico)
        # ========================================================================
        feasibility_gate = FeasibilityGate(integrity_service=integrity_service)
        
        feasibility_result = feasibility_gate.evaluate(
            feasibility_dossier,
            project_id,
            previous_dossier_id=preinvestment_result.integrity_seal.dossier_id
        )
        
        assert feasibility_result.approved is True, f"Factibilidad rechazada: {feasibility_result.reason}"
        assert feasibility_result.integrity_seal is not None
        assert len(feasibility_result.integrity_seal.content_digest_sha256) == 64
        
        # Verificar que la cadena criptográfica avanzó
        assert feasibility_result.integrity_seal.chain_digest_sha256 != preinvestment_result.integrity_seal.chain_digest_sha256
        
        # ========================================================================
        # PASO 7: Persistencia en SQLiteFeasibilityStore
        # ========================================================================
        conn.execute("""
            INSERT INTO route_a_stage4_dossiers
            (dossier_id, project_id, request_id, stage, digest_sha256, content_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            feasibility_result.integrity_seal.dossier_id,
            project_id,
            request_id,
            4,
            feasibility_result.integrity_seal.content_digest_sha256,
            '{"status": "approved", "seal": "valid"}',
            feasibility_result.integrity_seal.sealed_at
        ))
        
        conn.execute("""
            INSERT INTO route_a_stage4_reviews
            (review_id, dossier_id, project_id, request_id, dossier_digest_sha256, review_digest_sha256, content_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            f"REVIEW-{feasibility_result.integrity_seal.dossier_id}",
            feasibility_result.integrity_seal.dossier_id,
            project_id,
            request_id,
            feasibility_result.integrity_seal.content_digest_sha256,
            "d" * 64,
            '{"decision": "APPROVED", "notes": "Factibilidad confirmada"}',
            feasibility_result.integrity_seal.sealed_at
        ))
        
        conn.commit()
        conn.close()
        
        # ========================================================================
        # PASO 8: SQLiteUnifiedAdapter lee el historial completo
        # ========================================================================
        adapter = SQLiteUnifiedAdapter(real_sqlite_db)
        history = adapter.get_full_history(project_id, route="A")
        
        # Verificar que hay evidencia para Stage 2 y Stage 4
        assert "2" in history, "No hay evidencia de Stage 2 (Anteproyecto)"
        assert "4" in history, "No hay evidencia de Stage 4 (Factibilidad)"
        
        # Verificar Stage 2
        stage2 = history["2"]
        assert stage2.latest.dossier_digest == preinvestment_result.integrity_seal.content_digest_sha256
        assert "APPROVED" in stage2.all_decisions
        assert stage2.latest.is_complete is True
        
        # Verificar Stage 4
        stage4 = history["4"]
        assert stage4.latest.dossier_digest == feasibility_result.integrity_seal.content_digest_sha256
        assert stage4.latest.is_complete is True  # Feasibility tiene reviews con decisión APPROVED
        
        # ========================================================================
        # PASO 9: GlobalResolver escanea anomalías
        # ========================================================================
        
        mock_governance = MockGovernanceStoreE2E(history)
        resolver = GlobalResolver(governance_store=mock_governance, route_a_ledger=None)
        
        # Escanear Stage 2 (Anteproyecto)
        reports_stage2 = resolver.scan_project("A", project_id, "2")
        assert len(reports_stage2) == 0, f"Anomalías inesperadas en Stage 2: {reports_stage2}"
        
        # Escanear Stage 4 (Factibilidad)
        reports_stage4 = resolver.scan_project("A", project_id, "4")
        # Puede haber advertencias pero no errores BLOCKING
        blocking_reports = [r for r in reports_stage4 if r.severity == "BLOCKING"]
        assert len(blocking_reports) == 0, f"Errores BLOCKING en Stage 4: {blocking_reports}"
        
        # ========================================================================
        # ========================================================================
        # PASO 10: Verificación de Integridad Criptográfica
        # ========================================================================
        # Verificar que los sellos son válidos
        is_valid_pre = integrity_service.verify_seal(
            preproject_dossier,
            preinvestment_result.integrity_seal,
            previous_chain_hash="ROOT"  # El anteproyecto es el primero
        )
        assert is_valid_pre is True, "Sello de anteproyecto inválido"
        
        is_valid_feas = integrity_service.verify_seal(
            feasibility_dossier,
            feasibility_result.integrity_seal,
            previous_chain_hash=preinvestment_result.integrity_seal.chain_digest_sha256  # Encadenado al anteproyecto
        )
        assert is_valid_feas is True, "Sello de factibilidad inválido"
        
        # ========================================================================
        # VERIFICACIÓN FINAL: Todo el flujo completado exitosamente
        # ========================================================================
        print("\n" + "="*80)
        print("✅ TEST E2E COMPLETADO EXITOSAMENTE")
        print("="*80)
        print(f"Proyecto: {project_id}")
        print(f"Intake Score: {intake_result.analysis.overall_clarity_score:.2f}")
        print(f"Anteproyecto: {preinvestment_result.integrity_seal.dossier_id}")
        print(f"  - Hash: {preinvestment_result.integrity_seal.content_digest_sha256[:16]}...")
        print(f"  - Chain: {preinvestment_result.integrity_seal.chain_digest_sha256[:16]}...")
        print(f"Factibilidad: {feasibility_result.integrity_seal.dossier_id}")
        print(f"  - Hash: {feasibility_result.integrity_seal.content_digest_sha256[:16]}...")
        print(f"  - Chain: {feasibility_result.integrity_seal.chain_digest_sha256[:16]}...")
        print(f"Historial SQLite: {len(history)} etapas registradas")
        print(f"Anomalías detectadas: {len(reports_stage2) + len(reports_stage4)}")
        print("="*80 + "\n")


class TestE2EWithAnomalies:
    """Tests E2E con escenarios de anomalías."""
    
    def test_e2e_blocks_ambiguous_intake(self, real_sqlite_db):
        """Debe bloquear el flujo completo si el intake es ambiguo."""
        # Mock que simula intake ambiguo
        analyzer = Mock(spec=IntakeAnalyzer)
        ambiguous_analysis = IntakeAnalysisResult(
            intake_text="Intake ambiguo",
            findings=[{
                "category": "CONTRADICTION",
                "severity": "BLOCKING",
                "description": "Requisitos contradictorios",
                "affected_text": "texto",
                "suggestion": "resolver"
            }],
            overall_clarity_score=0.3,
            recommendation="BLOCK",
            reasoning_summary="Contradicciones críticas"
        )
        analyzer.analyze_intake.return_value = ambiguous_analysis
        
        intake_gate = IntakeGate(analyzer)
        result = intake_gate.evaluate("Intake ambiguo")
        
        assert result.approved is False
        assert "bloqueado" in result.reason.lower()
        
        # El flujo no debe continuar si el intake es rechazado
        # (No se generan dossiers, no se persiste en SQLite)
    
    def test_e2e_blocks_invalid_preproject(self, real_sqlite_db):
        """Debe bloquear si el dossier de anteproyecto es inválido."""
        integrity_service = DossierIntegrityService()
        preinvestment_gate = PreinvestmentGate(integrity_service=integrity_service)
        
        # Dossier inválido (falta project_id)
        invalid_dossier = {
            "dossier_id": "PP-INVALID-001",
            # Falta project_id
            "technical_description": "Descripción",
            "estimated_budget": 100000.00,
            "currency": "PEN",
            "technical_risk": "LOW",
            "market_risk": "LOW",
            "key_dependencies": [],
            "success_criteria": ["C1", "C2", "C3"],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        result = preinvestment_gate.evaluate(invalid_dossier, "PRJ-001")
        
        assert result.approved is False
        assert result.integrity_seal is None  # No se sella si es inválido
        assert "rechazado" in result.reason.lower()
