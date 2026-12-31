"""Servicio de sellado criptográfico con cadenas de hashes."""
import hashlib
from datetime import datetime, timezone
from typing import Dict, Any, Optional

class DossierIntegrityService:
    def __init__(self, operator_id: str = "system:integrity"):
        self.operator_id = operator_id
        self._chain_state: Dict[str, str] = {}

    def compute_content_digest(self, content: Dict[str, Any]) -> str:
        import json
        canonical = json.dumps(content, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(canonical.encode('utf-8')).hexdigest()

    def seal_dossier(self, dossier_id: str, content: Dict[str, Any], project_id: str, previous_dossier_id: Optional[str] = None) -> Dict[str, Any]:
        content_digest = self.compute_content_digest(content)
        chain_input = f"{content_digest}:{project_id}:{dossier_id}"
        if previous_dossier_id and previous_dossier_id in self._chain_state:
            chain_input = f"{self._chain_state[previous_dossier_id]}:{chain_input}"
        chain_digest = hashlib.sha256(chain_input.encode('utf-8')).hexdigest()
        self._chain_state[dossier_id] = chain_digest
        return {
            "dossier_id": dossier_id,
            "project_id": project_id,
            "content_digest_sha256": content_digest,
            "chain_digest_sha256": chain_digest,
            "previous_dossier_id": previous_dossier_id,
            "sealed_at": datetime.now(timezone.utc).isoformat(),
            "operator_id": self.operator_id
        }
