"""Gate de decisión que bloquea intakes ambiguos."""
from typing import Dict, Any
from opc_agents.intake_analyzer import IntakeAnalyzer, IntakeAnalysisResult

class IntakeGate:
    def __init__(self, analyzer: IntakeAnalyzer):
        self.analyzer = analyzer

    def evaluate(self, intake_text: str) -> Dict[str, Any]:
        result = self.analyzer.analyze_intake(intake_text)
        if result.recommendation == "BLOCK":
            return {"status": "BLOCKED", "reason": result.reasoning_summary, "findings": result.findings}
        return {"status": "APPROVED", "clarity_score": result.overall_clarity_score}
