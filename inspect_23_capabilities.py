#!/usr/bin/env python3
"""
Inventario de las 23 capacidades de OpenCode en SCC-CAYU.
Solo lectura. No modifica archivos, bases de datos ni configuración.
Uso:
    cd /home/arki/SCC-CAYU
    python3 inspect_23_capabilities.py
"""

import os
import re
import sys
import json
from pathlib import Path

REPO = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()

DOC_PLAN = REPO / "docs/OPENCODE-23-CAPABILITIES-INTEGRATION-PLAN.md"
DOC_MATRIX = REPO / "docs/OPENCODE-23-CAPABILITIES-CONNECTION-MATRIX.md"
DOC_CANDIDATES = [
    REPO / "docs/INSTALLATION-REGISTER-24-PRODUCTS.md",
    REPO / "docs/PRODUCTS.md",
    REPO / "docs/OPENCODE-23-CAPABILITIES-INVENTORY.md",
]

def read_text(p: Path) -> str:
    if not p.exists():
        return ""
    return p.read_text(encoding="utf-8", errors="replace")

def parse_markdown_tables(text: str):
    rows = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("|") and line.endswith("|"):
            header = [c.strip() for c in line.strip("|").split("|")]
            sep = lines[i+1].strip() if i+1 < len(lines) else ""
            if re.match(r"^\|[\s:\-|]+\|$", sep):
                i += 2
                while i < len(lines) and lines[i].strip().startswith("|"):
                    cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                    if len(cells) == len(header):
                        rows.append(dict(zip(header, cells)))
                    i += 1
                continue
        i += 1
    return rows

def extract_numbered_list(text: str):
    items = []
    for m in re.finditer(r"^\s*(\d+)[\.\)]\s+(.+)$", text, re.MULTILINE):
        items.append((int(m.group(1)), m.group(2).strip()))
    return items

def normalize_table_items(rows):
    out = []
    name_keys = ("Producto", "Capacidad", "Nombre", "Herramienta", "Product", "Name")
    for r in rows:
        name = None
        for k in name_keys:
            if k in r and r[k]:
                name = r[k]
                break
        if name:
            out.append({"name": name, "raw": r})
    return out

def search_code_references(term: str):
    hits = []
    roots = [REPO / "cayu-app", REPO / "packages", REPO / "config", REPO / "scripts"]
    pattern = re.compile(re.escape(term), re.IGNORECASE)
    for root in roots:
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in (".venv", "__pycache__", ".git", "node_modules")]
            for fn in filenames:
                if not fn.endswith((".py", ".toml", ".yaml", ".yml", ".json", ".md", ".sh", ".env.example")):
                    continue
                p = Path(dirpath) / fn
                try:
                    txt = p.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    continue
                if pattern.search(txt):
                    hits.append(str(p.relative_to(REPO)))
                    if len(hits) >= 5:
                        return hits
    return hits

def main():
    print(f"Repositorio: {REPO}")
    print("=" * 78)

    plan_txt = read_text(DOC_PLAN)
    matrix_txt = read_text(DOC_MATRIX)

    print(f"[1] Plan:   {DOC_PLAN.relative_to(REPO) if DOC_PLAN.exists() else 'NO EXISTE'} ({len(plan_txt)} chars)")
    print(f"[2] Matriz: {DOC_MATRIX.relative_to(REPO) if DOC_MATRIX.exists() else 'NO EXISTE'} ({len(matrix_txt)} chars)")

    inventory = {}
    for src_name, txt in (("plan", plan_txt), ("matrix", matrix_txt)):
        rows = parse_markdown_tables(txt)
        for item in normalize_table_items(rows):
            inventory.setdefault(item["name"], {"sources": set(), "raw": {}})
            inventory[item["name"]]["sources"].add(src_name)
            inventory[item["name"]]["raw"].update(item["raw"])
        for num, text in extract_numbered_list(txt):
            key = text.split("—")[0].split("-")[0].strip()
            if key and len(key) < 90:
                inventory.setdefault(key, {"sources": set(), "raw": {}})
                inventory[key]["sources"].add(f"{src_name}#{num}")

    for cand in DOC_CANDIDATES:
        txt = read_text(cand)
        if not txt:
            continue
        rows = parse_markdown_tables(txt)
        for item in normalize_table_items(rows):
            inventory.setdefault(item["name"], {"sources": set(), "raw": {}})
            inventory[item["name"]]["sources"].add(cand.name)
            inventory[item["name"]]["raw"].update(item["raw"])

    print(f"\n[3] Capacidades detectadas en documentos: {len(inventory)}")
    print("=" * 78)

    for name in sorted(inventory.keys(), key=lambda s: s.lower()):
        info = inventory[name]
        refs = search_code_references(name)
        print(f"\n- {name}")
        print(f"  Fuentes: {', '.join(sorted(info['sources']))}")
        if info["raw"]:
            for k, v in info["raw"].items():
                if v and k.lower() != "name":
                    print(f"  {k}: {v}")
        if refs:
            print(f"  Ref. código/config: {len(refs)} -> {', '.join(refs[:3])}")
        else:
            print("  Ref. código/config: ninguna")

    print("\n" + "=" * 78)
    print("Nota: inventario documental + referencias textuales. NO confirma integración E2E.")
    print("Para integración real: revisar handlers CAYU registrados y pruebas ejecutadas.")

if __name__ == "__main__":
    main()
