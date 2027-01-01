"""
Validador de Calidad de Código (Clean Code) para QCID.
Etapa A7: Verificación y Aceptación Independiente.
Integración: QCID pre-flight check antes de promover artefactos.
"""
import subprocess
from pathlib import Path
from pydantic import BaseModel


class QCIDCleanCodeResult(BaseModel):
    passed: bool
    violations_found: int
    output_log: str
    recommendation: str


class CleanCodeValidator:
    """
    Brazo ejecutor de QCID para validar principios de Clean Code.
    Utiliza ruff como motor de análisis estático.
    """
    def __init__(self, target_path: str = "packages/opc_agents/src/"):
        self.target_path = Path(target_path)

    def validate(self) -> QCIDCleanCodeResult:
        """Ejecuta ruff con configuración estricta."""
        if not self.target_path.exists():
            return QCIDCleanCodeResult(
                passed=False,
                violations_found=1,
                output_log=f"Ruta objetivo no existe: {self.target_path}",
                recommendation="Verificar la ruta del código fuente."
            )

        try:
            result = subprocess.run(
                ['ruff', 'check', str(self.target_path), '--select', 'E,F,W,B,C4,I'],
                capture_output=True, text=True
            )

            if result.returncode == 0:
                return QCIDCleanCodeResult(
                    passed=True,
                    violations_found=0,
                    output_log="Código limpio. Sin violaciones detectadas.",
                    recommendation="APROBADO por QCID."
                )
            else:
                violations = len([line for line in result.stdout.split('\n') if line.strip()])
                return QCIDCleanCodeResult(
                    passed=False,
                    violations_found=violations,
                    output_log=result.stdout,
                    recommendation="RECHAZADO por QCID. Deuda técnica detectada."
                )

        except FileNotFoundError:
            return QCIDCleanCodeResult(
                passed=False,
                violations_found=1,
                output_log="La herramienta 'ruff' no está instalada.",
                recommendation="Instalar ruff en el entorno de QCID."
            )
        except Exception as e:
            return QCIDCleanCodeResult(
                passed=False,
                violations_found=1,
                output_log=str(e),
                recommendation="Error interno en el validador de QCID."
            )
