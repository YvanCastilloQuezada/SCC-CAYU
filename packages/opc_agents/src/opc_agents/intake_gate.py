"""
Gate de Intake con Análisis de Ambigüedad (Fase A1)

Integra el IntakeAnalyzer (DeepSeek R1) al flujo de la fase A1 para bloquear
intakes ambiguos antes de que se genere cualquier expediente.
"""
from typing import Any, Dict
from dataclasses import dataclass

from opc_agents.intake_analyzer import IntakeAnalyzer, IntakeAnalysisResult

@dataclass(frozen=True)
class IntakeGateResult:
    """Resultado del gate de intake."""
    approved: bool
    analysis: IntakeAnalysisResult
    reason: str

class IntakeGate:
    """
    Gate que analiza el intake usando DeepSeek R1 antes de permitir
    la generación del expediente. Bloquea intakes ambiguos o contradictorios.
    """
    
    def __init__(self, intake_analyzer: IntakeAnalyzer):
        self.analyzer = intake_analyzer
    
    def evaluate(self, intake_text: str) -> IntakeGateResult:
        """
        Evalúa el intake y decide si puede avanzar a la generación del expediente.
        
        Returns:
            IntakeGateResult con approved=True si el intake es claro,
            approved=False si hay problemas BLOCKING o HIGH.
        """
        # Analizar el intake
        analysis = self.analyzer.analyze_intake(intake_text)
        
        # Decidir si aprobar o bloquear
        if analysis.recommendation == "BLOCK":
            return IntakeGateResult(
                approved=False,
                analysis=analysis,
                reason=f"Intake bloqueado: {len(analysis.findings)} problemas críticos encontrados. Score: {analysis.overall_clarity_score:.2f}"
            )
        
        # Si hay problemas HIGH, también bloquear
        high_severity_findings = [f for f in analysis.findings if f.severity.value in {"HIGH", "BLOCKING"}]
        if high_severity_findings:
            return IntakeGateResult(
                approved=False,
                analysis=analysis,
                reason=f"Intake bloqueado: {len(high_severity_findings)} problemas de alta severidad encontrados."
            )
        
        # Si hay problemas MEDIUM, advertir pero permitir
        if analysis.recommendation == "REVISE":
            return IntakeGateResult(
                approved=True,  # Permitir pero con advertencia
                analysis=analysis,
                reason=f"Intake aprobado con advertencias: {len(analysis.findings)} problemas menores encontrados. Se recomienda revisar."
            )
        
        # Si no hay problemas, aprobar
        return IntakeGateResult(
            approved=True,
            analysis=analysis,
            reason=f"Intake aprobado: claridad {analysis.overall_clarity_score:.2f}. Sin problemas detectados."
        )
