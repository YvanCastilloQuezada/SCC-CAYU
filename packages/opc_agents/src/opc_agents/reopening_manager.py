"""Gestor de reaperturas con auditoría criptográfica."""
import hashlib
import secrets
from datetime import datetime, timezone
from typing import Dict, Any, Optional

class ReopeningManager:
    def __init__(self, governance_store=None):
        self.governance_store = governance_store

    def execute_reopening(self, request: Dict[str, Any]) -> Dict[str, Any]:
        nonce = secrets.token_hex(16)
        audit_data = f"{request.get('project_id')}:{request.get('stage')}:{nonce}:{datetime.now(timezone.utc).isoformat()}"
        audit_digest = hashlib.sha256(audit_data.encode()).hexdigest()
        return {
            "status": "REOPENED",
            "reopening_id": f"REOPEN-{request.get('route')}-{request.get('project_id')}-{request.get('stage')}-{nonce[:8]}",
            "route": request.get("route"),
            "project_id": request.get("project_id"),
            "stage": request.get("stage"),
            "previous_decision": request.get("previous_decision", "APPROVED"),
            "authorized_by": request.get("authorized_by"),
            "reason": request.get("reason"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "audit_digest_sha256": audit_digest,
            "nonce": nonce,
            "store_result": None
        }
