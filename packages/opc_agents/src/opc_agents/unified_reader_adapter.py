"""Interfaz base para correlación de las 12 etapas del ciclo de vida."""
from typing import Dict, Any, List, Optional
from abc import ABC, abstractmethod

class UnifiedReaderAdapter(ABC):
    @abstractmethod
    def get_full_history(self, project_id: str, route: str) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_stage_evidence(self, project_id: str, route: str, stage: str) -> Optional[Dict[str, Any]]:
        pass
