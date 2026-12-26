"""
CodeQuarantine v2: Sistema de cuarentena robusto
Con límites, integridad, expiración y backup.
"""
from __future__ import annotations
import hashlib
import json
import shutil
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime, timedelta

class CodeQuarantine:
    """Sistema de cuarentena avanzado con controles estrictos."""
    
    def __init__(self, 
                 quarantine_dir: str = "/home/arki/cayu-quarantine",
                 max_file_size_mb: int = 100,
                 retention_days: int = 30):
        self.quarantine_dir = Path(quarantine_dir)
        self.quarantine_dir.mkdir(parents=True, exist_ok=True)
        
        self.max_file_size = max_file_size_mb * 1024 * 1024  # bytes
        self.retention_days = retention_days
        
        self.quarantine_log = self.quarantine_dir / "quarantine_log.json"
        self.backup_dir = self.quarantine_dir / "backups"
        self.backup_dir.mkdir(exist_ok=True)
    
    def quarantine_file(self, file_path: str, reason: str, risk_level: str) -> Dict[str, Any]:
        """Mueve un archivo a cuarentena con validaciones."""
        source = Path(file_path)
        
        # Validar existencia
        if not source.exists():
            return {"success": False, "reason": "File not found"}
        
        # Validar tamaño
        if source.stat().st_size > self.max_file_size:
            return {
                "success": False, 
                "reason": f"File exceeds max size ({self.max_file_size} bytes)"
            }
        
        # Calcular hash antes de mover
        file_hash = self._calculate_hash(source)
        
        # Crear backup
        backup_path = self.backup_dir / f"{source.name}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        shutil.copy2(str(source), str(backup_path))
        
        # Mover a cuarentena
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        quarantine_name = f"{source.stem}_{timestamp}_{file_hash[:8]}{source.suffix}"
        quarantine_path = self.quarantine_dir / quarantine_name
        
        shutil.move(str(source), str(quarantine_path))
        
        # Verificar integridad
        quarantine_hash = self._calculate_hash(quarantine_path)
        if file_hash != quarantine_hash:
            return {
                "success": False,
                "reason": "Integrity check failed after move"
            }
        
        # Registrar
        self._log_quarantine(file_path, reason, risk_level, str(quarantine_path), file_hash)
        
        return {
            "success": True,
            "quarantine_path": str(quarantine_path),
            "original_path": file_path,
            "file_hash": file_hash,
            "reason": reason,
            "risk_level": risk_level,
            "backup_path": str(backup_path)
        }
    
    def release_from_quarantine(self, quarantine_path: str, destination: str) -> Dict[str, Any]:
        """Libera un archivo de cuarentena después de validación."""
        source = Path(quarantine_path)
        if not source.exists():
            return {"success": False, "reason": "Quarantine file not found"}
        
        # Verificar integridad antes de liberar
        expected_hash = self._get_quarantine_hash(quarantine_path)
        current_hash = self._calculate_hash(source)
        
        if expected_hash and current_hash != expected_hash:
            return {
                "success": False,
                "reason": "File integrity compromised"
            }
        
        # Mover a destino
        destination_path = Path(destination)
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        
        shutil.move(str(source), str(destination_path))
        
        # Actualizar log
        self._update_quarantine_status(quarantine_path, "released")
        
        return {
            "success": True,
            "released_to": destination,
            "original_quarantine": quarantine_path,
            "file_hash": current_hash
        }
    
    def cleanup_expired(self) -> List[str]:
        """Elimina archivos en cuarentena más antiguos que retention_days."""
        cutoff = datetime.now() - timedelta(days=self.retention_days)
        removed = []
        
        for item in self.quarantine_dir.iterdir():
            if item.is_file() and item.stat().st_mtime < cutoff.timestamp():
                item.unlink()
                removed.append(str(item))
                self._update_quarantine_status(str(item), "expired")
        
        return removed
    
    def _calculate_hash(self, file_path: Path) -> str:
        """Calcula hash SHA-256 de un archivo."""
        hasher = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                hasher.update(chunk)
        return hasher.hexdigest()
    
    def _get_quarantine_hash(self, quarantine_path: str) -> str:
        """Obtiene el hash esperado de un archivo en cuarentena."""
        if not self.quarantine_log.exists():
            return ""
        
        logs = json.loads(self.quarantine_log.read_text())
        for entry in logs:
            if entry.get("quarantine_path") == quarantine_path:
                return entry.get("file_hash", "")
        return ""
    
    def _log_quarantine(self, original: str, reason: str, risk: str, 
                       quarantine: str, file_hash: str):
        """Registra la cuarentena en el log."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "original_path": original,
            "quarantine_path": quarantine,
            "file_hash": file_hash,
            "reason": reason,
            "risk_level": risk,
            "status": "quarantined"
        }
        
        logs = []
        if self.quarantine_log.exists():
            logs = json.loads(self.quarantine_log.read_text())
        
        logs.append(log_entry)
        self.quarantine_log.write_text(json.dumps(logs, indent=2))
    
    def _update_quarantine_status(self, quarantine_path: str, status: str):
        """Actualiza el estado de un archivo en cuarentena."""
        if not self.quarantine_log.exists():
            return
        
        logs = json.loads(self.quarantine_log.read_text())
        for entry in logs:
            if entry.get("quarantine_path") == quarantine_path:
                entry["status"] = status
                entry["status_updated_at"] = datetime.now().isoformat()
                break
        
        self.quarantine_log.write_text(json.dumps(logs, indent=2))
