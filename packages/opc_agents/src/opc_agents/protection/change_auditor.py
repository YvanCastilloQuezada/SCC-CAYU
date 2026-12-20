"""
ChangeAuditor v2: Auditoría con firma digital y persistencia
Registra cambios con HMAC para prevenir modificación.
"""
from __future__ import annotations
import hashlib
import hmac
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

class ChangeAuditor:
    """Auditor de cambios con firma digital y protección contra modificación."""
    
    def __init__(self, 
                 audit_log_path: str = "/home/arki/cayu-audit/changes.json",
                 secret_key: str = "cayu-audit-secret-key-change-in-production"):
        self.audit_log = Path(audit_log_path)
        self.audit_log.parent.mkdir(parents=True, exist_ok=True)
        self.secret_key = secret_key.encode()
        
        # Backup del log
        self.backup_log = self.audit_log.with_suffix('.json.backup')
    
    def record_change(self, 
                     change_type: str, 
                     file_path: str,
                     old_hash: str, 
                     new_hash: str,
                     agent_id: str, 
                     operation: str,
                     metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Registra un cambio con firma digital."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "change_type": change_type,
            "file_path": file_path,
            "old_hash": old_hash,
            "new_hash": new_hash,
            "agent_id": agent_id,
            "operation": operation,
            "metadata": metadata or {},
            "verified": False
        }
        
        # Generar firma HMAC
        entry["signature"] = self._sign_entry(entry)
        
        # Guardar con backup
        changes = self._load_changes()
        changes.append(entry)
        self._save_changes_with_backup(changes)
        
        return entry
    
    def verify_change(self, file_path: str, expected_hash: str) -> bool:
        """Verifica que un archivo no ha sido modificado."""
        current_hash = self._hash_file(file_path)
        return current_hash == expected_hash
    
    def verify_log_integrity(self) -> Dict[str, Any]:
        """Verifica la integridad del log de auditoría."""
        changes = self._load_changes()
        invalid_entries = []
        
        for i, entry in enumerate(changes):
            expected_sig = entry.get("signature", "")
            if not self._verify_signature(entry, expected_sig):
                invalid_entries.append(i)
        
        return {
            "total_entries": len(changes),
            "valid_entries": len(changes) - len(invalid_entries),
            "invalid_entries": invalid_entries,
            "integrity_ok": len(invalid_entries) == 0
        }
    
    def get_change_history(self, file_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """Obtiene el historial de cambios."""
        changes = self._load_changes()
        if file_path:
            return [c for c in changes if c["file_path"] == file_path]
        return changes
    
    def export_audit_report(self, output_path: str) -> str:
        """Exporta reporte de auditoría en formato Markdown."""
        changes = self._load_changes()
        
        report = f"# Audit Report\n\n"
        report += f"Generated: {datetime.now().isoformat()}\n\n"
        report += f"Total changes: {len(changes)}\n\n"
        
        report += "## Changes\n\n"
        report += "| Timestamp | Type | File | Agent | Operation |\n"
        report += "|-----------|------|------|-------|-----------|\n"
        
        for change in changes:
            report += f"| {change['timestamp']} | {change['change_type']} | "
            report += f"{change['file_path']} | {change['agent_id']} | {change['operation']} |\n"
        
        output = Path(output_path)
        output.write_text(report)
        return str(output)
    
    def _hash_file(self, file_path: str) -> str:
        """Calcula hash SHA-256 de un archivo."""
        path = Path(file_path)
        if not path.exists():
            return ""
        hasher = hashlib.sha256()
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                hasher.update(chunk)
        return hasher.hexdigest()
    
    def _sign_entry(self, entry: Dict[str, Any]) -> str:
        """Genera firma HMAC para una entrada."""
        # Crear string canónico sin la firma
        entry_copy = {k: v for k, v in entry.items() if k != "signature"}
        canonical = json.dumps(entry_copy, sort_keys=True)
        return hmac.new(self.secret_key, canonical.encode(), hashlib.sha256).hexdigest()
    
    def _verify_signature(self, entry: Dict[str, Any], signature: str) -> bool:
        """Verifica la firma de una entrada."""
        expected = self._sign_entry(entry)
        return hmac.compare_digest(expected, signature)
    
    def _load_changes(self) -> List[Dict[str, Any]]:
        """Carga el log de cambios."""
        if self.audit_log.exists():
            return json.loads(self.audit_log.read_text())
        return []
    
    def _save_changes_with_backup(self, changes: List[Dict[str, Any]]):
        """Guarda el log con backup automático."""
        # Crear backup del log actual
        if self.audit_log.exists():
            shutil.copy2(str(self.audit_log), str(self.backup_log))
        
        # Guardar nuevo log
        self.audit_log.write_text(json.dumps(changes, indent=2))
