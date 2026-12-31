"""
Adaptador SQLite Unificado (Conexión Real a Stores) - v2

Conecta el UnifiedReaderAdapter a los stores SQLite reales 
(SQLitePreinvestmentStore, SQLiteFeasibilityStore, SQLiteGovernanceStore)
para leer evidencia real del disco, incluyendo reviews de todas las etapas.
"""
from typing import Any, List, Dict, Optional
from pathlib import Path
import sqlite3
import json
from contextlib import closing

from opc_agents.unified_reader_adapter import UnifiedReaderAdapter, PhaseEvidence, PhaseHistory

class SQLiteUnifiedAdapter(UnifiedReaderAdapter):
    """
    Adaptador que lee directamente de los stores SQLite reales.
    Hereda de UnifiedReaderAdapter para mantener compatibilidad.
    """
    
    def __init__(self, database_path: str | Path):
        self.database_path = str(Path(database_path).expanduser().resolve())
        super().__init__(governance_store=None, route_a_ledger=None)
    
    def _connect(self) -> sqlite3.Connection:
        """Conecta a la base de datos SQLite."""
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def get_full_history(self, project_id: str, route: str = "A") -> Dict[str, PhaseHistory]:
        """
        Lee el historial completo directamente desde las tablas SQLite.
        Incluye dossiers Y reviews de Stage 2 y Stage 4.
        """
        history_chain = {}
        
        try:
            with closing(self._connect()) as db:
                # ====================================================================
                # STAGE 2: Preinvestment (Dossiers + Reviews)
                # ====================================================================
                cursor = db.execute("""
                    SELECT dossier_id, project_id, request_id, stage, 
                           digest_sha256, content_json, created_at
                    FROM route_a_stage2_dossiers
                    WHERE project_id = ?
                    ORDER BY created_at DESC
                """, (project_id,))
                stage2_dossiers = [dict(row) for row in cursor.fetchall()]
                
                cursor = db.execute("""
                    SELECT review_id, dossier_id, project_id, request_id,
                           dossier_digest_sha256, review_digest_sha256, 
                           content_json, created_at
                    FROM route_a_stage2_reviews
                    WHERE project_id = ?
                    ORDER BY created_at DESC
                """, (project_id,))
                stage2_reviews = [dict(row) for row in cursor.fetchall()]
                
                # Construir historial para Stage 2
                if stage2_dossiers:
                    latest = stage2_dossiers[0]
                    all_decisions = []
                    
                    # Extraer decisiones de reviews
                    for review in stage2_reviews:
                        if review['dossier_id'] == latest['dossier_id']:
                            try:
                                review_content = json.loads(review['content_json'])
                                decision = review_content.get('decision', 'UNKNOWN')
                                all_decisions.append(decision)
                            except:
                                all_decisions.append('UNKNOWN')
                    
                    phase_evidence = PhaseEvidence(
                        stage="2",
                        dossier_digest=latest['digest_sha256'],
                        decision=all_decisions[-1] if all_decisions else "PENDING",
                        timestamp=latest['created_at'],
                        metadata={"dossier_id": latest['dossier_id'], "request_id": latest['request_id']},
                        is_complete=len(all_decisions) > 0 and all_decisions[-1] in {"APPROVED", "ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}
                    )
                    
                    history_chain["2"] = PhaseHistory(
                        latest=phase_evidence,
                        all_decisions=all_decisions,
                        all_transitions=stage2_dossiers
                    )
                
                # ====================================================================
                # STAGE 4: Feasibility (Dossiers + Reviews)
                # ====================================================================
                cursor = db.execute("""
                    SELECT dossier_id, project_id, request_id, stage,
                           digest_sha256, content_json, created_at
                    FROM route_a_stage4_dossiers
                    WHERE project_id = ?
                    ORDER BY created_at DESC
                """, (project_id,))
                stage4_dossiers = [dict(row) for row in cursor.fetchall()]
                
                cursor = db.execute("""
                    SELECT review_id, dossier_id, project_id, request_id,
                           dossier_digest_sha256, review_digest_sha256, 
                           content_json, created_at
                    FROM route_a_stage4_reviews
                    WHERE project_id = ?
                    ORDER BY created_at DESC
                """, (project_id,))
                stage4_reviews = [dict(row) for row in cursor.fetchall()]
                
                # Construir historial para Stage 4
                if stage4_dossiers:
                    latest = stage4_dossiers[0]
                    all_decisions = []
                    
                    # Extraer decisiones de reviews de Stage 4
                    for review in stage4_reviews:
                        if review['dossier_id'] == latest['dossier_id']:
                            try:
                                review_content = json.loads(review['content_json'])
                                decision = review_content.get('decision', 'UNKNOWN')
                                all_decisions.append(decision)
                            except:
                                all_decisions.append('UNKNOWN')
                    
                    phase_evidence = PhaseEvidence(
                        stage="4",
                        dossier_digest=latest['digest_sha256'],
                        decision=all_decisions[-1] if all_decisions else "PENDING",
                        timestamp=latest['created_at'],
                        metadata={"dossier_id": latest['dossier_id'], "request_id": latest['request_id']},
                        is_complete=len(all_decisions) > 0 and all_decisions[-1] in {"APPROVED", "ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}
                    )
                    
                    history_chain["4"] = PhaseHistory(
                        latest=phase_evidence,
                        all_decisions=all_decisions,
                        all_transitions=stage4_dossiers
                    )
                
        except Exception as e:
            print(f"[SQLiteUnifiedAdapter] Error al leer stores SQLite: {e}")
        
        return history_chain
    
    def get_requirements_for_project(self, project_id: str) -> List[Dict[str, Any]]:
        """
        Lee requisitos directamente desde specification_bundle_store o similar.
        Por ahora retorna lista vacía (se conectará cuando tengamos el schema de requisitos).
        """
        return []
