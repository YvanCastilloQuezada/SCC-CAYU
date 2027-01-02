#!/usr/bin/env python3
from __future__ import annotations
import subprocess, sys
from pathlib import Path

ROOT = Path.home() / "SCC-CAYU"
CAYU = ROOT / "cayu-app"
VENV = CAYU / ".venv" / "bin" / "python"
BRANCH = "feat/a6-a7-producer-endpoint"
BASE = "feature/opc-agent-catalog-v1"
INIT = CAYU / "integrations" / "http" / "__init__.py"
IMPORT_ANCHOR = "from integrations.http.generated.knowledge import router as knowledge_router"
ROUTE_ANCHOR = '    @router.get("/agent")'
IMPORT_LINE = "from integrations.http.specification_engineering import handle_scc_specification_engineering"
ROUTE_BLOCK = (
    '    @router.post("/internal/scc/specification-engineering")\n'
    "    async def submit_scc_specification_engineering(\n"
    "        payload: dict[str, Any],\n"
    "        request: Request,\n"
    "    ) -> dict[str, Any]:\n"
    '        """Machine-to-machine SCC dispatch for the A6/A7 specification producer."""\n'
    "        return await handle_scc_specification_engineering(app, payload, request)\n\n"
)

def run(cmd, check=True, cwd=None):
    print("$ " + " ".join(cmd))
    r = subprocess.run(cmd, cwd=str(cwd or ROOT))
    if check and r.returncode != 0:
        raise SystemExit("Fallo en: " + " ".join(cmd))
    return r.returncode

def main() -> int:
    run(["git", "switch", "-C", BRANCH, BASE])
    src = INIT.read_text()
    if "specification-engineering" in src:
        print("[!] Endpoint ya cableado. No se duplica.")
    else:
        if IMPORT_ANCHOR not in src or ROUTE_ANCHOR not in src:
            raise SystemExit("[!] Anclas no encontradas en __init__.py.")
        src = src.replace(IMPORT_ANCHOR, IMPORT_ANCHOR + "\n" + IMPORT_LINE, 1)
        src = src.replace(ROUTE_ANCHOR, ROUTE_BLOCK + ROUTE_ANCHOR, 1)
        INIT.write_text(src)
        print("[OK] __init__.py cableado.")
    if not VENV.exists():
        raise SystemExit("[!] Falta cayu-app/.venv. Ejecuta: cd cayu-app && uv sync")
    run([str(VENV), "-m", "pytest", "-q", "tests/test_specification_engineering_endpoint.py"], cwd=CAYU)
    run([str(VENV), "-m", "pytest", "-q", "tests/test_specification_service.py"], cwd=CAYU)
    run(["git", "add",
         "cayu-app/integrations/http/specification_engineering.py",
         "cayu-app/integrations/http/__init__.py",
         "cayu-app/tests/test_specification_engineering_endpoint.py",
         "scripts/apply_a6_a7_endpoint.py"])
    run(["git", "commit", "-m",
         "feat(cayu): expose A6/A7 specification producer as SCC dispatch endpoint\n\n"
         "- New handler integrations/http/specification_engineering.py reuses the\n"
         "  existing compile_and_execute_specification_engineering_from_scc path.\n"
         "- Wired into build_router as POST /internal/scc/specification-engineering,\n"
         "  mirroring the proven opportunity-evaluations auth pattern\n"
         "  (CAYU_SCC_DISPATCH_TOKEN + hmac.compare_digest + fail-closed 503).\n"
         "- Boundary tests: 503/401/422 and happy path keeps approval_granted,\n"
         "  snapshot_created and execution_authorized false.\n"
         "- No production approval, no Snapshot, no dispatch authorization."])
    run(["git", "push", "-u", "origin", BRANCH])
    print("[LISTO] " + BRANCH)
    return 0

if __name__ == "__main__":
    sys.exit(main())
