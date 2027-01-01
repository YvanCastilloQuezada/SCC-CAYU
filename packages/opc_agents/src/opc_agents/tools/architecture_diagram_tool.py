"""Herramienta de Diagramas Hardened: Sanitización y Trazabilidad de Versión"""
import subprocess
import hashlib
import platform
from pathlib import Path
from typing import Optional
from pydantic import BaseModel

class DiagramResult(BaseModel):
    success: bool
    artifact_path: str
    artifact_digest_sha256: str
    tool_version: str  # Endurecimiento: Clave para reproducibilidad
    error_message: Optional[str] = None

class StructurizrDSLTool:
    def __init__(self, output_dir: str = "./docs/diagrams"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        # Endurecimiento: Capturar versión de la herramienta para el hash de auditoría
        try:
            version_out = subprocess.run(['structurizr', '-version'], capture_output=True, text=True)
            self.tool_version = version_out.stdout.strip() or "unknown"
        except Exception:
            self.tool_version = "structurizr-cli-not-found"

    def generate_c4_context(self, dsl_content: str, workspace_name: str) -> DiagramResult:
        # Endurecimiento: Sanitización básica contra inyección de comandos en el nombre
        if not workspace_name.replace('_', '').replace('-', '').isalnum():
            return DiagramResult(success=False, artifact_path="", artifact_digest_sha256="", tool_version=self.tool_version, error_message="Nombre de workspace inválido")
        
        try:
            dsl_path = self.output_dir / f"{workspace_name}.dsl"
            dsl_path.write_text(dsl_content, encoding='utf-8')
            
            result = subprocess.run(
                ['structurizr', 'export', '-format', 'plantuml', '-workspace', str(dsl_path)],
                capture_output=True, text=True, check=True, cwd=str(self.output_dir)
            )
            
            output_file = dsl_path.with_suffix('.puml')
            content = output_file.read_bytes()
            digest = hashlib.sha256(content).hexdigest()
            
            return DiagramResult(success=True, artifact_path=str(output_file.absolute()), artifact_digest_sha256=digest, tool_version=self.tool_version, error_message=None)
        except Exception as e:
            return DiagramResult(success=False, artifact_path="", artifact_digest_sha256="", tool_version=self.tool_version, error_message=str(e))
