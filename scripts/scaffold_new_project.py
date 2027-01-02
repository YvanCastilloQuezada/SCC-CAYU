#!/usr/bin/env python3
"""Create a safe, intentionally incomplete SCC project scaffold."""
from __future__ import annotations

import re
import sys
from pathlib import Path


PROJECT_ID_PATTERN = re.compile(r"[A-Z0-9][A-Z0-9_-]{0,63}")


def create_project_structure(
    project_id: str,
    repository_root: str | Path | None = None,
) -> Path:
    """Create a project scaffold without inventing lifecycle state or tests."""
    if not isinstance(project_id, str) or not PROJECT_ID_PATTERN.fullmatch(project_id):
        raise ValueError(
            "project_id must be 1–64 uppercase letters, digits, '-' or '_', "
            "and must start with a letter or digit"
        )

    root = (
        Path(repository_root).resolve()
        if repository_root is not None
        else Path(__file__).resolve().parents[1]
    )
    projects_root = root / "projects"

    if projects_root.is_symlink():
        resolved_projects_root = projects_root.resolve()
    else:
        projects_root.mkdir(parents=True, exist_ok=True)
        resolved_projects_root = projects_root.resolve()

    if not resolved_projects_root.is_relative_to(root):
        raise ValueError("projects directory resolves outside the repository root")

    project_dir = resolved_projects_root / project_id
    if project_dir.exists() or project_dir.is_symlink():
        raise FileExistsError(f"project already exists: {project_id}")
    if project_dir.resolve(strict=False).parent != resolved_projects_root:
        raise ValueError("project path resolves outside the projects directory")

    project_dir.mkdir()
    for name in ("docs", "src", "tests", "scripts"):
        (project_dir / name).mkdir()

    (project_dir / ".gitignore").write_text(
        "__pycache__/\n*.pyc\n.env\n.venv/\n",
        encoding="utf-8",
    )
    (project_dir / "pyproject.toml").write_text(
        '[tool.ruff]\nline-length = 88\ntarget-version = "py313"\n',
        encoding="utf-8",
    )
    (project_dir / "README.md").write_text(
        f"# Proyecto {project_id}\n\n"
        "## Estado\n\n"
        "Nuevo; pendiente de recepción y clasificación por SCC. "
        "No se asigna una fase del ciclo de vida por defecto.\n\n"
        "## Definición\n\n"
        "Completar el SRS y los criterios de aceptación antes de planificar "
        "o ejecutar trabajo.\n",
        encoding="utf-8",
    )
    (project_dir / "docs" / "SRS.md").write_text(
        "# Especificación de requerimientos\n\n"
        "Estado: pendiente de definición y aceptación SCC.\n\n"
        "Usar la [plantilla SRS del repositorio](../../../docs/templates/SRS_TEMPLATE.md) "
        "como punto de partida; no copiarla como si fuera un requisito aprobado.\n",
        encoding="utf-8",
    )
    (project_dir / "tests" / "README.md").write_text(
        "# Pruebas del proyecto\n\n"
        "No se generan pruebas E2E ficticias. Añadir pruebas derivadas de requisitos "
        "y criterios de aceptación aprobados, con resultados observables y reproducibles.\n",
        encoding="utf-8",
    )
    return project_dir


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("Uso: python scripts/scaffold_new_project.py <PROJECT_ID>", file=sys.stderr)
        return 2
    try:
        created = create_project_structure(args[0])
    except (ValueError, FileExistsError, OSError) as exc:
        print(f"Error de scaffolding: {exc}", file=sys.stderr)
        return 2

    print(f"Estructura creada: {created}")
    print("El proyecto queda pendiente de intake y clasificación SCC.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
