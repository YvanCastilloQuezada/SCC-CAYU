"""
Analizador de Ambigüedad en el Intake (Pilar 2 del Resolvedor Global)

Usa DeepSeek R1 7B Q8 para analizar el texto del intake antes de generar
el expediente, detectando contradicciones lógicas, requisitos vagos y
suposiciones no validadas.
"""
import json
import httpx
from dataclasses import dataclass
from typing import List, Optional, Any
from enum import Enum

class AmbiguitySeverity(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    BLOCKING = "BLOCKING"

@dataclass(frozen=True)
class AmbiguityFinding:
    """Hallazgo de ambigüedad o contradicción en el intake."""
    category: str  # "CONTRADICTION", "VAGUE_REQUIREMENT", "UNVALIDATED_ASSUMPTION", "CIRCULAR_DEPENDENCY"
    severity: AmbiguitySeverity
    description: str
    affected_text: str
    suggestion: str

@dataclass(frozen=True)
class IntakeAnalysisResult:
    """Resultado completo del análisis de ambigüedad."""
    intake_text: str
    findings: List[AmbiguityFinding]
    overall_clarity_score: float  # 0.0 a 1.0
    recommendation: str  # "PROCEED", "REVISE", "BLOCK"
    reasoning_summary: str  # Resumen del pensamiento del modelo

class IntakeAnalyzer:
    """
    Analiza el texto del intake usando DeepSeek R1 7B Q8 para detectar
    ambigüedad, contradicciones y requisitos vagos.
    """
    
    def __init__(self, base_url: str = "http://127.0.0.1:11800/v1", 
                 model: str = "DeepSeek-R1-Distill-Qwen-7B-Q8_0.gguf",
                 timeout: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
    
    def analyze_intake(self, intake_text: str) -> IntakeAnalysisResult:
        """
        Analiza el texto del intake en busca de ambigüedad y contradicciones.
        
        Args:
            intake_text: Texto del intake a analizar
            
        Returns:
            IntakeAnalysisResult con los hallazgos y recomendación
            
        Raises:
            ConnectionError: Si no se puede conectar al servidor LLM
            ValueError: Si la respuesta del modelo no es válida
        """
        if not intake_text or not intake_text.strip():
            return IntakeAnalysisResult(
                intake_text=intake_text,
                findings=[],
                overall_clarity_score=1.0,
                recommendation="PROCEED",
                reasoning_summary="Intake vacío, no requiere análisis."
            )
        
        # Construir el prompt específico para detección de ambigüedad
        prompt = self._build_ambiguity_detection_prompt(intake_text)
        
        # Llamar al modelo
        response = self._call_llm(prompt)
        
        # Parsear la respuesta
        return self._parse_analysis_response(intake_text, response)
    
    def _build_ambiguity_detection_prompt(self, intake_text: str) -> str:
        """Construye el prompt específico para detectar ambigüedad."""
        return f"""Eres un Arquitecto de Software Senior especializado en análisis de requisitos.
Tu tarea es analizar el siguiente intake de proyecto y detectar problemas de ambigüedad, 
contradicciones lógicas, requisitos vagos o suposiciones no validadas.

INTAKE A ANALIZAR:
---
{intake_text}
---

INSTRUCCIONES:
1. Analiza cuidadosamente cada requisito y su relación con los demás.
2. Identifica cualquier contradicción lógica (ej: "debe ser rápido" vs "debe procesar millones de registros en tiempo real").
3. Detecta requisitos vagos que no puedan ser validados objetivamente (ej: "debe ser fácil de usar").
4. Identifica suposiciones no validadas (ej: "los usuarios tendrán internet rápido").
5. Detecta dependencias circulares o imposibles.

FORMATO DE SALIDA (JSON estricto):
{{
  "findings": [
    {{
      "category": "CONTRADICTION|VAGUE_REQUIREMENT|UNVALIDATED_ASSUMPTION|CIRCULAR_DEPENDENCY",
      "severity": "LOW|MEDIUM|HIGH|BLOCKING",
      "description": "Descripción clara del problema encontrado",
      "affected_text": "Texto exacto del intake que contiene el problema",
      "suggestion": "Cómo resolver o clarificar este problema"
    }}
  ],
  "overall_clarity_score": 0.0 a 1.0 (donde 1.0 es perfectamente claro),
  "recommendation": "PROCEED|REVISE|BLOCK",
  "reasoning_summary": "Resumen breve de tu análisis (2-3 oraciones)"
}}

REGLAS:
- Si no encuentras problemas, devuelve "findings": [] y recommendation: "PROCEED".
- Si hay problemas BLOCKING, recommendation debe ser "BLOCK".
- Si hay problemas HIGH o MEDIUM, recommendation debe ser "REVISE".
- Sé específico y cita el texto exacto del intake en "affected_text".
- No inventes problemas que no existan en el texto.

Genera ÚNICAMENTE el JSON, sin texto adicional ni markdown."""
    
    def _call_llm(self, prompt: str) -> dict:
        """Llama al modelo DeepSeek R1 y retorna la respuesta completa."""
        url = f"{self.base_url}/chat/completions"
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.1,  # Baja temperatura para análisis determinista
            "max_tokens": 2048
        }
        
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, json=payload)
                response.raise_for_status()
                return response.json()
        except httpx.ConnectError as e:
            raise ConnectionError(
                f"No se pudo conectar al servidor LLM en {self.base_url}. "
                f"¿Está corriendo DeepSeek R1? Error: {str(e)}"
            )
        except httpx.HTTPError as e:
            raise ConnectionError(f"Error HTTP al llamar al LLM: {str(e)}")
    
    def _parse_analysis_response(self, intake_text: str, response: dict) -> IntakeAnalysisResult:
        """Parsea la respuesta del modelo y construye el resultado."""
        try:
            # Extraer el contenido de la respuesta
            content = response["choices"][0]["message"]["content"]
            reasoning_content = response["choices"][0]["message"].get("reasoning_content", "")
            
            # Limpiar el contenido (quitar markdown si existe)
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            
            # Parsear JSON
            analysis_data = json.loads(content)
            
            # Construir los hallazgos
            findings = []
            for finding_data in analysis_data.get("findings", []):
                try:
                    severity = AmbiguitySeverity(finding_data["severity"])
                except ValueError:
                    severity = AmbiguitySeverity.MEDIUM
                
                findings.append(AmbiguityFinding(
                    category=finding_data["category"],
                    severity=severity,
                    description=finding_data["description"],
                    affected_text=finding_data["affected_text"],
                    suggestion=finding_data["suggestion"]
                ))
            
            # Construir el resultado
            return IntakeAnalysisResult(
                intake_text=intake_text,
                findings=findings,
                overall_clarity_score=float(analysis_data.get("overall_clarity_score", 0.5)),
                recommendation=analysis_data.get("recommendation", "REVISE"),
                reasoning_summary=analysis_data.get("reasoning_summary", reasoning_content[:200] if reasoning_content else "Análisis completado.")
            )
            
        except (KeyError, json.JSONDecodeError, ValueError) as e:
            raise ValueError(
                f"No se pudo parsear la respuesta del modelo como JSON válido. "
                f"Error: {str(e)}. Contenido recibido: {content[:200]}..."
            )
