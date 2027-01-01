"""Endpoint de Solo Lectura real, consultando la Fuente Única de Verdad (GitHub Issues)"""
import os
import httpx
from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel
from typing import List, Dict, Any

router = APIRouter(prefix="/api/v1/cockpit", tags=["cockpit-kanban"])

class KanbanColumn(BaseModel):
    id: str
    name: str
    items: List[Dict[str, Any]]

class ProjectKanbanView(BaseModel):
    project_id: str
    columns: List[KanbanColumn]

@router.get("/project/{project_id}/kanban", response_model=ProjectKanbanView)
async def get_project_kanban_view(project_id: str, x_github_token: str = Header(None)):
    """Consulta REAL a GitHub Issues. Read-only. Single Source of Truth."""
    token = x_github_token or os.getenv("GITHUB_TOKEN")
    if not token:
        raise HTTPException(status_code=401, detail="GitHub Token requerido para auditar la fuente de verdad")
    
    # Consulta real a la API de GitHub (Read-Only)
    url = f"https://api.github.com/repos/YvanCastilloQuezada/SCC-CAYU/issues?state=open&labels=project:{project_id}"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.v3+json"}
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            issues = response.json()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Fallo al consultar la Fuente de Verdad: {str(e)}")

    # Mapeo canónico de estados SCC a columnas
    columns = [
        KanbanColumn(id="backlog", name="📋 Backlog (SRS Aprobada)", items=[{"id": i["number"], "title": i["title"]} for i in issues if "phase: A6" in [l["name"] for l in i["labels"]]]),
        KanbanColumn(id="in_progress", name="🏗️ En Curso (CAYU Dev)", items=[{"id": i["number"], "title": i["title"]} for i in issues if "phase: A7" in [l["name"] for l in i["labels"]]]),
        KanbanColumn(id="qcid", name="🧪 QCID Validation", items=[]), # Se puede expandir con lógica de PRs
        KanbanColumn(id="done", name="✅ Entregado (Aceptación SCC)", items=[]), # Se expande con issues closed
    ]
    return ProjectKanbanView(project_id=project_id, columns=columns)
