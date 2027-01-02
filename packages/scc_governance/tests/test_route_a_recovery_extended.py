"""Low-level SQLite ledger persistence regressions.

These tests exercise the private insertion primitive in subprocesses. They do
NOT prove canonical Route A evidence gates, authorization, Snapshot binding,
QCID, or A12 acceptance. Those require dedicated integration tests.
"""
import json
import subprocess
import sys
import pytest
from pathlib import Path


def test_internal_ledger_insertion_survives_process_interruption(tmp_path):
    """
    Aceptar fases A1-A5 en proceso 1, interrumpir,
    reanudar A6-A10 en proceso 2.
    """
    db = tmp_path / "ledger_recovery.sqlite3"
    project_id = "proj-recovery"
    request_id = "req-recovery"
    
    # Script para aceptar una fase
    accept_phase_script = '''
import sys
from scc_core.route_a_ledger import SQLiteRouteALedger

database, project_id, request_id, phase_id, digest, decided_by = sys.argv[1:]
ledger = SQLiteRouteALedger(database)
record = ledger._accept_verified(
    project_id=project_id,
    request_id=request_id,
    phase_id=phase_id,
    digest_sha256=digest,
    decided_by=decided_by,
)
print(f"ACCEPTED:{record.phase_id}:{record.state}")
'''
    
    script_file = tmp_path / "accept_phase.py"
    script_file.write_text(accept_phase_script)
    
    # Proceso 1: aceptar fases A1-A5
    python_bin = sys.executable
    phases_1 = ["A1", "A2", "A3", "A4", "A5"]
    
    for phase in phases_1:
        digest = "a" * 64  # SHA-256 dummy
        result = subprocess.run(
            [python_bin, str(script_file), str(db), project_id, request_id, phase, digest, "owner"],
            capture_output=True, text=True, check=True,
            env={**__import__("os").environ, "PYTHONPATH": str(Path(__file__).parent.parent / "src")},
        )
        assert f"ACCEPTED:{phase}:ACCEPTED" in result.stdout
    
    # Verificar que las fases A1-A5 están persistidas
    verify_script = '''
import sys
from scc_core.route_a_ledger import SQLiteRouteALedger

database, project_id, request_id = sys.argv[1:]
ledger = SQLiteRouteALedger(database)
records = ledger.list_for_request(project_id=project_id, request_id=request_id)
for r in records:
    print(f"{r.phase_id}:{r.state}")
'''
    
    verify_file = tmp_path / "verify_phases.py"
    verify_file.write_text(verify_script)
    
    # Proceso 2: verificar fases A1-A5 y aceptar A6-A10
    result = subprocess.run(
        [python_bin, str(verify_file), str(db), project_id, request_id],
        capture_output=True, text=True, check=True,
        env={**__import__("os").environ, "PYTHONPATH": str(Path(__file__).parent.parent / "src")},
    )
    
    persisted_phases = result.stdout.strip().split("\n")
    assert len(persisted_phases) == 5
    for i, phase in enumerate(phases_1):
        assert f"{phase}:ACCEPTED" in persisted_phases[i]
    
    # Aceptar fases A6-A10 en proceso 2
    phases_2 = ["A6", "A7", "A8", "A9", "A10"]
    for phase in phases_2:
        digest = "b" * 64
        result = subprocess.run(
            [python_bin, str(script_file), str(db), project_id, request_id, phase, digest, "owner"],
            capture_output=True, text=True, check=True,
            env={**__import__("os").environ, "PYTHONPATH": str(Path(__file__).parent.parent / "src")},
        )
        assert f"ACCEPTED:{phase}:ACCEPTED" in result.stdout
    
    # Verificar que todas las fases A1-A10 están persistidas
    result = subprocess.run(
        [python_bin, str(verify_file), str(db), project_id, request_id],
        capture_output=True, text=True, check=True,
        env={**__import__("os").environ, "PYTHONPATH": str(Path(__file__).parent.parent / "src")},
    )
    
    all_phases = result.stdout.strip().split("\n")
    assert len(all_phases) == 10
    for i, phase in enumerate(phases_1 + phases_2):
        assert f"{phase}:ACCEPTED" in all_phases[i]


def test_internal_ledger_insertion_is_idempotent(tmp_path):
    """
    Aceptar la misma fase dos veces no duplica el registro.
    """
    db = tmp_path / "ledger_idempotent.sqlite3"
    project_id = "proj-idempotent"
    request_id = "req-idempotent"
    phase_id = "A1"
    digest = "a" * 64
    decided_by = "owner"
    
    accept_script = '''
import sys
from scc_core.route_a_ledger import SQLiteRouteALedger

database, project_id, request_id, phase_id, digest, decided_by = sys.argv[1:]
ledger = SQLiteRouteALedger(database)
record = ledger._accept_verified(
    project_id=project_id,
    request_id=request_id,
    phase_id=phase_id,
    digest_sha256=digest,
    decided_by=decided_by,
)
print(f"ACCEPTED:{record.phase_id}:{record.state}:{record.digest_sha256[:16]}")
'''
    
    script_file = tmp_path / "accept_phase.py"
    script_file.write_text(accept_script)
    
    python_bin = sys.executable
    
    # Proceso 1: aceptar A1
    result_1 = subprocess.run(
        [python_bin, str(script_file), str(db), project_id, request_id, phase_id, digest, decided_by],
        capture_output=True, text=True, check=True,
        env={**__import__("os").environ, "PYTHONPATH": str(Path(__file__).parent.parent / "src")},
    )
    assert f"ACCEPTED:{phase_id}:ACCEPTED" in result_1.stdout
    
    # Proceso 2: intentar aceptar A1 nuevamente (idempotente)
    result_2 = subprocess.run(
        [python_bin, str(script_file), str(db), project_id, request_id, phase_id, digest, decided_by],
        capture_output=True, text=True, check=True,
        env={**__import__("os").environ, "PYTHONPATH": str(Path(__file__).parent.parent / "src")},
    )
    assert f"ACCEPTED:{phase_id}:ACCEPTED" in result_2.stdout
    
    # Verificar que solo hay un registro de A1
    verify_script = '''
import sys
import sqlite3

database, project_id, request_id, phase_id = sys.argv[1:]
with sqlite3.connect(database) as conn:
    row = conn.execute(
        "SELECT COUNT(*) FROM route_a_phase_records WHERE project_id=? AND request_id=? AND phase_id=?",
        (project_id, request_id, phase_id),
    ).fetchone()
print(f"COUNT:{row[0]}")
'''
    
    verify_file = tmp_path / "verify_count.py"
    verify_file.write_text(verify_script)
    
    result = subprocess.run(
        [python_bin, str(verify_file), str(db), project_id, request_id, phase_id],
        capture_output=True, text=True, check=True,
        env={**__import__("os").environ, "PYTHONPATH": str(Path(__file__).parent.parent / "src")},
    )
    assert "COUNT:1" in result.stdout


def test_internal_ledger_insertion_rejects_missing_predecessor(tmp_path):
    """
    Intentar aceptar A3 sin A2 aceptado debe fallar.
    """
    db = tmp_path / "ledger_sequence.sqlite3"
    project_id = "proj-sequence"
    request_id = "req-sequence"
    
    accept_script = '''
import sys
from scc_core.route_a_ledger import SQLiteRouteALedger, RouteALedgerError

database, project_id, request_id, phase_id, digest, decided_by = sys.argv[1:]
ledger = SQLiteRouteALedger(database)
try:
    record = ledger._accept_verified(
        project_id=project_id,
        request_id=request_id,
        phase_id=phase_id,
        digest_sha256=digest,
        decided_by=decided_by,
    )
    print(f"ACCEPTED:{record.phase_id}")
except RouteALedgerError as e:
    print(f"ERROR:{e}")
'''
    
    script_file = tmp_path / "accept_phase.py"
    script_file.write_text(accept_script)
    
    python_bin = sys.executable
    
    # Intentar aceptar A3 sin A2
    result = subprocess.run(
        [python_bin, str(script_file), str(db), project_id, request_id, "A3", "a" * 64, "owner"],
        capture_output=True, text=True, check=True,
        env={**__import__("os").environ, "PYTHONPATH": str(Path(__file__).parent.parent / "src")},
    )
    assert "ERROR:" in result.stdout
    assert "A2" in result.stdout


def test_internal_ledger_seeded_records_survive_process_restart(tmp_path):
    """Readback only: seeded internal records are durable; this is NOT an A11 gate test."""
    # This deliberately seeds the private primitive and does not create an
    # authorization or Snapshot. It must not be counted as canonical A11 coverage.
    db = tmp_path / "ledger_a11.sqlite3"
    project_id = "proj-a11"
    request_id = "req-a11"
    
    # Aceptar fases A1-A10 primero
    accept_script = '''
import sys
from scc_core.route_a_ledger import SQLiteRouteALedger

database, project_id, request_id = sys.argv[1:]
ledger = SQLiteRouteALedger(database)
for i in range(1, 11):
    phase_id = f"A{i}"
    digest = "a" * 64
    ledger._accept_verified(
        project_id=project_id,
        request_id=request_id,
        phase_id=phase_id,
        digest_sha256=digest,
        decided_by="owner",
    )
print("A1-A10 ACCEPTED")
'''
    
    script_file = tmp_path / "accept_a1_a10.py"
    script_file.write_text(accept_script)
    
    python_bin = sys.executable
    
    # Proceso 1: aceptar A1-A10
    result = subprocess.run(
        [python_bin, str(script_file), str(db), project_id, request_id],
        capture_output=True, text=True, check=True,
        env={**__import__("os").environ, "PYTHONPATH": str(Path(__file__).parent.parent / "src")},
    )
    assert "A1-A10 ACCEPTED" in result.stdout
    
    # Proceso 2: verificar que A1-A10 están persistidas
    verify_script = '''
import sys
from scc_core.route_a_ledger import SQLiteRouteALedger

database, project_id, request_id = sys.argv[1:]
ledger = SQLiteRouteALedger(database)
records = ledger.list_for_request(project_id=project_id, request_id=request_id)
print(f"PHASES:{len(records)}")
for r in records:
    print(f"{r.phase_id}:{r.state}")
'''
    
    verify_file = tmp_path / "verify_a1_a10.py"
    verify_file.write_text(verify_script)
    
    result = subprocess.run(
        [python_bin, str(verify_file), str(db), project_id, request_id],
        capture_output=True, text=True, check=True,
        env={**__import__("os").environ, "PYTHONPATH": str(Path(__file__).parent.parent / "src")},
    )
    
    assert "PHASES:10" in result.stdout
    for i in range(1, 11):
        assert f"A{i}:ACCEPTED" in result.stdout
