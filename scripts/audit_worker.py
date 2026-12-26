#!/usr/bin/env python3
"""Periodic integrity audit for SCC artifacts (adopted from Ruflo background workers)."""
from __future__ import annotations

import hashlib
import os
import sqlite3
import sys
from pathlib import Path

SCC_DB = os.environ.get("SCC_DB_PATH", "/tmp/scc-phase-d/scc.sqlite3")


def audit_artifacts() -> list[dict]:
    if not Path(SCC_DB).exists():
        return [{"issue": "DB_MISSING", "path": SCC_DB}]
    conn = sqlite3.connect(SCC_DB)
    conn.row_factory = sqlite3.Row
    try:
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()]
        artifact_table = next((t for t in tables if "artifact" in t.lower()), None)
        if not artifact_table:
            return [{"issue": "NO_ARTIFACT_TABLE", "tables": tables}]
        rows = conn.execute(f"SELECT * FROM {artifact_table}").fetchall()
        discrepancies = []
        for row in rows:
            rd = dict(row)
            path_val = rd.get("path") or rd.get("file_path") or rd.get("location")
            digest_val = rd.get("digest") or rd.get("sha256") or rd.get("content_digest_sha256")
            if path_val and digest_val:
                p = Path(path_val)
                if not p.exists():
                    discrepancies.append({"issue": "FILE_MISSING", "artifact_id": rd.get("artifact_id", "?"), "path": str(p)})
                else:
                    actual = hashlib.sha256(p.read_bytes()).hexdigest()
                    if actual != digest_val:
                        discrepancies.append({"issue": "HASH_MISMATCH", "artifact_id": rd.get("artifact_id", "?"), "expected": digest_val, "actual": actual})
        return discrepancies
    finally:
        conn.close()


def main() -> int:
    discrepancies = audit_artifacts()
    if discrepancies:
        print(f"[AUDIT] {len(discrepancies)} discrepancias:")
        for d in discrepancies:
            print(f"  - {d}")
        return 1
    print("[AUDIT] OK: todos los artifacts verificados")
    return 0


if __name__ == "__main__":
    sys.exit(main())
