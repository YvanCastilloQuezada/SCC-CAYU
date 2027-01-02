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
        'project_id': 'PRJ-TAMPER',
        'content': 'Original secure content'
    }

    service = DossierIntegrityService(operator_id='e2e:auditor')
    seal = service.seal_dossier(dossier_original, 'PRJ-TAMPER')

    # El contenido original debe verificar contra el sello conservado.
    assert service.verify_seal(dossier_original, seal) is True

    # Manipular el contenido después del sellado, sin generar un sello nuevo.
    dossier_tampered = {
        'dossier_id': 'E2E-TAMPER-001',
        'project_id': 'PRJ-TAMPER',
        'content': 'TAMPERED MALICIOUS CONTENT'
    }

    # La verificación debe detectar la alteración contra el sello original.
    assert service.verify_seal(dossier_tampered, seal) is False
    assert service.compute_content_digest(dossier_original) == seal.content_digest_sha256
    assert service.compute_content_digest(dossier_tampered) != seal.content_digest_sha256
