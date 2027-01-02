#!/usr/bin/env python3
"""
Sonda de verificación de esqueletos MCP generados.
NO modifica CAYU. NO instala nada. Solo inspecciona generated_capabilities.py
y reporta qué entradas MCP están completas vs. pendientes.
Uso:
    cd /home/arki/SCC-CAYU
    python3 generated_capabilities_probe.py
"""
from pathlib import Path
import re, sys

REPO = Path.cwd()
TARGET = REPO / "cayu-app/integrations/generated_capabilities.py"

if not TARGET.exists():
    print(f"ERROR: no existe {TARGET}")
    sys.exit(1)

txt = TARGET.read_text(encoding="utf-8", errors="replace")

# Buscar bloques McpServerSpec(...)
blocks = re.findall(r"McpServerSpec\s*\((.*?)\),", txt, re.DOTALL)
print(f"Bloques McpServerSpec encontrados: {len(blocks)}")

for i, b in enumerate(blocks, 1):
    name = re.search(r'name="([^"]+)"', b)
    cid = re.search(r'connection_id="([^"]+)"', b)
    has_pending = "<PENDIENTE" in b
    has_url = 'url="' in b and "<PENDIENTE" not in re.search(r'url="([^"]*)"', b).group(1) if 'url="' in b else False
    has_cmd = 'command=[' in b and "<PENDIENTE" not in b
    print(f"\n[{i}] name={name.group(1) if name else '??'} connection_id={cid.group(1) if cid else 'FALTA'}")
    print(f"    pending={has_pending} url_completa={has_url} command_completo={has_cmd}")
    if has_pending:
        print("    ESTADO: BLOQUEADO (completar command/url real)")
    else:
        print("    ESTADO: LISTO PARA PROBAR CONEXIÓN")
