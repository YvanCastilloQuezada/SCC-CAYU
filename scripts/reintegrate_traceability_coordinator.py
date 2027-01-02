#!/usr/bin/env python3
"""Re-integrate BundleTraceability into execute_specification_plan receipt.

Now that TraceabilityBuilder supports SpecificationContribution dataclasses,
this patch safely adds bundle_traceability to the coordinator receipt.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path.home() / "SCC-CAYU"
BRANCH = "feat/traceability-integration-coordinator"
BASE = "feature/opc-agent-catalog-v1"
COORDINATOR = ROOT / "cayu-app/operations/specification_coordinator.py"


def run(cmd: list[str], check: bool = True, cwd: Path | None = None) -> int:
    print("$ " + " ".join(str(c) for c in cmd))
    result = subprocess.run([str(c) for c in cmd], cwd=str(cwd or ROOT))
    if check and result.returncode != 0:
        raise SystemExit("Fallo en: " + " ".join(str(c) for c in cmd))
    return result.returncode


def main() -> int:
    print("== 1/6 Creando rama ==")
    run(["git", "switch", "-C", BRANCH, BASE])

    print("\n== 2/6 Leyendo coordinator ==")
    src = COORDINATOR.read_text()

    if "bundle_traceability_dict" in src:
        print("[!] Ya está integrado. No se duplica.")
    else:
        # 1. Añadir import
        import_anchor = "from opc_agents.design_package_bridge import build_requirements_artifact_payload"
        if import_anchor in src and "TraceabilityBuilder" not in src:
            src = src.replace(
                import_anchor,
                import_anchor + "\nfrom opc_agents.traceability import TraceabilityBuilder",
                1,
            )
            print("[OK] Import de TraceabilityBuilder añadido.")

        # 2. Añadir construcción después de assemble_specification_bundle
        bundle_anchor = "        bundle = assemble_specification_bundle(contributions)"
        bundle_patch = """        bundle = assemble_specification_bundle(contributions)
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
        
        if bundle_anchor not in src:
            raise SystemExit("[!] bundle_anchor no encontrado. Nada modificado.")
        src = src.replace(bundle_anchor, bundle_patch, 1)
        print("[OK] Construcción de bundle_traceability añadida.")

        # 3. Añadir al receipt dict
        receipt_anchor = '        "bundle_digest_sha256": bundle.digest_sha256,'
        receipt_patch = '''        "bundle_digest_sha256": bundle.digest_sha256,
        "bundle_traceability": bundle_traceability_dict,'''
        
        if receipt_anchor not in src:
            raise SystemExit("[!] receipt_anchor no encontrado. Nada modificado.")
        src = src.replace(receipt_anchor, receipt_patch, 1)
        print("[OK] bundle_traceability añadido al receipt dict.")

        COORDINATOR.write_text(src)

    print("\n== 3/6 Ejecutando tests que antes fallaban por AttributeError ==")
    # Estos son los tests que fallaban con "'SpecificationContribution' object has no attribute 'get'"
    run(
        [ROOT / "cayu-app/.venv/bin/python", "-m", "pytest", "-xvs", 
         "cayu-app/tests/test_specification_contribution_worker.py::test_specification_worker_executes_task_in_independent_process_and_reopens_sqlite"],
        cwd=ROOT,
    )
    run(
        [ROOT / "cayu-app/.venv/bin/python", "-m", "pytest", "-xvs",
         "cayu-app/tests/test_specification_contribution_worker.py::test_project_director_specification_is_published_and_read_back_from_real_scc_process"],
        cwd=ROOT,
    )

    print("\n== 4/6 Regresión: coordinator tests ==")
    run(
        [ROOT / "cayu-app/.venv/bin/python", "-m", "pytest", "-q",
         "cayu-app/tests/test_specification_coordinator.py"],
        cwd=ROOT,
    )

    print("\n== 5/6 Commit y push ==")
    run(["git", "add", "cayu-app/operations/specification_coordinator.py"])
    run(["git", "commit", "-m", 
         "feat(cayu): re-integrate BundleTraceability into specification plan receipt\n\n"
         "- Now that TraceabilityBuilder.from_bundle supports SpecificationContribution\n"
         "  dataclass objects (via PR #78), it is safe to build bundle_traceability\n"
         "  in execute_specification_plan.\n"
         "- Receipt now includes bundle_traceability dict with contract, bundle_digest,\n"
         "  project_id, request_id, route, trace_count, fully_traced, status_summary,\n"
         "  traceability_digest, and incomplete_requirement_ids.\n"
         "- Resolves the AttributeError that caused the revert in the previous attempt.\n"
         "- Tests that previously failed with 'object has no attribute get' now pass."])
    run(["git", "push", "-u", "origin", BRANCH])
    
    print("\n[LISTO] " + BRANCH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
