"""
Gestor de Reaperturas Controladas (Endurecido)

Maneja la validación, generación de hashes criptográficos y registro 
inmutable de solicitudes de reapertura de fases del ciclo de vida.
"""
import hashlib
import json
import secrets
from datetime import datetime, timezone
from dataclasses import dataclass
from typing import Any, Optional
from enum import Enum

class ResolverError(Exception):
    """Error específico del dominio del Resolvedor."""
    pass

@dataclass(frozen=True)
class ReopeningRequest:
    """Solicitud de reapertura validada e inmutable."""
    route: str
    project_id: str
    stage: str
    reason: str
    authorized_by: str
    credential: str
    previous_decision: str
    reopening_id: str
    timestamp: str
    nonce: str
    audit_digest_sha256: str

class ReopeningManager:
    """Gestiona el ciclo de vida seguro de una reapertura."""
    
    VALID_REOPEN_TARGETS = {"REJECTED", "APPROVED", "ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}
    
    def __init__(self, governance_store: Any):
        self.governance_store = governance_store

    def validate_and_build_request(self, route: str, project_id: str, stage: str, 
                                   reason: str, authorized_by: str, credential: str) -> ReopeningRequest:
        """Valida precondiciones y construye la solicitud con auditoría criptográfica."""
        if not reason or not reason.strip():
            raise ResolverError("La razón de la reapertura no puede estar vacía")
        if not authorized_by or not authorized_by.strip():
            raise ResolverError("El autorizado por no puede estar vacío")
            
        transitions = self.governance_store.list_transitions(credential=credential, project_id=project_id)
        relevant = [t for t in transitions if str(t.get("stage", "")) == str(stage) and t.get("route", "").upper() == route.upper()]
        
        if not relevant:
            raise ResolverError(f"No se puede reabrir la fase {stage}: no existe historial de transiciones")
            
        last_decision = relevant[-1].get("decision")
        if last_decision == "REOPENED":
            raise ResolverError(f"La fase {stage} ya está en estado REOPENED. No se permiten reaperturas anidadas sin una nueva decisión intermedia.")
            
        if last_decision not in self.VALID_REOPEN_TARGETS:
            raise ResolverError(f"No se puede reabrir una fase con decisión '{last_decision}'. Solo se permiten: {self.VALID_REOPEN_TARGETS}")

        # Generación de auditoría criptográfica
        timestamp = datetime.now(timezone.utc).isoformat()
        nonce = secrets.token_hex(16)
        
        audit_payload = {
            "route": route,
            "project_id": project_id,
            "stage": stage,
            "reason": reason,
            "authorized_by": authorized_by,
            "credential": credential,
            "previous_decision": last_decision,
            "timestamp": timestamp,
            "nonce": nonce
        }
        
        audit_digest = hashlib.sha256(
            json.dumps(audit_payload, sort_keys=True).encode('utf-8')
        ).hexdigest()
        
        reopening_id = f"REOPEN-{route}-{project_id}-{stage}-{audit_digest[:12]}"
        
        return ReopeningRequest(
            route=route, project_id=project_id, stage=stage, reason=reason,
            authorized_by=authorized_by, credential=credential, previous_decision=last_decision,
            reopening_id=reopening_id, timestamp=timestamp, nonce=nonce, audit_digest_sha256=audit_digest
        )

    def execute_reopening(self, request: ReopeningRequest) -> dict:
        """Ejecuta la reapertura registrándola de forma inmutable en el store."""
        reopening_dossier = {
            "stage": request.stage,
            "type": "REOPENING_REQUEST",
            "reopening_id": request.reopening_id,
            "reason": request.reason,
            "authorized_by": request.authorized_by,
            "previous_decision": request.previous_decision,
            "timestamp": request.timestamp,
            "nonce": request.nonce,
            "audit_digest_sha256": request.audit_digest_sha256
        }
        
        reopening_review = {
            "decision": "REOPENED",
            "reopening_id": request.reopening_id,
            "authorized_by": request.authorized_by,
            "reason": request.reason
        }
        
        try:
            result = self.governance_store.commit_transition(
                credential=request.credential,
                route=request.route,
                project_id=request.project_id,
                stage=int(request.stage) if isinstance(request.stage, str) and request.stage.isdigit() else (int(request.stage) if isinstance(request.stage, (int, float)) else request.stage),
                dossier=reopening_dossier,
                review=reopening_review,
                decision_id=request.reopening_id,
                transition_id=request.reopening_id,
                idempotency_key=request.reopening_id
            )
            return {"status": "REOPENED", "reopening_id": request.reopening_id, "route": request.route, "project_id": request.project_id, "stage": request.stage, "previous_decision": request.previous_decision, "authorized_by": request.authorized_by, "reason": request.reason, "timestamp": request.timestamp, "audit_digest_sha256": request.audit_digest_sha256, "store_result": result}
        except Exception as e:
            raise ResolverError(f"Error al ejecutar la reapertura en el store: {str(e)}")
