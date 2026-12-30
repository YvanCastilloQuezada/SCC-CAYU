"""Trazabilidad automática: Requisito → Prueba → Evidencia.

Vincula cada requisito del SpecificationBundle con:
- Su prueba CAYU (task_id, workflow_id)
- Su evidencia de ejecución (receipt_id, artifact_ref)
- Su verificación QCID (verification_id, qcid_digest)
- Su aceptación SCC (acceptance_id, accepted_at)

Reglas (expediente 70):
- No crear otro almacén (reutiliza DesignStandardStore)
- Trazabilidad bidireccional (requisito → evidencia, evidencia → requisito)
- Inmutable: una vez registrada, no se modifica
- Verificable: digest de la trazabilidad
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set
import hashlib
import json


def _normalize_requirement(req) -> dict:
    """Normalize a requirement dict or SpecificationRequirement to a common dict."""
    if isinstance(req, dict):
        return {
            "id": req.get("id", ""),
            "description": req.get("description", ""),
            "acceptance_criteria": req.get("acceptance_criteria", []),
        }
    # SpecificationRequirement dataclass
    return {
        "id": getattr(req, "requirement_id", ""),
        "description": getattr(req, "statement", ""),
        "acceptance_criteria": list(getattr(req, "acceptance_criteria", ())),
    }


def _normalize_contribution(contribution) -> dict:
    """Normalize a contribution dict or SpecificationContribution to a common dict."""
    if isinstance(contribution, dict):
        return contribution
    # SpecificationContribution dataclass: map scope -> section
    result = {
        "section": getattr(contribution, "scope", "unknown"),
        "requirements": [
            _normalize_requirement(req)
            for req in getattr(contribution, "requirements", ())
        ],
    }
    # Preserve workstream if present (used by RouteCAdapter)
    workstream = getattr(contribution, "workstream_id", "") or getattr(contribution, "workstream_kind", "")
    if workstream:
        result["workstream"] = workstream
    # Also copy workstream from dict-like attribute if present
    if hasattr(contribution, "workstream_id") and contribution.workstream_id:
        result["workstream"] = contribution.workstream_id
    return result

from datetime import datetime, timezone


@dataclass(frozen=True)
class RequirementTrace:
    """Trazabilidad de un requisito individual."""
    requirement_id: str
    section: str
    description: str
    acceptance_criteria: List[str]
    
    # Vinculación con ejecución
    task_id: Optional[str] = None
    workflow_id: Optional[str] = None
    receipt_id: Optional[str] = None
    artifact_ref: Optional[str] = None
    
    # Vinculación con verificación
    verification_id: Optional[str] = None
    qcid_digest: Optional[str] = None
    qcid_result: Optional[str] = None  # PASS/FAIL
    
    # Vinculación con aceptación
    acceptance_id: Optional[str] = None
    accepted_at: Optional[str] = None
    accepted_by: Optional[str] = None
    
    # Estado
    status: str = "PENDING"  # PENDING, EXECUTING, COMPLETED, VERIFIED, ACCEPTED
    
    def is_complete(self) -> bool:
        """Verifica si el requisito tiene trazabilidad completa."""
        return (
            self.task_id is not None
            and self.receipt_id is not None
            and self.verification_id is not None
            and self.qcid_result == "PASS"
            and self.acceptance_id is not None
        )


@dataclass(frozen=True)
class BundleTraceability:
    """Trazabilidad completa de un SpecificationBundle."""
    bundle_digest: str
    project_id: str
    request_id: str
    route: str
    traces: List[RequirementTrace]
    created_at: str
    traceability_digest: str
    
    def get_trace(self, requirement_id: str) -> Optional[RequirementTrace]:
        """Busca la trazabilidad de un requisito específico."""
        for trace in self.traces:
            if trace.requirement_id == requirement_id:
                return trace
        return None
    
    def get_incomplete_traces(self) -> List[RequirementTrace]:
        """Lista requisitos sin trazabilidad completa."""
        return [t for t in self.traces if not t.is_complete()]
    
    def get_status_summary(self) -> Dict[str, int]:
        """Resume el estado de todos los requisitos."""
        summary = {"PENDING": 0, "EXECUTING": 0, "COMPLETED": 0, "VERIFIED": 0, "ACCEPTED": 0}
        for trace in self.traces:
            if trace.status in summary:
                summary[trace.status] += 1
        return summary
    
    def is_fully_traced(self) -> bool:
        """Verifica si todos los requisitos tienen trazabilidad completa."""
        return all(t.is_complete() for t in self.traces)


class TraceabilityBuilder:
    """Construye trazabilidad desde un SpecificationBundle."""
    
    @classmethod
    def from_bundle(cls, bundle) -> BundleTraceability:
        """
        Construye trazabilidad inicial desde un bundle.
        Todos los requisitos empiezan en estado PENDING.
        """
        traces = []
        for contribution in bundle.contributions:
            normalized = _normalize_contribution(contribution)
            section = normalized.get("section", "unknown")
            for req in normalized.get("requirements", []):
                normalized_req = _normalize_requirement(req)
                if normalized_req.get("id"):
                    traces.append(RequirementTrace(
                        requirement_id=normalized_req["id"],
                        section=section,
                        description=normalized_req.get("description", ""),
                        acceptance_criteria=normalized_req.get("acceptance_criteria", []),
                        status="PENDING",
                    ))
        
        # Calcular digest determinista (incluye estado completo)
        canonical = json.dumps({
            "bundle_digest": getattr(bundle, "bundle_digest", getattr(bundle, "digest_sha256", "")),
            "traces": sorted([
                {
                    "requirement_id": t.requirement_id,
                    "section": t.section,
                    "status": t.status,
                    "task_id": t.task_id,
                    "receipt_id": t.receipt_id,
                    "verification_id": t.verification_id,
                    "qcid_result": t.qcid_result,
                    "acceptance_id": t.acceptance_id,
                }
                for t in traces
            ], key=lambda x: x["requirement_id"]),
        }, sort_keys=True)
        traceability_digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        
        return BundleTraceability(
            bundle_digest=getattr(bundle, "bundle_digest", getattr(bundle, "digest_sha256", "")),
            project_id=bundle.project_id,
            request_id=bundle.request_id,
            route=bundle.route,
            traces=traces,
            created_at=datetime.now(timezone.utc).isoformat(),
            traceability_digest=traceability_digest,
        )
    
    @classmethod
    def update_trace(
        cls,
        traceability: BundleTraceability,
        requirement_id: str,
        **updates,
    ) -> BundleTraceability:
        """
        Actualiza la trazabilidad de un requisito.
        Retorna nueva instancia (inmutable).
        """
        new_traces = []
        for trace in traceability.traces:
            if trace.requirement_id == requirement_id:
                # Crear nueva traza con actualizaciones
                trace_dict = {
                    "requirement_id": trace.requirement_id,
                    "section": trace.section,
                    "description": trace.description,
                    "acceptance_criteria": trace.acceptance_criteria,
                    "task_id": trace.task_id,
                    "workflow_id": trace.workflow_id,
                    "receipt_id": trace.receipt_id,
                    "artifact_ref": trace.artifact_ref,
                    "verification_id": trace.verification_id,
                    "qcid_digest": trace.qcid_digest,
                    "qcid_result": trace.qcid_result,
                    "acceptance_id": trace.acceptance_id,
                    "accepted_at": trace.accepted_at,
                    "accepted_by": trace.accepted_by,
                    "status": trace.status,
                }
                trace_dict.update(updates)
                new_traces.append(RequirementTrace(**trace_dict))
            else:
                new_traces.append(trace)
        
        # Recalcular digest (incluye estado completo)
        canonical = json.dumps({
            "bundle_digest": traceability.bundle_digest,
            "traces": sorted([
                {
                    "requirement_id": t.requirement_id,
                    "section": t.section,
                    "status": t.status,
                    "task_id": t.task_id,
                    "receipt_id": t.receipt_id,
                    "verification_id": t.verification_id,
                    "qcid_result": t.qcid_result,
                    "acceptance_id": t.acceptance_id,
                }
                for t in new_traces
            ], key=lambda x: x["requirement_id"]),
        }, sort_keys=True)
        new_digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        
        return BundleTraceability(
            bundle_digest=traceability.bundle_digest,
            project_id=traceability.project_id,
            request_id=traceability.request_id,
            route=traceability.route,
            traces=new_traces,
            created_at=traceability.created_at,
            traceability_digest=new_digest,
        )
