"""
GlobalResolver instrumentado con OpenTelemetry.

Envuelve las operaciones críticas en spans para trazabilidad.
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
from opentelemetry import trace

from opc_agents.telemetry.tracer import get_tracer

# Obtener tracer para este módulo
tracer = get_tracer("global-resolver")

class AnomalyType(Enum):
    MISSING_EVIDENCE = "MISSING_EVIDENCE"
    DUPLICATE_REQUIREMENT = "DUPLICATE_REQUIREMENT"
    DECISION_CONFLICT = "DECISION_CONFLICT"
    INTAKE_AMBIGUITY = "INTAKE_AMBIGUITY"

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
    """
    Resolvedor global con instrumentación de trazas.
    
    Detecta anomalías en el ciclo de vida del proyecto.
    """
    
    def __init__(self, governance_store: Any, route_a_ledger: Optional[Any] = None):
        self.governance_store = governance_store
        self.route_a_ledger = route_a_ledger
    
    @tracer.start_as_current_span("resolve_project")
    def resolve_project(self, project_id: str, route: str = "A") -> List[AnomalyReport]:
        """
        Resuelve anomalías en el proyecto.
        
        Args:
            project_id: ID del proyecto
            route: Ruta del proyecto (A, B, C)
        
        Returns:
            Lista de AnomalyReport con anomalías detectadas
        
        Example:
            >>> resolver = GlobalResolver(governance_store, route_a_ledger)
            >>> anomalies = resolver.resolve_project("PRJ-001", "A")
            >>> print(len(anomalies))
            0
        """
        # Obtener span actual
        span = trace.get_current_span()
        span.set_attribute("project.id", project_id)
        span.set_attribute("project.route", route)
        
        anomalies = []
        
        # Span para validación de evidencia
        with tracer.start_as_current_span("validate_evidence") as evidence_span:
            evidence = self._validate_evidence(project_id, route)
            evidence_span.set_attribute("evidence.stages_checked", len(evidence))
            evidence_span.set_attribute("evidence.valid", all(evidence.values()))
            
            if not all(evidence.values()):
                anomalies.append(AnomalyReport(
                    anomaly_type=AnomalyType.MISSING_EVIDENCE,
                    route=route,
                    project_id=project_id,
                    stage=None,
                    description="Falta evidencia en algunas etapas",
                    severity="HIGH",
                    suggested_action="Completar las etapas faltantes"
                ))
        
        # Span para detección de anomalías
        with tracer.start_as_current_span("detect_anomalies") as anomaly_span:
            detected = self._detect_anomalies(project_id, route)
            anomalies.extend(detected)
            
            anomaly_span.set_attribute("anomalies.found", len(detected))
            anomaly_span.set_attribute("anomalies.types", [a.anomaly_type.value for a in detected])
        
        # Span para detección de duplicados
        with tracer.start_as_current_span("detect_duplicates") as duplicate_span:
            duplicates = self._detect_duplicates(project_id, route)
            anomalies.extend(duplicates)
            
            duplicate_span.set_attribute("duplicates.found", len(duplicates))
        
        # Agregar atributos finales
        span.set_attribute("anomalies.total", len(anomalies))
        span.set_attribute("resolution.completed", True)
        
        return anomalies
    
    def _validate_evidence(self, project_id: str, route: str) -> Dict[str, bool]:
        """
        Valida que exista evidencia para todas las etapas.
        
        En producción, esto consultaría el governance_store.
        """
        # Simulación
        return {
            "A1": True,
            "A2": True,
            "A3": True,
            "A4": True
        }
    
    def _detect_anomalies(self, project_id: str, route: str) -> List[AnomalyReport]:
        """
        Detecta anomalías en el proyecto.
        
        En producción, esto implementaría la lógica real de detección.
        """
        # Simulación
        return []
    
    def _detect_duplicates(self, project_id: str, route: str) -> List[AnomalyReport]:
        """
        Detecta requisitos duplicados.
        
        En producción, esto consultaría el route_a_ledger.
        """
        # Simulación
        return []
