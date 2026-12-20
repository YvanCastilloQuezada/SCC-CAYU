"""
Tests unitarios para CodeQuarantine
"""
import pytest
import tempfile
from pathlib import Path
from opc_agents.protection.code_quarantine import CodeQuarantine

def test_code_quarantine_quarantines_file():
    """Prueba que CodeQuarantine mueve archivos a cuarentena."""
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.py') as f:
        f.write("print('test')")
        temp_file = f.name
    
    try:
        quarantine = CodeQuarantine()
        result = quarantine.quarantine_file(
            temp_file,
            "Test quarantine",
            "medium"
        )
        
        assert result["success"] is True
        assert result["quarantine_path"] is not None
        assert result["file_hash"] is not None
        
        # Verificar que el archivo original ya no existe
        assert not Path(temp_file).exists()
        
    finally:
        # Limpiar
        if Path(temp_file).exists():
            Path(temp_file).unlink()

def test_code_quarantine_rejects_nonexistent_file():
    """Prueba que CodeQuarantine rechaza archivos inexistentes."""
    quarantine = CodeQuarantine()
    result = quarantine.quarantine_file(
        "/tmp/nonexistent_file.py",
        "Test",
        "low"
    )
    
    assert result["success"] is False
    assert result["reason"] == "File not found"
