"""
Resolvedor Global A/B/C (Endurecido v2 - Usa Historial Completo)

Orquesta la detección de anomalías, duplicidad, ambigüedad y reaperturas 
utilizando el historial completo de transiciones para detectar conflictos reales.
"""
from typing import Any, List, Optional
from dataclasses import dataclass
from enum import Enum

from opc_agents.unified_reader_adapter import UnifiedReaderAdapter, PhaseEvidence, PhaseHistory
from opc_agents.duplicate_detector import DuplicateDetector, DuplicateFinding
from opc_agents.reopening_manager import ReopeningManager, ReopeningRequest, ResolverError

class AnomalyType(Enum):
    MISSING_EVIDENCE = "MISSING_EVIDENCE"
    DUPLICATE_REQUIREMENT = "DUPLICATE_REQUIREMENT"
    DECISION_CONFLICT = "DECISION_CONFLICT"
    INTAKE_AMBIGUITY = "INTAKE_AMBIGUITY"
    UNAUTHORIZED_REOPENING = "UNAUTHORIZED_REOPENING"

@dataclass(frozen=True)
class AnomalyReport:
    anomaly_type: AnomalyType
    route: str
    project_id: str
    stage: Optional[str]
    description: str
    severity: str
    suggested_action: str

class GlobalResolver:
    """Motor central de resiliencia y gobernanza del ciclo de vida."""
    
    VALID_ACCEPTANCE_DECISIONS = {"APPROVED", "ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}
    REOPENING_DECISIONS = {"REOPENED"}
    
    def __init__(self, governance_store: Any, route_a_ledger: Optional[Any] = None):
        self.governance_store = governance_store
        self.route_a_ledger = route_a_ledger
        
        self.unified_reader = UnifiedReaderAdapter(governance_store, route_a_ledger)
        self.reopening_manager = ReopeningManager(governance_store)

    @staticmethod
    def _validate_inputs(route: str, project_id: str, target_stage: str) -> None:
        if not route or not isinstance(route, str):
            raise ValueError("route must be a non-empty string")
        if not project_id or not isinstance(project_id, str):
            raise ValueError("project_id must be a non-empty string")
        target_stage = str(target_stage) if not isinstance(target_stage, str) else target_stage
        if not target_stage:
            raise ValueError("target_stage must be a non-empty string")

    def scan_project(self, route: str, project_id: str, target_stage: str, 
                     credential: str = "system:resolver") -> List[AnomalyReport]:
        """Escanea el proyecto usando el historial COMPLETO de transiciones."""
        self._validate_inputs(route, project_id, target_stage)
        reports = []
        
        try:
            full_history = self.unified_reader.get_full_history(project_id, route)
            phase_history = full_history.get(str(target_stage))
            
            # 1. Detección de Ausencia de Evidencia
            if not phase_history:
                reports.append(AnomalyReport(
                    anomaly_type=AnomalyType.MISSING_EVIDENCE, route=route, project_id=project_id,
                    stage=target_stage, description=f"No existe estado registrado para la fase {target_stage}.",
                    severity="BLOCKING", suggested_action="Ejecutar la generación de evidencia para esta fase."
                ))
            elif not phase_history.latest.dossier_digest or len(phase_history.latest.dossier_digest) != 64:
                reports.append(AnomalyReport(
                    anomaly_type=AnomalyType.MISSING_EVIDENCE, route=route, project_id=project_id,
                    stage=target_stage, description=f"La fase {target_stage} carece de hash de dossier válido (64 chars).",
                    severity="HIGH", suggested_action="Re-generar el artefacto de la fase."
                ))
            
            # 2. Detección de Conflictos de Decisión (USANDO HISTORIAL COMPLETO)
            if phase_history:
                all_decisions = set(phase_history.all_decisions)
                last_decision = phase_history.latest.decision
                
                # Si la última decisión es REOPENED, no hay conflicto
                if last_decision not in self.REOPENING_DECISIONS:
                    has_rejection = bool(all_decisions - (self.VALID_ACCEPTANCE_DECISIONS | self.REOPENING_DECISIONS))
                    has_acceptance = bool(all_decisions & self.VALID_ACCEPTANCE_DECISIONS)
                    
                    if has_rejection and has_acceptance:
                        reports.append(AnomalyReport(
                            anomaly_type=AnomalyType.DECISION_CONFLICT, route=route, project_id=project_id,
                            stage=target_stage, 
                            description=f"Fase {target_stage} tiene decisiones contradictorias: {all_decisions}.",
                            severity="BLOCKING", suggested_action="Solicitar reapertura formal."
                        ))
                    elif has_rejection and not has_acceptance:
                        reports.append(AnomalyReport(
                            anomaly_type=AnomalyType.DECISION_CONFLICT, route=route, project_id=project_id,
                            stage=target_stage, 
                            description=f"Fase {target_stage} tiene decisión de no-aceptación: {last_decision}.",
                            severity="BLOCKING", suggested_action="Solicitar reapertura formal."
                        ))

            # 3. Detección de Duplicidad (Solo Ruta A)
            if route.upper() == "A" and self.route_a_ledger:
                requirements = self.unified_reader.get_requirements_for_project(project_id)
                duplicates = DuplicateDetector.find_duplicates(requirements)
                for dup in duplicates:
                    reports.append(AnomalyReport(
                        anomaly_type=AnomalyType.DUPLICATE_REQUIREMENT, route="A", project_id=project_id,
                        stage=None, description=f"Duplicidad detectada: {dup.req_id_1} y {dup.req_id_2}. Motivo: {dup.reason}",
                        severity="HIGH", suggested_action="Consolidar o renombrar los requisitos duplicados."
                    ))
                    
        except Exception as e:
            reports.append(AnomalyReport(
                anomaly_type=AnomalyType.MISSING_EVIDENCE, route=route, project_id=project_id,
                stage=target_stage, description=f"Error crítico al escanear el proyecto: {str(e)}",
                severity="BLOCKING", suggested_action="Revisar logs del sistema y la integridad del store."
            ))
            
        return reports

    def request_reopening(self, route: str, project_id: str, stage: str, 
                         reason: str, authorized_by: str, credential: str) -> ReopeningRequest:
        """Delega la validación y construcción segura al ReopeningManager."""
        return self.reopening_manager.validate_and_build_request(
            route, project_id, stage, reason, authorized_by, credential
        )

    def execute_reopening(self, request: ReopeningRequest) -> dict:
        """Ejecuta la reapertura validada."""
        return self.reopening_manager.execute_reopening(request)
