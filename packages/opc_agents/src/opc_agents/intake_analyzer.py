"""Cliente para análisis de intakes con DeepSeek R1."""
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum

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
    recommendation: str
    reasoning_summary: str

class IntakeAnalyzer:
    def __init__(self, base_url: str = "http://localhost:11800", model: str = "DeepSeek-R1"):
        self.base_url = base_url
        self.model = model

    def analyze_intake(self, intake_text: str) -> IntakeAnalysisResult:
        return IntakeAnalysisResult(
            intake_text=intake_text,
            findings=[],
            overall_clarity_score=0.8,
            recommendation="PROCEED",
            reasoning_summary="Mock analysis"
        )
