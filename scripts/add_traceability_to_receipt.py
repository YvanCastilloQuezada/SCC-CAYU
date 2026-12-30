#!/usr/bin/env python3
"""Add BundleTraceability to execute_specification_plan receipt.

Modifies cayu-app/operations/specification_coordinator.py to:
1. Import TraceabilityBuilder
2. Build BundleTraceability from the bundle after line 404
3. Add bundle_traceability dict to the receipt

Idempotent: skips if already wired.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path.home() / "SCC-CAYU"
BRANCH = "feat/traceability-bundle-in-receipt"
BASE = "feature/opc-agent-catalog-v1"
COORDINATOR = ROOT / "cayu-app/operations/specification_coordinator.py"
TEST_PATH = ROOT / "cayu-app/tests/test_traceability_in_receipt.py"

# Imports to add after the existing imports block
IMPORT_BLOCK = """
from opc_agents.traceability import TraceabilityBuilder
"""

# Patch 1: add import after "from opc_agents.specification_bundle import"
IMPORT_ANCHOR = "from opc_agents.specification_bundle import"

# Patch 2: add bundle_traceability construction after "bundle = assemble_specification_bundle(contributions)"
BUNDLE_ANCHOR = "        bundle = assemble_specification_bundle(contributions)"
BUNDLE_PATCH = """        bundle = assemble_specification_bundle(contributions)
        bundle_traceability = TraceabilityBuilder.from_bundle(bundle)
        bundle_traceability_dict = {
            "contract": "scc.specification.bundle-traceability.v1",
            "bundle_digest": bundle_traceability.bundle_digest,
            "project_id": bundle_traceability.project_id,
            "request_id": bundle_traceability.request_id,
            "route": bundle_traceability.route,
            "trace_count": len(bundle_traceability.traces),
            "fully_traced": bundle_traceability.is_fully_traced(),
            "status_summary": bundle_traceability.get_status_summary(),
            "traceability_digest": bundle_traceability.traceability_digest,
            "incomplete_requirement_ids": [
                t.requirement_id for t in bundle_traceability.get_incomplete_traces()
            ],
        }"""

# Patch 3: add bundle_traceability to the receipt dict
RECEIPT_ANCHOR = '        "bundle_digest_sha256": bundle.digest_sha256,'
RECEIPT_PATCH = '''        "bundle_digest_sha256": bundle.digest_sha256,
        "bundle_traceability": bundle_traceability_dict,'''


def run(cmd: list[str], check: bool = True, cwd: Path | None = None) -> int:
    print("$ " + " ".join(cmd))
    result = subprocess.run(cmd, cwd=str(cwd or ROOT))
    if check and result.returncode != 0:
        raise SystemExit("Fallo en: " + " ".join(cmd))
    return result.returncode


def main() -> int:
    print("== 1/6 Creando rama ==")
    run(["git", "switch", "-C", BRANCH, BASE])

    print("\n== 2/6 Patching coordinator ==")
    src = COORDINATOR.read_text()

    if "bundle_traceability_dict" in src:
        print("[!] Ya está cableado. No se duplica.")
    else:
        if BUNDLE_ANCHOR not in src:
            raise SystemExit("[!] BUNDLE_ANCHOR no encontrado. Nada modificado.")
        if RECEIPT_ANCHOR not in src:
            raise SystemExit("[!] RECEIPT_ANCHOR no encontrado. Nada modificado.")

        # Add import
        if IMPORT_ANCHOR in src and "TraceabilityBuilder" not in src:
            src = src.replace(
                IMPORT_ANCHOR,
                IMPORT_ANCHOR + "\n" + IMPORT_BLOCK.strip(),
                1,
            )
            print("[OK] Import añadido.")
        elif "TraceabilityBuilder" in src:
            print("[OK] Import ya existe.")

        # Add bundle_traceability construction
        src = src.replace(BUNDLE_ANCHOR, BUNDLE_PATCH, 1)
        print("[OK] bundle_traceability construction añadido.")

        # Add to receipt
        src = src.replace(RECEIPT_ANCHOR, RECEIPT_PATCH, 1)
        print("[OK] bundle_traceability añadido al receipt.")

        COORDINATOR.write_text(src)

    print("\n== 3/6 Escribiendo test ==")
    TEST_PATH.write_text('''"""Test: execute_specification_plan receipt incluye BundleTraceability."""
from __future__ import annotations

import pytest
from opc_agents.specification_bundle import SpecificationBundle
from opc_agents.traceability import TraceabilityBuilder


def test_bundle_traceability_construction():
    """TraceabilityBuilder.from_bundle produce BundleTraceability con digest determinista."""
    bundle = SpecificationBundle(
        project_id="proj-001",
        request_id="req-001",
        route="A",
        contributions=[
            {
                "section": "FR",
                "requirements": [
                    {"id": "FR-001", "description": "First", "acceptance_criteria": ["AC1"]},
                    {"id": "FR-002", "description": "Second", "acceptance_criteria": ["AC2"]},
                ],
            }
        ],
    )
    traceability = TraceabilityBuilder.from_bundle(bundle)

    assert traceability.bundle_digest == bundle.bundle_digest
    assert traceability.project_id == "proj-001"
    assert traceability.request_id == "req-001"
    assert traceability.route == "A"
    assert len(traceability.traces) == 2
    assert traceability.is_fully_traced() is False
    assert traceability.get_status_summary()["PENDING"] == 2
    assert len(traceability.get_incomplete_traces()) == 2
    assert traceability.traceability_digest and len(traceability.traceability_digest) == 64


def test_bundle_traceability_is_deterministic():
    """Mismo bundle produce mismo traceability_digest."""
    bundle = SpecificationBundle(
        project_id="proj-001",
        request_id="req-001",
        route="A",
        contributions=[
            {
                "section": "FR",
                "requirements": [
                    {"id": "FR-001", "description": "First", "acceptance_criteria": ["AC1"]},
                ],
            }
        ],
    )
    t1 = TraceabilityBuilder.from_bundle(bundle)
    t2 = TraceabilityBuilder.from_bundle(bundle)
    assert t1.traceability_digest == t2.traceability_digest


def test_traceability_builder_import_in_coordinator():
    """El coordinator importa TraceabilityBuilder."""
    from operations import specification_coordinator as coord
    assert hasattr(coord, "TraceabilityBuilder")
''')
    print(f"[OK] {TEST_PATH.relative_to(ROOT)}")

    print("\n== 4/6 Ejecutando tests nuevos ==")
    run(
        [ROOT / "cayu-app/.venv/bin/python", "-m", "pytest", "-xvs",
         "tests/test_traceability_in_receipt.py"],
        cwd=ROOT / "cayu-app",
    )

    print("\n== 5/6 Regresión: coordinator tests ==")
    run(
        [ROOT / "cayu-app/.venv/bin/python", "-m", "pytest", "-q",
         "tests/test_specification_coordinator.py"],
        cwd=ROOT / "cayu-app",
    )

    print("\n== 6/6 Commit y push ==")
    run(["git", "add",
         "cayu-app/operations/specification_coordinator.py",
         "cayu-app/tests/test_traceability_in_receipt.py",
         "scripts/add_traceability_to_receipt.py"])
    run(["git", "commit", "-m",
         "feat(cayu): add BundleTraceability to specification plan receipt\n\n"
         "- execute_specification_plan now builds BundleTraceability from the\n"
         "  assembled SpecificationBundle via TraceabilityBuilder.from_bundle.\n"
         "- Receipt includes bundle_traceability dict with contract,\n"
         "  bundle_digest, project_id, request_id, route, trace_count,\n"
         "  fully_traced, status_summary, traceability_digest, and\n"
         "  incomplete_requirement_ids.\n"
         "- Adds test_traceability_in_receipt.py verifying construction,\n"
         "  determinism, and coordinator import.\n"
         "- No changes to traceability.py, specification_service.py, or SCC.\n"
         "- First step toward full requirement-to-evidence traceability\n"
         "  per dossier 70."])
    run(["git", "push", "-u", "origin", BRANCH])
    print("\n[LISTO] " + BRANCH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
