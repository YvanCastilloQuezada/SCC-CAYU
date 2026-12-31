"""End-to-End Test: World-Class Foundation Flow (Expedientes 70-73)."""
import pytest
from unittest.mock import MagicMock
from opc_agents.intake_gate import IntakeGate
from opc_agents.dossier_integrity_service import DossierIntegrityService
from opc_agents.dossier_validator import DossierValidator
from opc_agents.dossier_schemas import DossierType


def test_e2e_intake_to_sealed_dossier():
    """
    Flujo E2E Completo:
    1. Intake crudo es evaluado por el Gate.
    2. Gate aprueba el intake.
    3. Se crea un dossier estructurado.
    4. El dossier se sella criptográficamente.
    5. El dossier sellado se valida contra el esquema.
    """
    # 1. Setup: Mock del Analyzer para E2E determinista y rápido
    mock_analyzer = MagicMock()
    mock_analysis = MagicMock()
    mock_analysis.recommendation = 'PROCEED'
    mock_analysis.overall_clarity_score = 0.95
    mock_analysis.findings = []
    mock_analyzer.analyze_intake.return_value = mock_analysis
    
    gate = IntakeGate(mock_analyzer)
    
    # 2. Evaluar Intake
    raw_intake = "Sistema de gestión de expedientes técnicos con trazabilidad criptográfica y alta disponibilidad."
    gate_result = gate.evaluate(raw_intake)
    assert gate_result.approved is True, "El intake debe ser aprobado"
    
    # 3. Crear Dossier (simulando la salida de un generador)
    dossier = {
        'dossier_id': 'E2E-DOSSIER-001',
        'project_id': 'PRJ-E2E-001',
        'request_id': 'REQ-E2E-001',
        'route': 'A',
        'stage': 'PREPROJECT',
        'technical_description': 'Sistema de gestión integral de expedientes técnicos con trazabilidad criptográfica y alta disponibilidad garantizada.',
        'estimated_budget': 150000,
        'currency': 'PEN',
        'technical_risk': 'LOW',
        'market_risk': 'MEDIUM',
        'key_dependencies': ['PostgreSQL', 'Redis', 'External API'],
        'success_criteria': ['ROI > 15%', 'Latencia < 100ms', 'Disponibilidad 99.9%'],
        'created_at': '2026-12-31T12:00:00Z',
        'dossier_digest_sha256': 'a' * 64
    }
    
    # 4. Sellar el Dossier (Exp 70 + 73)
    integrity_service = DossierIntegrityService(operator_id='e2e:test:operator')
    seal = integrity_service.seal_dossier(dossier, 'PRJ-E2E-001')
    
    assert seal.dossier_id == 'E2E-DOSSIER-001'
    assert seal.sealed_by == 'e2e:test:operator'
    assert len(seal.content_digest_sha256) == 64
    assert len(seal.chain_digest_sha256) == 64
    assert seal.nonce is not None
    assert seal.sealed_at is not None
    
    # 5. Validar el Dossier (Exp 70)
    validator = DossierValidator()
    validation_result = validator.validate(dossier, DossierType.PREPROJECT)
    
    assert validation_result.is_valid is True, f"Validación falló: {validation_result.errors}"
    assert len(validation_result.errors) == 0


def test_e2e_tampered_dossier_detection():
    """
    Flujo E2E de Seguridad:
    1. Sellar un dossier válido.
    2. Intentar manipular el contenido.
    3. Verificar que el hash de contenido y la cadena cambian, detectando la manipulación.
    """
    dossier_original = {
        'dossier_id': 'E2E-TAMPER-001',
        'content': 'Original secure content'
    }
    
    service = DossierIntegrityService(operator_id='e2e:auditor')
    seal1 = service.seal_dossier(dossier_original, 'PRJ-TAMPER')
    
    # Manipular el contenido
    dossier_tampered = {
        'dossier_id': 'E2E-TAMPER-001',
        'content': 'TAMPERED MALICIOUS CONTENT'
    }
    
    seal2 = service.seal_dossier(dossier_tampered, 'PRJ-TAMPER', previous_dossier_id=seal1.dossier_id)
    
    # El hash de contenido DEBE ser diferente
    assert seal1.content_digest_sha256 != seal2.content_digest_sha256, "El hash de contenido debe cambiar al manipular"
    # La cadena criptográfica DEBE ser diferente
    assert seal1.chain_digest_sha256 != seal2.chain_digest_sha256, "La cadena debe romperse al manipular"
