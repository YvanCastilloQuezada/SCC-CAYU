"""Adaptador SQLite para lectura de dossiers y reviews."""
import sqlite3
from typing import Dict, Any, List, Optional
from opc_agents.unified_reader_adapter import UnifiedReaderAdapter

class SQLiteUnifiedAdapter(UnifiedReaderAdapter):
    def __init__(self, db_path: str):
        self.db_path = db_path

    def get_full_history(self, project_id: str, route: str) -> List[Dict[str, Any]]:
        return []

    def get_stage_evidence(self, project_id: str, route: str, stage: str) -> Optional[Dict[str, Any]]:
        return None
