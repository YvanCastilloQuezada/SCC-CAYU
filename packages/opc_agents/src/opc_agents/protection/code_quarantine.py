"""
CodeQuarantine: Sistema de cuarentena para código sospechoso
Aísla código que no pasa las validaciones de seguridad.
"""
from __future__ import annotations
import shutil
from pathlib import Path
from typing import Dict, Any
from datetime import datetime

class CodeQuarantine:
    """Sistema de cuarentena para código sospechoso."""
    
    def __init__(self, quarantine_dir: str = "/tmp/cayu-quarantine"):
        self.quarantine_dir = Path(quarantine_dir)
        self.quarantine_dir.mkdir(parents=True, exist_ok=True)
        self.quarantine_log = self.quarantine_dir / "quarantine_log.json"
    
    def quarantine_file(self, file_path: str, reason: str, risk_level: str) -> Dict[str, Any]:
        """Mueve un archivo a cuarentena."""
        source = Path(file_path)
        if not source.exists():
            return {"success": False, "reason": "File not found"}
        
        # Crear nombre único con timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        quarantine_name = f"{source.stem}_{timestamp}{source.suffix}"
        quarantine_path = self.quarantine_dir / quarantine_name
        
        # Mover archivo
        shutil.move(str(source), str(quarantine_path))
        
        # Registrar en log
        self._log_quarantine(file_path, reason, risk_level, str(quarantine_path))
        
        return {
            "success": True,
            "quarantine_path": str(quarantine_path),
            "original_path": file_path,
            "reason": reason,
            "risk_level": risk_level
        }
    
    def release_from_quarantine(self, quarantine_path: str, destination: str) -> Dict[str, Any]:
        """Libera un archivo de cuarentena después de validación."""
        source = Path(quarantine_path)
        if not source.exists():
            return {"success": False, "reason": "Quarantine file not found"}
        
        destination_path = Path(destination)
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        
        shutil.move(str(source), str(destination_path))
        
        return {
            "success": True,
            "released_to": destination,
            "original_quarantine": quarantine_path
        }
    
    def _log_quarantine(self, original: str, reason: str, risk: str, quarantine: str):
        """Registra la cuarentena en el log."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "original_path": original,
            "quarantine_path": quarantine,
            "reason": reason,
            "risk_level": risk
        }
        
        logs = []
        if self.quarantine_log.exists():
            logs = json.loads(self.quarantine_log.read_text())
        
        logs.append(log_entry)
        self.quarantine_log.write_text(json.dumps(logs, indent=2))
