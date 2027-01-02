"""Test simple de recovery activo del worker de verificación.

Verifica que _run_specification_verification_worker acepta los parámetros
de lease/recovery sin romper el comportamiento actual.
"""
from __future__ import annotations

import asyncio
import os
import tempfile
from pathlib import Path

from cayu.artifacts import LocalArtifactStore
from cayu.storage.sqlite import SQLiteTaskStore

from app import build_app
from operations.specification_verification_worker import (
    _run_specification_verification_worker,
)


def test_worker_accepts_recovery_parameters():
    """Worker acepta parámetros de lease/recovery con defaults que preservan comportamiento."""
    probes_json = '{"base_url":"https://127.0.0.1:8443","allowed_hosts":["127.0.0.1"],"probes":{}}'
    os.environ["SCC_SPECIFICATION_VERIFICATION_PROBES_JSON"] = probes_json
    
    try:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            database = tmp_path / "cayu.db"
            artifact_root = tmp_path / "artifacts"
            artifacts = LocalArtifactStore(
                root=artifact_root,
                store_id="recovery-test-store",
            )
            
            app = build_app(
                task_store=SQLiteTaskStore(database),
                artifact_store=artifacts,
            )
            
            try:
                import inspect
                sig = inspect.signature(_run_specification_verification_worker)
                params = sig.parameters
                
                assert "lease_seconds" in params, "Falta parámetro lease_seconds"
                assert "reconcile_abandoned_after_s" in params, "Falta parámetro reconcile_abandoned_after_s"
                assert "restart_abandoned" in params, "Falta parámetro restart_abandoned"
                assert "max_abandoned_restarts" in params, "Falta parámetro max_abandoned_restarts"
                
                assert params["lease_seconds"].default == 1800
                assert params["reconcile_abandoned_after_s"].default == 120
                assert params["restart_abandoned"].default == True
                assert params["max_abandoned_restarts"].default == 2
                
                print("✅ Worker acepta parámetros de recovery con defaults correctos")
            
            finally:
                asyncio.run(app.aclose())
    
    finally:
        os.environ.pop("SCC_SPECIFICATION_VERIFICATION_PROBES_JSON", None)
