"""
IntakeAnalyzer instrumentado con OpenTelemetry.

Envuelve las operaciones críticas en spans para trazabilidad.
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import hashlib
from opentelemetry import trace

from opc_agents.telemetry.tracer import get_tracer

# Obtener tracer para este módulo
tracer = get_tracer("intake-analyzer")

class AmbiguitySeverity(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    BLOCKING = "BLOCKING"

@dataclass(frozen=True)
class AmbiguityFinding:
    category: str
    severity: AmbiguitySeverity
    description: str
    affected_text: str
    suggestion: str

@dataclass(frozen=True)
class IntakeAnalysisResult:
    intake_text: str
    findings: List[AmbiguityFinding]
    overall_clarity_score: float
    recommendation: str  # PROCEED, REVISE, BLOCK
    reasoning_summary: str

class IntakeAnalyzer:
    """
    Analizador de intakes con instrumentación de trazas.
    
    Detecta ambigüedad, contradicciones y requisitos vagos en el texto de intake.
    """
    
    def __init__(self, base_url: str = "http://localhost:11800", model: str = "DeepSeek-R1"):
        self.base_url = base_url
        self.model = model
    
    @tracer.start_as_current_span("analyze_intake")
    def analyze_intake(self, intake_text: str) -> IntakeAnalysisResult:
        """
        Analiza el texto de intake para detectar problemas.
        
        Args:
            intake_text: Texto del intake a analizar
        
        Returns:
            IntakeAnalysisResult con findings y recomendación
        
        Example:
            >>> analyzer = IntakeAnalyzer()
            >>> result = analyzer.analyze_intake("The system must be fast")
            >>> print(result.recommendation)
            'REVISE'
        """
        # Obtener span actual para agregar atributos
        span = trace.get_current_span()
        
        # Agregar atributos del intake
        intake_hash = hashlib.sha256(intake_text.encode()).hexdigest()[:16]
        span.set_attribute("intake.length", len(intake_text))
        span.set_attribute("intake.hash", intake_hash)
        span.set_attribute("intake.model", self.model)
        
        # Span para la llamada al LLM
        with tracer.start_as_current_span("call_llm") as llm_span:
            llm_span.set_attribute("llm.base_url", self.base_url)
            llm_span.set_attribute("llm.model", self.model)
            
            # Simular llamada al LLM (en producción sería real)
            response = self._call_llm(intake_text)
            
            llm_span.set_attribute("llm.response_length", len(response))
        
        # Span para el parsing de la respuesta
        with tracer.start_as_current_span("parse_response") as parse_span:
            result = self._parse_analysis_response(intake_text, response)
            
            parse_span.set_attribute("analysis.findings_count", len(result.findings))
            parse_span.set_attribute("analysis.clarity_score", result.overall_clarity_score)
            parse_span.set_attribute("analysis.recommendation", result.recommendation)
        
        # Agregar atributos finales al span principal
        span.set_attribute("analysis.completed", True)
        
        return result
    
    def _call_llm(self, intake_text: str) -> Dict[str, Any]:
        """
        Llama al LLM para analizar el intake.
        
        En producción, esto haría una llamada HTTP al servidor de modelos.
        Para este ejemplo, retornamos una respuesta simulada.
        """
        # Simulación de respuesta del LLM
        return {
            "findings": [
                {
                    "category": "VAGUE_REQUIREMENT",
                    "severity": "MEDIUM",
                    "description": "Requisito demasiado vago",
                    "affected_text": "must be fast",
                    "suggestion": "Definir métricas específicas de rendimiento"
                }
            ],
            "clarity_score": 0.4,
            "recommendation": "REVISE",
            "reasoning": "El intake carece de especificidad"
        }
    
    def _parse_analysis_response(
        self,
        intake_text: str,
        response: Dict[str, Any]
    ) -> IntakeAnalysisResult:
        """
        Parsea la respuesta del LLM en un resultado estructurado.
        """
        findings = []
        for finding_data in response.get("findings", []):
            findings.append(AmbiguityFinding(
                category=finding_data["category"],
                severity=AmbiguitySeverity(finding_data["severity"]),
                description=finding_data["description"],
                affected_text=finding_data["affected_text"],
                suggestion=finding_data["suggestion"]
            ))
        
        return IntakeAnalysisResult(
            intake_text=intake_text,
            findings=findings,
            overall_clarity_score=response.get("clarity_score", 0.5),
            recommendation=response.get("recommendation", "REVISE"),
            reasoning_summary=response.get("reasoning", "")
        )
