"""
Tests de Integración: SQLiteUnifiedAdapter + IntakeGate
"""
import pytest
import tempfile
import sqlite3
from pathlib import Path
from unittest.mock import Mock, patch

from opc_agents.sqlite_unified_adapter import SQLiteUnifiedAdapter
from opc_agents.intake_gate import IntakeGate, IntakeGateResult
from opc_agents.intake_analyzer import IntakeAnalyzer, IntakeAnalysisResult, AmbiguityFinding, AmbiguitySeverity


class TestSQLiteUnifiedAdapter:
    def teardown_method(self):
        if hasattr(self, "adapter") and self.adapter:
            self.adapter.conn.close()

    """Tests del adaptador SQLite real."""
    
    @pytest.fixture
    def temp_db(self, tmp_path):
        """Crea una base de datos temporal con schema real."""
        db_path = tmp_path / "test_scc.db"
        conn = sqlite3.connect(str(db_path))
        
        # Crear tablas reales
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

            CREATE TABLE route_a_stage4_dossiers (
                dossier_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                stage INTEGER NOT NULL,
                digest_sha256 TEXT NOT NULL,
                content_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
        """)
        
        # Insertar datos de prueba
        conn.execute("""
            INSERT INTO route_a_stage2_dossiers 
            (dossier_id, project_id, request_id, stage, digest_sha256, content_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, ("DOSSIER-001", "PRJ-TEST-001", "REQ-001", 2, "a" * 64, '{"title": "Test Dossier"}', "2026-12-31T10:00:00Z"))
        
        conn.execute("""
            INSERT INTO route_a_stage2_reviews
            (review_id, dossier_id, project_id, request_id, dossier_digest_sha256, review_digest_sha256, content_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, ("REVIEW-001", "DOSSIER-001", "PRJ-TEST-001", "REQ-001", "a" * 64, "b" * 64, '{"decision": "APPROVED"}', "2026-12-31T10:05:00Z"))
        
        conn.execute("""
            INSERT INTO route_a_stage4_dossiers
            (dossier_id, project_id, request_id, stage, digest_sha256, content_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, ("DOSSIER-002", "PRJ-TEST-001", "REQ-001", 4, "c" * 64, '{"title": "Feasibility Dossier"}', "2026-12-31T11:00:00Z"))
        
        conn.commit()
        conn.close()
        
        return str(db_path)
    
    def test_get_full_history_reads_real_sqlite(self, temp_db):
        """Debe leer historial completo desde SQLite real."""
        adapter = SQLiteUnifiedAdapter(temp_db)
        
        history = adapter.get_full_history("PRJ-TEST-001", route="A")
        
        # Debe tener evidencia para Stage 2 y Stage 4
        assert "2" in history
        assert "4" in history
        
        # Verificar Stage 2
        stage2 = history["2"]
        assert stage2.latest.dossier_digest == "a" * 64
        assert "APPROVED" in stage2.all_decisions
        assert stage2.latest.is_complete is True
        
        # Verificar Stage 4
        stage4 = history["4"]
        assert stage4.latest.dossier_digest == "c" * 64
        assert stage4.latest.is_complete is False
    
    def test_get_full_history_empty_project(self, temp_db):
        """Debe retornar historial vacío para proyecto inexistente."""
        adapter = SQLiteUnifiedAdapter(temp_db)
        
        history = adapter.get_full_history("PRJ-NONEXISTENT", route="A")
        
        assert len(history) == 0


class TestIntakeGate:
    """Tests del gate de intake con análisis de ambigüedad."""
    
    @pytest.fixture
    def mock_analyzer(self):
        """Analyzer mock para tests."""
        return Mock(spec=IntakeAnalyzer)
    
    def test_gate_approves_clean_intake(self, mock_analyzer):
        """Debe aprobar intake claro sin problemas."""
        # Mock analysis result
        mock_analysis = IntakeAnalysisResult(
            intake_text="Intake claro",
            findings=[],
            overall_clarity_score=0.95,
            recommendation="PROCEED",
            reasoning_summary="Sin problemas"
        )
        mock_analyzer.analyze_intake.return_value = mock_analysis
        
        gate = IntakeGate(mock_analyzer)
        result = gate.evaluate("Intake claro")
        
        assert result.approved is True
        assert "aprobado" in result.reason.lower()
        assert "sin problemas" in result.reason.lower()
    
    def test_gate_blocks_intake_with_blocking_issues(self, mock_analyzer):
        """Debe bloquear intake con problemas BLOCKING."""
        mock_analysis = IntakeAnalysisResult(
            intake_text="Intake ambiguo",
            findings=[
                AmbiguityFinding(
                    category="CONTRADICTION",
                    severity=AmbiguitySeverity.BLOCKING,
                    description="Contradicción crítica",
                    affected_text="texto contradictorio",
                    suggestion="Resolver contradicción"
                )
            ],
            overall_clarity_score=0.2,
            recommendation="BLOCK",
            reasoning_summary="Problemas críticos"
        )
        mock_analyzer.analyze_intake.return_value = mock_analysis
        
        gate = IntakeGate(mock_analyzer)
        result = gate.evaluate("Intake ambiguo")
        
        assert result.approved is False
        assert "bloqueado" in result.reason.lower()
    
    def test_gate_blocks_intake_with_high_severity(self, mock_analyzer):
        """Debe bloquear intake con problemas HIGH."""
        mock_analysis = IntakeAnalysisResult(
            intake_text="Intake con problemas altos",
            findings=[
                AmbiguityFinding(
                    category="VAGUE_REQUIREMENT",
                    severity=AmbiguitySeverity.HIGH,
                    description="Requisito muy vago",
                    affected_text="debe ser fácil",
                    suggestion="Especificar métricas"
                )
            ],
            overall_clarity_score=0.4,
            recommendation="REVISE",
            reasoning_summary="Problemas de alta severidad"
        )
        mock_analyzer.analyze_intake.return_value = mock_analysis
        
        gate = IntakeGate(mock_analyzer)
        result = gate.evaluate("Intake con problemas altos")
        
        assert result.approved is False
        assert "bloqueado" in result.reason.lower()
    
    def test_gate_approves_with_warnings_for_medium_issues(self, mock_analyzer):
        """Debe aprobar con advertencias si solo hay problemas MEDIUM."""
        mock_analysis = IntakeAnalysisResult(
            intake_text="Intake con problemas menores",
            findings=[
                AmbiguityFinding(
                    category="UNVALIDATED_ASSUMPTION",
                    severity=AmbiguitySeverity.MEDIUM,
                    description="Suposición no validada",
                    affected_text="asumimos que...",
                    suggestion="Validar suposición"
                )
            ],
            overall_clarity_score=0.7,
            recommendation="REVISE",
            reasoning_summary="Problemas menores"
        )
        mock_analyzer.analyze_intake.return_value = mock_analysis
        
        gate = IntakeGate(mock_analyzer)
        result = gate.evaluate("Intake con problemas menores")
        
        assert result.approved is True
        assert "advertencias" in result.reason.lower()
