#!/usr/bin/env python3
"""Record operational verification evidence (Section 16 + handoff note), commit and push.

Idempotent: does not duplicate the section/note if already present.
Adds only files that exist. Uses stdlib only.
"""
from __future__ import annotations

import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.home() / "SCC-CAYU"
ROUTE_FILE = ROOT / "00-RUTA-COMPLETA-E2E-SCC-CAYU.md"
HANDOFF_FILE = ROOT / "MASTER-PROJECT-HANDOFF.md"
BRANCH = "docs/specification-verification-operational-evidence"
BASE = "feature/opc-agent-catalog-v1"

ROUTE_MARKER = "## Secci\u00f3n 16 \u2014 Verificaci\u00f3n operativa real del worker de especificaciones (2026-12-29)"
HANDOFF_MARKER = "### Verificaci\u00f3n operativa real del worker de especificaciones \u2014 2026-12-29"

EVIDENCE = [
    ("Task ID", "specv_24ce0f9c831fcc8cba2a3e28cdd113f5"),
    ("Test case ID", "SPEC-FR-001-001-3333333333333333333333333333"),
    ("Runner ID", "scc.verification.runner.service-contract.dfed6d50868c8ca63e35baa1d944ae2d"),
    ("Artifact ID", "art_81889b30a9ee3726eae08f99c8bb2399"),
    ("Evidence digest", "863cdc0b54750fdd8ce9ad182ef011ba204d7b1372ffb5e08645901e77379c50"),
    ("Verification ID", "specvl_81889b30a9ee3726eae08f99c8bb2399"),
    ("Result", "PASS"),
    ("Terminal status", "SUCCEEDED"),
    ("execution_identity_verified", "true"),
    ("artifact_readback_verified", "true"),
    ("all_cases_passed_with_verified_evidence", "true"),
    ("covered_requirement_ids", '["FR-001"]'),
    ("uncovered_requirement_ids", "[]"),
    ("scc_review_status", "PENDING_SCC_REVIEW"),
    ("approval_granted", "false"),
    ("snapshot_created", "false"),
    ("execution_authorized", "false"),
]

PROBES_JSON = (
    '{\n'
    '  "base_url": "https://127.0.0.1:8443",\n'
    '  "allowed_hosts": ["127.0.0.1"],\n'
    '  "probes": {\n'
    '    "SPEC-FR-001-001-3333333333333333333333333333": {\n'
    '      "method": "GET",\n'
    '      "path": "/health",\n'
    '      "expected_status": 200,\n'
    '      "expected_body_sha256": "a29ee2b15c494311c52521766e44af56a3ad2248e7a8ab465e5206463c13d288"\n'
    '    }\n'
    '  }\n'
    '}'
)


def evidence_bullets() -> str:
    return "\n".join("- **%s:** `%s`" % (k, v) for k, v in EVIDENCE)


def route_section() -> str:
    now = datetime.now(timezone.utc).isoformat()
    return "\n\n---\n\n" + ROUTE_MARKER + "\n\n" + (
        "Fecha: " + now + "\n\n"
        "### Entorno\n\n"
        "- Host: `Arki-001` (local, no productivo).\n"
        "- CAYU 0.28.0 desde el HEAD `5af17fe6` de `" + BASE + "`.\n"
        "- Base de SCC: `scc-app/data/scc.sqlite3` (`SCC_DATABASE_PATH`).\n"
        "- Base de CAYU: `cayu-app/data/cayu.db` (`CAYU_DATABASE_URL`).\n"
        "- ArtifactStore: `standard-local-artifacts`.\n"
        "- Probe server: `https://127.0.0.1:8443/health` con certificado de `mkcert` (CA local en el almac\u00e9n de confianza del sistema).\n"
        "- Worker: `scc-specification-verification-2928545`.\n\n"
        "### Configuraci\u00f3n de probes\n\n```json\n" + PROBES_JSON + "\n```\n\n"
        "### Evidencia\n\n" + evidence_bullets() + "\n\n"
        "### L\u00edmites\n\n"
        "- La verificaci\u00f3n operativa real no aprueba la especificaci\u00f3n ni autoriza ejecuci\u00f3n. La aprobaci\u00f3n SCC, el Snapshot y la autorizaci\u00f3n son pasos separados con decisi\u00f3n humana/SCC.\n"
        "- `scc_review_status: PENDING_SCC_REVIEW` indica revisi\u00f3n SCC pendiente.\n"
        "- No se cre\u00f3 Snapshot ni se autoriz\u00f3 ejecuci\u00f3n.\n\n"
        "### Lecciones\n\n"
        "- Primer `BLOCKED`: `Connection refused` (probe server apagado).\n"
        "- Segundo `BLOCKED`: `SSLCertVerificationError` (certificado autofirmado no confiado por urllib).\n"
        "- Corregido con `mkcert` (CA local en el almac\u00e9n de confianza del sistema, certificado firmado para `127.0.0.1`).\n"
        "- No se us\u00f3 HTTP ni un opener sin verificaci\u00f3n de certificado (violar\u00eda el contrato de seguridad del runbook).\n"
        "- `execute_planned_specification_verifications` es idempotente por `test_case_id`; para forzar una nueva corrida con el probe arreglado se us\u00f3 un nuevo `test_case_id`.\n\n"
        "### Criterios de aceptaci\u00f3n cumplidos\n\n"
        "- Verificaci\u00f3n operativa real en host desplegado, almacenes persistentes reales y endpoints HTTPS reales.\n"
        "- Probe HTTPS real con certificado confiable (`mkcert`).\n"
        "- Worker `specification_verification` real, registry desde `SCC_SPECIFICATION_VERIFICATION_PROBES_JSON`.\n"
        "- Task ID determinista, terminal `SUCCEEDED`, result `PASS`.\n"
        "- Evidencia persistida en ArtifactStore y le\u00edda de nuevo; digest SHA-256 verificado.\n"
        "- Link de verificaci\u00f3n vinculado a proyecto, request, ruta, requisito, contribution digest y test_case_id exactos.\n"
        "- Receipt recuperable en segunda lectura sin duplicar la tarea.\n"
        "- `approval_granted=false`, `snapshot_created=false`, `execution_authorized=false`.\n"
    )


def handoff_note() -> str:
    return "\n\n" + HANDOFF_MARKER + "\n\n" + (
        "Se ejecut\u00f3 la verificaci\u00f3n operativa real del worker de especificaciones en el host local Arki-001, con almacenes persistentes reales (SCC `scc-app/data/scc.sqlite3`, CAYU `cayu-app/data/cayu.db`, ArtifactStore `standard-local-artifacts`) y endpoint HTTPS real (`https://127.0.0.1:8443/health`) con certificado de `mkcert`.\n\n"
        "**Resultado:**\n\n" + evidence_bullets() + "\n\n"
        "**L\u00edmites:**\n\n"
        "- La verificaci\u00f3n operativa real no aprueba la especificaci\u00f3n ni autoriza ejecuci\u00f3n. Aprobaci\u00f3n SCC, Snapshot y autorizaci\u00f3n son pasos separados con decisi\u00f3n humana/SCC.\n"
        "- `scc_review_status: PENDING_SCC_REVIEW`. No se cre\u00f3 Snapshot ni se autoriz\u00f3 ejecuci\u00f3n.\n\n"
        "**Lecciones:**\n\n"
        "- Primer `BLOCKED`: `Connection refused`. Segundo: `SSLCertVerificationError`. Corregido con `mkcert` (CA local en el almac\u00e9n de confianza del sistema). No se us\u00f3 HTTP ni un opener sin verificaci\u00f3n de certificado.\n"
    )


def run(cmd, check=True):
    print("$ " + " ".join(cmd))
    r = subprocess.run(cmd, cwd=str(ROOT))
    if check and r.returncode != 0:
        raise SystemExit("Fallo en: " + " ".join(cmd))
    return r.returncode


def main() -> int:
    print("== 1/5 Creando rama ==")
    run(["git", "switch", "-C", BRANCH, BASE])

    print("\n== 2/5 Secci\u00f3n 16 en 00-RUTA-COMPLETA-E2E-SCC-CAYU.md ==")
    text = ROUTE_FILE.read_text()
    if ROUTE_MARKER in text:
        print("[!] Ya existe la secci\u00f3n 16. No se duplica.")
    else:
        ROUTE_FILE.write_text(text.rstrip() + route_section())
        print("[OK] Secci\u00f3n 16 a\u00f1adida.")

    print("\n== 3/5 Nota en MASTER-PROJECT-HANDOFF.md ==")
    text = HANDOFF_FILE.read_text()
    if HANDOFF_MARKER in text:
        print("[!] Ya existe la nota. No se duplica.")
    else:
        HANDOFF_FILE.write_text(text.rstrip() + handoff_note())
        print("[OK] Nota a\u00f1adida.")

    print("\n== 4/5 git status ==")
    run(["git", "status", "--short"], check=False)

    print("\n== 5/5 add + commit + push ==")
    to_add = ["00-RUTA-COMPLETA-E2E-SCC-CAYU.md", "MASTER-PROJECT-HANDOFF.md"]
    for extra in ("scripts/prepare_specification_verification_environment.py",
                  "scripts/probe_https_server.py",
                  "scripts/record_operational_verification_evidence.py"):
        if (ROOT / extra).exists():
            to_add.append(extra)
    run(["git", "add"] + to_add)
    msg = (
        "docs(specification): record operational verification evidence (PASS, SUCCEEDED)\n\n"
        "- Section 16 in 00-RUTA-COMPLETA-E2E-SCC-CAYU.md with operational evidence: "
        "task_id specv_24ce0f9c831fcc8cba2a3e28cdd113f5, test_case_id SPEC-FR-001-001-3333333333333333333333333333, "
        "artifact_id art_81889b30a9ee3726eae08f99c8bb2399, evidence_digest "
        "863cdc0b54750fdd8ce9ad182ef011ba204d7b1372ffb5e08645901e77379c50, result PASS, terminal SUCCEEDED, "
        "execution_identity_verified true, artifact_readback_verified true, all_cases_passed_with_verified_evidence true, "
        "covered_requirement_ids FR-001.\n"
        "- Note in MASTER-PROJECT-HANDOFF.md with the same evidence.\n"
        "- Limits: does NOT approve the specification, create a Snapshot, or authorize execution. SCC review PENDING.\n"
        "- Lessons: BLOCKED first Connection refused, then SSLCertVerificationError; fixed with mkcert (local CA in system trust store)."
    )
    run(["git", "commit", "-m", msg])
    run(["git", "push", "-u", "origin", BRANCH])

    print("\n[LISTO] Rama push: " + BRANCH)
    print("Siguiente: crear la PR con gh pr create --base " + BASE + " --head " + BRANCH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
