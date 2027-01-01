"""
Endpoint de Solo Lectura para visualizar el estado del proyecto en el Cockpit (Opción B).
No permite escritura. Consulta directamente al ProjectDirectorStore canónico.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any

# Nota: En la implementación real, esto importa tu ProjectDirectorStore real
# from opc_agents.project_director import ProjectDirectorStore 

router = APIRouter(prefix="/api/v1/cockpit", tags=["cockpit-kanban"])

class KanbanColumn(BaseModel):
    id: str
    name: str
    items: List[Dict[str, Any]]

class ProjectKanbanView(BaseModel):
    project_id: str
    columns: List[KanbanColumn]

@router.get("/project/{project_id}/kanban", response_model=ProjectKanbanView)
async def get_project_kanban_view(project_id: str):
    """
    Obtiene una vista de tablero Kanban de solo lectura para el Cockpit.
    Fuente de verdad: ProjectDirectorStore (SCC).
    """
    # TODO: Reemplazar con la consulta real al ProjectDirectorStore
    # store = ProjectDirectorStore()
    # tasks = store.get_tasks_by_project(project_id)
    
    # Mock de datos para demostrar la estructura que el frontend del Cockpit recibirá
    mock_tasks = [
        {"id": "TASK-001", "title": "Redactar SRS Fase A6", "status": "DONE", "assignee": "Agente CAYU"},
        {"id": "TASK-002", "title": "Generar diagrama C4", "status": "IN_PROGRESS", "assignee": "Agente CAYU"},
        {"id": "TASK-003", "title": "Validación QCID Clean Code", "status": "TODO", "assignee": "QCID"},
    ]
    
    # Agrupar por columnas canónicas de SCC
    columns = [
        KanbanColumn(id="backlog", name="📋 Backlog (SRS Aprobada)", items=[t for t in mock_tasks if t["status"] == "TODO"]),
        KanbanColumn(id="in_progress", name="🏗️ En Curso (CAYU Dev)", items=[t for t in mock_tasks if t["status"] == "IN_PROGRESS"]),
        KanbanColumn(id="qcid", name="🧪 QCID Validation", items=[]), # Ejemplo vacío
        KanbanColumn(id="done", name="✅ Entregado (Aceptación SCC)", items=[t for t in mock_tasks if t["status"] == "DONE"]),
    ]
    
    return ProjectKanbanView(project_id=project_id, columns=columns)
