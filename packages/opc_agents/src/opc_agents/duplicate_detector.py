"""
Detector de Duplicidad de Requisitos (Endurecido v2)

Utiliza heurísticas de normalización de texto (incluyendo acentos) 
y coincidencia de IDs para identificar requisitos redundantes.
"""
import re
import unicodedata
from typing import List, Dict, Any
from dataclasses import dataclass

@dataclass(frozen=True)
class DuplicateFinding:
    req_id_1: str
    req_id_2: str
    similarity_score: float
    reason: str

class DuplicateDetector:
    """Motor de detección de duplicidad semántica y estructural."""
    
    @staticmethod
    def _normalize_text(text: str) -> str:
        """Normaliza texto: minúsculas, sin acentos, sin puntuación, sin espacios extra."""
        if not text:
            return ""
        # Normalizar acentos (ñ → n, é → e, etc.)
        text = unicodedata.normalize('NFKD', text)
        text = ''.join(c for c in text if not unicodedata.combining(c))
        text = text.lower()
        # Quitar puntuación
        text = re.sub(r'[^\w\s]', '', text)
        # Normalizar espacios
        return " ".join(text.split())

    @staticmethod
    def find_duplicates(requirements: List[Dict[str, Any]]) -> List[DuplicateFinding]:
        """Analiza requisitos en busca de IDs o descripciones duplicadas."""
        findings = []
        seen_ids = {}
        normalized_descriptions = []

        for req in requirements:
            req_id = req.get("requirement_id", "UNKNOWN")
            desc = req.get("description", "")
            norm_desc = DuplicateDetector._normalize_text(desc)

            # 1. Detección de ID duplicado exacto
            if req_id in seen_ids:
                findings.append(DuplicateFinding(
                    req_id_1=seen_ids[req_id],
                    req_id_2=req_id,
                    similarity_score=1.0,
                    reason=f"ID de requisito duplicado exactamente: '{req_id}'"
                ))
            else:
                seen_ids[req_id] = req_id

            # 2. Detección de descripción duplicada tras normalización completa
            for prev_req_id, prev_norm_desc in normalized_descriptions:
                if norm_desc and prev_norm_desc and norm_desc == prev_norm_desc:
                    findings.append(DuplicateFinding(
                        req_id_1=prev_req_id,
                        req_id_2=req_id,
                        similarity_score=1.0,
                        reason="Descripción del requisito idéntica tras normalización"
                    ))
            
            normalized_descriptions.append((req_id, norm_desc))

        return findings
