"""
Adaptador de Lectura Unificado (Endurecido v2 - Preserva Historial)

Correlaciona la evidencia de las 12 fases del ciclo de vida (Ruta A) 
preservando el historial completo de decisiones para detectar conflictos.
"""
from typing import Any, List, Dict, Optional
from dataclasses import dataclass
from enum import Enum

class LifecycleStage(Enum):
    A1_INTAKE = "A1"
    A2_DISCOVERY = "A2"
    A3_PREINVESTMENT = "A3"
    A4_FEASIBILITY = "A4"
    A5_SCC_VERIFICATION = "A5"
    A6_BLUEPRINT = "A6"
    A7_UX_UI_ARCH = "A7"
    A8_SECURITY_INTEGRATION = "A8"
    A9_FORMAL_REVIEW = "A9"
    A10_BASELINE_SNAPSHOT = "A10"
    A11_QCID_VERIFICATION = "A11"
    A12_REPLANNING = "A12"

@dataclass(frozen=True)
class PhaseEvidence:
    """Evidencia inmutable de una fase específica."""
    stage: str
    dossier_digest: str
    decision: str
    timestamp: str
    metadata: Dict[str, Any]
    is_complete: bool

@dataclass(frozen=True)
class PhaseHistory:
    """Historial completo de una fase (última evidencia + todas las decisiones)."""
    latest: PhaseEvidence
    all_decisions: List[str]
    all_transitions: List[Dict[str, Any]]

class UnifiedReaderAdapter:
    """
    Abstrae la lectura de los múltiples stores y presenta una vista unificada 
    con historial completo para el Resolvedor Global.
    """
    def __init__(self, governance_store: Any, route_a_ledger: Any):
        self.governance_store = governance_store
        self.route_a_ledger = route_a_ledger

    def get_correlated_evidence(self, project_id: str, route: str = "A") -> Dict[str, PhaseEvidence]:
        """Retorna la última evidencia de cada fase (compatibilidad hacia atrás)."""
        history = self.get_full_history(project_id, route)
        return {stage: ph.latest for stage, ph in history.items()}

    def get_full_history(self, project_id: str, route: str = "A") -> Dict[str, PhaseHistory]:
        """
        Retorna el historial COMPLETO de cada fase, incluyendo todas las decisiones.
        Esto permite al Resolvedor detectar conflictos de decisión.
        """
        history_chain = {}
        
        try:
            transitions = self.governance_store.list_transitions(
                credential="system:unified_reader",
                project_id=project_id
            )
            
            # Agrupar transiciones por etapa
            stage_transitions = {}
            for t in transitions:
                if t.get("route", "").upper() == route.upper():
                    stage = str(t.get("stage", ""))
                    if stage not in stage_transitions:
                        stage_transitions[stage] = []
                    stage_transitions[stage].append(t)
            
            # Construir historial completo para cada etapa
            for stage, trans_list in stage_transitions.items():
                latest = trans_list[-1]
                all_decisions = [t.get("decision", "UNKNOWN") for t in trans_list]
                
                phase_evidence = PhaseEvidence(
                    stage=stage,
                    dossier_digest=latest.get("dossier_digest_sha256", ""),
                    decision=latest.get("decision", "UNKNOWN"),
                    timestamp=latest.get("timestamp", ""),
                    metadata=latest.get("metadata", {}),
                    is_complete=latest.get("decision") in {"APPROVED", "ACCEPTED", "ACCEPTED_WITH_CONDITIONS", "REOPENED"}
                )
                
                history_chain[stage] = PhaseHistory(
                    latest=phase_evidence,
                    all_decisions=all_decisions,
                    all_transitions=trans_list
                )
                
        except Exception as e:
            print(f"[UnifiedReaderAdapter] Error al correlacionar evidencia: {e}")
            
        return history_chain

    def get_requirements_for_project(self, project_id: str) -> List[Dict[str, Any]]:
        """Expone los requisitos normalizados para detección de duplicados."""
        try:
            if hasattr(self.route_a_ledger, 'get_requirements'):
                return self.route_a_ledger.get_requirements(project_id)
            return []
        except Exception:
            return []
