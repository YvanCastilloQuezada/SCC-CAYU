"""
Herramienta nativa de CAYU para generar diagramas de arquitectura C4 (Structurizr DSL).
Etapa A7: Diseño y Verificación.
"""
import subprocess
import hashlib
from pathlib import Path
from typing import Optional
from pydantic import BaseModel

class DiagramResult(BaseModel):
    success: bool
    artifact_path: str
    artifact_digest_sha256: str
    error_message: Optional[str] = None

class StructurizrDSLTool:
    """Genera diagramas C4 a partir de texto, alimentando el DesignStandardStore."""
    def __init__(self, output_dir: str = "./docs/diagrams"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_c4_context(self, dsl_content: str, workspace_name: str) -> DiagramResult:
        try:
            dsl_path = self.output_dir / f"{workspace_name}.dsl"
            dsl_path.write_text(dsl_content, encoding='utf-8')
            
            # Nota: Requiere 'structurizr-cli' instalado en el entorno o DevContainer
            # Comando típico: structurizr export -format plantuml -workspace file.dsl
            result = subprocess.run(
                ['structurizr', 'export', '-format', 'plantuml', '-workspace', str(dsl_path)],
                capture_output=True, text=True, check=True, cwd=str(self.output_dir)
            )
            
            # Asumimos que genera un archivo .puml que luego podemos renderizar o guardar como fuente de verdad
            output_file = dsl_path.with_suffix('.puml')
            content = output_file.read_bytes()
            digest = hashlib.sha256(content).hexdigest()
            
            return DiagramResult(
                success=True,
                artifact_path=str(output_file.absolute()),
                artifact_digest_sha256=digest,
                error_message=None
            )
        except Exception as e:
            return DiagramResult(success=False, artifact_path="", artifact_digest_sha256="", error_message=str(e))
