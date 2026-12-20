"""
ChangeAuditor: Auditoría completa de todos los cambios
Registra cada modificación para trazabilidad total.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

class ChangeAuditor:
    """Auditor de cambios con trazabilidad completa."""
    
    def __init__(self, audit_log_path: str = "/tmp/cayu-audit/changes.json"):
        self.audit_log = Path(audit_log_path)
        self.audit_log.parent.mkdir(parents=True, exist_ok=True)
    
    def record_change(self, change_type: str, file_path: str, 
                     old_hash: str, new_hash: str, 
                     agent_id: str, operation: str) -> Dict[str, Any]:
        """Registra un cambio en el log de auditoría."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "change_type": change_type,
            "file_path": file_path,
            "old_hash": old_hash,
            "new_hash": new_hash,
            "agent_id": agent_id,
            "operation": operation,
            "verified": False
        }
        
        changes = self._load_changes()
        changes.append(entry)
        self._save_changes(changes)
        
        return entry
    
    def verify_change(self, file_path: str, expected_hash: str) -> bool:
        """Verifica que un archivo no ha sido modificado desde el registro."""
        current_hash = self._hash_file(file_path)
        return current_hash == expected_hash
    
    def get_change_history(self, file_path: str = None) -> List[Dict[str, Any]]:
        """Obtiene el historial de cambios, opcionalmente filtrado por archivo."""
        changes = self._load_changes()
        if file_path:
            return [c for c in changes if c["file_path"] == file_path]
        return changes
    
    def _hash_file(self, file_path: str) -> str:
        """Calcula hash SHA-256 de un archivo."""
        path = Path(file_path)
        if not path.exists():
            return ""
        content = path.read_text()
        return hashlib.sha256(content.encode()).hexdigest()
    
    def _load_changes(self) -> List[Dict[str, Any]]:
        """Carga el log de cambios."""
        if self.audit_log.exists():
            return json.loads(self.audit_log.read_text())
        return []
    
    def _save_changes(self, changes: List[Dict[str, Any]]):
        """Guarda el log de cambios."""
        self.audit_log.write_text(json.dumps(changes, indent=2))
