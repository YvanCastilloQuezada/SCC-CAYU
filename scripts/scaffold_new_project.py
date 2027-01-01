#!/usr/bin/env python3
"""Script de Scaffolding Hardened: Validación de entrada y configuración base."""
import sys
import re
from pathlib import Path

def create_project_structure(project_id: str):
    # Endurecimiento: Validación estricta de entrada para prevenir Directory Traversal
    if not re.match(r"^[A-Z0-9_-]+$", project_id):
        print(f"❌ Error: project_id '{project_id}' es inválido. Solo mayúsculas, números, guiones y guiones bajos.")
        sys.exit(1)
        
    base = Path(f"projects/{project_id}")
    if base.exists():
        print(f"⚠️ Advertencia: El proyecto '{project_id}' ya existe.")
        sys.exit(1)
    
    dirs = [f"{base}/docs", f"{base}/src", f"{base}/tests", f"{base}/scripts", f"{base}/.github/workflows"]
    for d in dirs: Path(d).mkdir(parents=True, exist_ok=True)
    
    # Endurecimiento: Generar configuración base para evitar deuda técnica desde el día 1
    (base / ".gitignore").write_text("__pycache__/\n*.pyc\n.env\n.venv/\n")
    (base / "pyproject.toml").write_text('[tool.ruff]\nline-length = 88\ntarget-version = "py313"\n')
    (base / "README.md").write_text(f"# Proyecto {project_id}\n\n## Estado: Fase A6 (Definición)\n\n## Mini-SRS\n[Descripción breve]\n\n## Ejecución\n[Comandos]")
    (base / "docs" / "SRS.md").write_text("# Especificación de Requerimientos\n(Ver plantilla en `/docs/templates/SRS_TEMPLATE.md`)")
    (base / "tests" / "test_e2e.py").write_text("def test_mvp_core_flow():\n    assert True # Placeholder E2E")
    
    print(f"✅ Estructura del proyecto '{project_id}' creada y endurecida en {base.absolute()}")
    print("📌 Siguiente paso: Rellenar docs/SRS.md y configurar el GitHub Project.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python scripts/scaffold_new_project.py <PROJECT_ID>")
        sys.exit(1)
    create_project_structure(sys.argv[1])
