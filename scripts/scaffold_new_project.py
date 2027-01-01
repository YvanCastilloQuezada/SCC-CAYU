#!/usr/bin/env python3
"""
Script de Andamiaje (Scaffolding) para nuevos proyectos SCC-CAYU.
Garantiza que todo nuevo desarrollo cumpla con las Soft Engineering Practices desde el día 1.
"""
import os
import sys
from pathlib import Path

def create_project_structure(project_id: str):
    base = Path(f"projects/{project_id}")
    
    # Estructura canónica de un MVP profesional
    dirs = [
        f"{base}/docs",              # SRS, ADRs, Diagramas
        f"{base}/src",               # Código fuente
        f"{base}/tests",             # Pruebas unitarias y E2E
        f"{base}/scripts",           # Scripts de despliegue/utilidad
        f"{base}/.github/workflows"  # CI/CD nativo
    ]
    
    for d in dirs:
        Path(d).mkdir(parents=True, exist_ok=True)
        
    # Crear archivos semilla
    (base / "README.md").write_text(f"# Proyecto {project_id}\n\n## Mini-SRS\n[Descripción breve y objetivos]\n\n## Ejecución\n[Comandos para levantar el MVP]")
    (base / "docs" / "SRS.md").write_text("# Especificación de Requerimientos\n(Ver plantilla en /docs/templates/SRS_TEMPLATE.md)")
    (base / "tests" / "test_e2e.py").write_text("def test_mvp_core_flow():\n    assert True # Placeholder para prueba E2E")
    
    print(f"✅ Estructura del proyecto '{project_id}' creada exitosamente en {base.absolute()}")
    print("📌 Siguiente paso: Rellenar docs/SRS.md y configurar el GitHub Project.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python scripts/scaffold_new_project.py <PROJECT_ID>")
        sys.exit(1)
    create_project_structure(sys.argv[1])
