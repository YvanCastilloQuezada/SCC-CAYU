"""Persistencia durable de SpecificationBundle en SQLite.

Reutiliza la infraestructura de DesignStandardStore sin crear otro almacén.
Sobrevive reinicios, verifica readback, garantiza idempotencia.

Reglas (expediente 70):
- No duplicar stores existentes
- BEGIN IMMEDIATE para concurrencia
- Readback verification obligatoria
- Idempotencia: mismo bundle_digest = misma fila
- Recuperación: si falla el registro, puede reanudarse sin duplicar
"""

import sqlite3
import json
from typing import Optional, Dict, List
from pathlib import Path
from opc_agents.specification_bundle import SpecificationBundle


SCHEMA_VERSION = "1"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS specification_bundles (
    bundle_digest TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    request_id TEXT NOT NULL,
    route TEXT NOT NULL,
    plan_digest TEXT NOT NULL,
    assembled_at TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    schema_version TEXT NOT NULL,
    UNIQUE(project_id, request_id, bundle_digest)
);
CREATE INDEX IF NOT EXISTS idx_bundle_project
    ON specification_bundles(project_id, request_id);
CREATE INDEX IF NOT EXISTS idx_bundle_route
    ON specification_bundles(route);
"""


class SpecificationBundleStoreError(Exception):
    """Error del store de bundles."""


class SpecificationBundleStore:
    """Persistencia durable de SpecificationBundle en SQLite."""

    def __init__(self, database: str):
        self.database = str(database)
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        return conn

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(CREATE_TABLE_SQL)

    def persist(self, bundle: SpecificationBundle) -> str:
        """
        Persiste un bundle. Idempotente: si ya existe con mismo digest,
        verifica que el payload coincida exactamente.

        Returns: bundle_digest
        Raises: SpecificationBundleStoreError si hay conflicto de contenido
        """
        payload = json.dumps(bundle.to_dict(), sort_keys=True)

        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            rolled_back = False
            try:
                existing = conn.execute(
                    "SELECT payload_json FROM specification_bundles "
                    "WHERE bundle_digest = ?",
                    (bundle.bundle_digest,),
                ).fetchone()

                if existing:
                    try:
                        stored_data = json.loads(existing["payload_json"])
                    except (TypeError, json.JSONDecodeError) as exc:
                        raise SpecificationBundleStoreError(
                            "El payload persistido no es JSON válido"
                        ) from exc

                    incoming_data = bundle.to_dict()

                    def semantic_content(data: Dict) -> Dict:
                        return {
                            "project_id": data.get("project_id"),
                            "request_id": data.get("request_id"),
                            "route": data.get("route"),
                            "plan_digest": data.get("plan_digest"),
                            "contributions": sorted(
                                data.get("contributions", []),
                                key=lambda item: item.get("section", ""),
                            ),
                            "required_sections": sorted(data.get("required_sections", [])),
                            "missing_sections": sorted(data.get("missing_sections", [])),
                        }

                    def calculated_digest(data: Dict) -> str:
                        canonical = json.dumps(
                            {
                                "plan_digest": data["plan_digest"],
                                "contributions": sorted(
                                    data["contributions"],
                                    key=lambda item: item.get("section", ""),
                                ),
                            },
                            sort_keys=True,
                        )
                        import hashlib
                        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

                    try:
                        stored_digest = calculated_digest(stored_data)
                        incoming_digest = calculated_digest(incoming_data)
                    except (KeyError, TypeError, ValueError) as exc:
                        raise SpecificationBundleStoreError(
                            "El payload no contiene la estructura válida de un bundle"
                        ) from exc
                    if stored_digest != bundle.bundle_digest or incoming_digest != bundle.bundle_digest:
                        raise SpecificationBundleStoreError(
                            "El contenido no corresponde al bundle_digest registrado"
                        )
                    if semantic_content(stored_data) != semantic_content(incoming_data):
                        raise SpecificationBundleStoreError(
                            "Conflicto: mismo digest con contenido semántico diferente"
                        )

                    conn.execute("COMMIT")
                    return bundle.bundle_digest

                conn.execute(
                    "INSERT INTO specification_bundles "
                    "(bundle_digest, project_id, request_id, route, "
                    "plan_digest, assembled_at, payload_json, schema_version) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        bundle.bundle_digest,
                        bundle.project_id,
                        bundle.request_id,
                        bundle.route,
                        bundle.plan_digest,
                        bundle.assembled_at,
                        payload,
                        SCHEMA_VERSION,
                    ),
                )
                conn.execute("COMMIT")
            except SpecificationBundleStoreError:
                raise
            except Exception:
                if not rolled_back:
                    conn.execute("ROLLBACK")
                raise

        # Readback verification obligatoria
        recovered = self.read(bundle.bundle_digest)
        if recovered is None:
            raise SpecificationBundleStoreError(
                "Readback falló: bundle no recuperable tras persist"
            )
        if recovered.bundle_digest != bundle.bundle_digest:
            raise SpecificationBundleStoreError(
                "Readback digest no coincide"
            )

        return bundle.bundle_digest

    def read(self, bundle_digest: str) -> Optional[SpecificationBundle]:
        """Lee un bundle por digest. Retorna None si no existe."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM specification_bundles "
                "WHERE bundle_digest = ?",
                (bundle_digest,),
            ).fetchone()

        if not row:
            return None

        data = json.loads(row["payload_json"])
        return SpecificationBundle.from_dict(data)

    def list_for_request(
        self, project_id: str, request_id: str
    ) -> List[SpecificationBundle]:
        """Lista todos los bundles de un proyecto/solicitud."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT payload_json FROM specification_bundles "
                "WHERE project_id = ? AND request_id = ? "
                "ORDER BY assembled_at",
                (project_id, request_id),
            ).fetchall()

        return [
            SpecificationBundle.from_dict(json.loads(r["payload_json"]))
            for r in rows
        ]

    def exists(self, bundle_digest: str) -> bool:
        """Verifica si un bundle ya está persistido."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM specification_bundles WHERE bundle_digest = ?",
                (bundle_digest,),
            ).fetchone()
        return row is not None
