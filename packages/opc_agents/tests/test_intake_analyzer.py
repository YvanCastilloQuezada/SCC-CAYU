"""
Pruebas del Analizador de Ambigüedad en el Intake (Pilar 2)
Usa mocks para simular respuestas del modelo sin depender del servidor real.
"""
import pytest
import json
from unittest.mock import Mock, patch
from opc_agents.intake_analyzer import (
    IntakeAnalyzer, IntakeAnalysisResult, AmbiguityFinding, AmbiguitySeverity
)

@pytest.fixture
def analyzer():
    """Analyzer con configuración de prueba."""
    return IntakeAnalyzer(
        base_url="http://mock-llm:11800/v1",
        model="mock-model",
        timeout=5.0
    )

def mock_llm_response(findings=None, clarity_score=0.8, recommendation="PROCEED"):
    """Crea una respuesta mock del LLM."""
    if findings is None:
        findings = []
    
    content = {
        "findings": findings,
        "overall_clarity_score": clarity_score,
        "recommendation": recommendation,
        "reasoning_summary": "Análisis completado exitosamente."
    }
    
    return {
        "choices": [
            {
                "message": {
                    "content": json.dumps(content),
                    "reasoning_content": "Pensamiento interno del modelo..."
                }
            }
        ]
    }

@patch('opc_agents.intake_analyzer.httpx.Client')
def test_analyze_clean_intake(mock_client_class, analyzer):
    """Debe analizar un intake claro sin hallazgos."""
    # Configurar mock
    mock_client = Mock()
    mock_response = Mock()
    mock_response.json.return_value = mock_llm_response(
        findings=[],
        clarity_score=0.95,
        recommendation="PROCEED"
    )
    mock_response.raise_for_status = Mock()
    mock_client.post.return_value = mock_response
    mock_client_class.return_value.__enter__.return_value = mock_client
    
    # Ejecutar análisis
    intake = "El sistema debe permitir registro con correo y contraseña. La contraseña debe tener mínimo 8 caracteres."
    result = analyzer.analyze_intake(intake)
    
    # Verificar resultado
    assert isinstance(result, IntakeAnalysisResult)
    assert len(result.findings) == 0
    assert result.overall_clarity_score == 0.95
    assert result.recommendation == "PROCEED"

@patch('opc_agents.intake_analyzer.httpx.Client')
def test_analyze_intake_with_contradiction(mock_client_class, analyzer):
    """Debe detectar una contradicción lógica."""
    # Configurar mock con una contradicción
    mock_client = Mock()
    mock_response = Mock()
    mock_response.json.return_value = mock_llm_response(
        findings=[
            {
                "category": "CONTRADICTION",
                "severity": "HIGH",
                "description": "Requisitos contradictorios sobre el tiempo de respuesta",
                "affected_text": "debe procesar millones de registros en tiempo real",
                "suggestion": "Definir métricas específicas de tiempo de respuesta"
            }
        ],
        clarity_score=0.4,
        recommendation="REVISE"
    )
    mock_response.raise_for_status = Mock()
    mock_client.post.return_value = mock_response
    mock_client_class.return_value.__enter__.return_value = mock_client
    
    # Ejecutar análisis
    intake = "El sistema debe ser rápido y debe procesar millones de registros en tiempo real."
    result = analyzer.analyze_intake(intake)
    
    # Verificar resultado
    assert len(result.findings) == 1
    assert result.findings[0].category == "CONTRADICTION"
    assert result.findings[0].severity == AmbiguitySeverity.HIGH
    assert result.recommendation == "REVISE"
    assert result.overall_clarity_score == 0.4

@patch('opc_agents.intake_analyzer.httpx.Client')
def test_analyze_intake_with_blocking_issue(mock_client_class, analyzer):
    """Debe bloquear si hay un problema BLOCKING."""
    # Configurar mock con un problema BLOCKING
    mock_client = Mock()
    mock_response = Mock()
    mock_response.json.return_value = mock_llm_response(
        findings=[
            {
                "category": "UNVALIDATED_ASSUMPTION",
                "severity": "BLOCKING",
                "description": "Asume conectividad permanente sin fallback",
                "affected_text": "el sistema debe estar siempre disponible",
                "suggestion": "Definir estrategia de fallback y tolerancia a fallos"
            }
        ],
        clarity_score=0.2,
        recommendation="BLOCK"
    )
    mock_response.raise_for_status = Mock()
    mock_client.post.return_value = mock_response
    mock_client_class.return_value.__enter__.return_value = mock_client
    
    # Ejecutar análisis
    intake = "El sistema debe estar siempre disponible sin interrupciones."
    result = analyzer.analyze_intake(intake)
    
    # Verificar resultado
    assert len(result.findings) == 1
    assert result.findings[0].severity == AmbiguitySeverity.BLOCKING
    assert result.recommendation == "BLOCK"

def test_analyze_empty_intake(analyzer):
    """Debe manejar un intake vacío sin llamar al LLM."""
    result = analyzer.analyze_intake("")
    
    assert len(result.findings) == 0
    assert result.overall_clarity_score == 1.0
    assert result.recommendation == "PROCEED"

@patch('opc_agents.intake_analyzer.httpx.Client')
def test_analyze_connection_error(mock_client_class, analyzer):
    """Debe manejar errores de conexión al LLM."""
    import httpx
    
    # Configurar mock para lanzar error de conexión
    mock_client = Mock()
    mock_client.post.side_effect = httpx.ConnectError("Connection refused")
    mock_client_class.return_value.__enter__.return_value = mock_client
    
    # Ejecutar análisis y verificar que lanza ConnectionError
    with pytest.raises(ConnectionError, match="No se pudo conectar"):
        analyzer.analyze_intake("Texto de prueba")

@patch('opc_agents.intake_analyzer.httpx.Client')
def test_analyze_invalid_json_response(mock_client_class, analyzer):
    """Debe manejar respuestas JSON inválidas del LLM."""
    # Configurar mock con respuesta JSON inválida
    mock_client = Mock()
    mock_response = Mock()
    mock_response.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": "Esto no es JSON válido",
                    "reasoning_content": ""
                }
            }
        ]
    }
    mock_response.raise_for_status = Mock()
    mock_client.post.return_value = mock_response
    mock_client_class.return_value.__enter__.return_value = mock_client
    
    # Ejecutar análisis y verificar que lanza ValueError
    with pytest.raises(ValueError, match="No se pudo parsear"):
        analyzer.analyze_intake("Texto de prueba")
