"""
Herramienta nativa de CAYU para generación de diagramas.
Etapa A7: Diseño y Verificación.
Integración: DesignStandardStore (publicación de artefactos DRAFT)
"""
import subprocess
import hashlib
from pathlib import Path
from typing import Optional
from pydantic import BaseModel


class DiagramGenerationResult(BaseModel):
    success: bool
    artifact_path: str
    artifact_digest_sha256: str
    error_message: Optional[str] = None


class PlantUMLGeneratorTool:
    """
    Wrapper nativo para PlantUML.
    CAYU lo invoca como una Tool. No compite con DesignStandardStore; lo alimenta.
    """
    def __init__(self, output_dir: str = "./docs/diagrams"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def run(self, dsl_content: str, filename: str) -> DiagramGenerationResult:
        """Ejecuta PlantUML sobre el contenido DSL y retorna el artefacto con su hash."""
        try:
            puml_path = self.output_dir / f"{filename}.puml"
            puml_path.write_text(dsl_content, encoding='utf-8')

            result = subprocess.run(
                ['plantuml', '-tpng', str(puml_path)],
                capture_output=True, text=True, check=True
            )

            output_file = puml_path.with_suffix('.png')
            if not output_file.exists():
                raise FileNotFoundError("PlantUML ejecutó pero no generó el PNG.")

            content = output_file.read_bytes()
            digest = hashlib.sha256(content).hexdigest()

            return DiagramGenerationResult(
                success=True,
                artifact_path=str(output_file.absolute()),
                artifact_digest_sha256=digest,
                error_message=None
            )

        except subprocess.CalledProcessError as e:
            return DiagramGenerationResult(
                success=False,
                artifact_path="",
                artifact_digest_sha256="",
                error_message=f"PlantUML falló: {e.stderr.strip()}"
            )
        except Exception as e:
            return DiagramGenerationResult(
                success=False,
                artifact_path="",
                artifact_digest_sha256="",
                error_message=f"Error inesperado: {str(e)}"
            )
