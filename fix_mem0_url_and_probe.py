#!/usr/bin/env python3
"""
Corrige la URL de Mem0 a la forma canónica con barra final
(https://mcp.mem0.ai/mcp/) y prueba la conexión MCP con CAYU 0.28.0.
NO modifica CAYU. NO registra agentes. Solo corrige el esqueleto y prueba.
Uso:
    cd /home/arki/SCC-CAYU
    python3 fix_mem0_url_and_probe.py
"""
from pathlib import Path
import re, sys, subprocess

REPO = Path.cwd()
TARGET = REPO / "cayu-app/integrations/generated_capabilities.py"

if not TARGET.exists():
    print(f"ERROR: no existe {TARGET}")
    sys.exit(1)

txt = TARGET.read_text(encoding="utf-8", errors="replace")

new_block = '''    "mem0": McpServerSpec(
        name="Mem0",
        connection_id="mem0",
        url="https://mcp.mem0.ai/mcp/",
    ),'''

pattern = re.compile(r'    "mem0": McpServerSpec\(.*?\),', re.DOTALL)
if not pattern.search(txt):
    print("ERROR: no se encontró bloque mem0")
    sys.exit(1)

new_txt = pattern.sub(new_block, txt, count=1)
TARGET.write_text(new_txt, encoding="utf-8")
print("Mem0 corregido: url=https://mcp.mem0.ai/mcp/ (con barra final)")

# Ejecutar prueba con el Python del .venv
probe_script = REPO / "cayu-app/probe_mem0_connection.py"
probe_script.write_text('''#!/usr/bin/env python3
import asyncio, sys
from cayu.mcp import McpServerSpec, connect_mcp_toolset

spec = McpServerSpec(
    name="Mem0",
    connection_id="mem0",
    url="https://mcp.mem0.ai/mcp/",
)

async def main():
    print(f"Intentando conectar MCP: {spec.name} -> {spec.url}")
    try:
        toolset = await connect_mcp_toolset(spec)
    except Exception as e:
        print(f"CONEXIÓN FALLÓ: {type(e).__name__}: {e}")
        sys.exit(2)

    tools = getattr(toolset, "tools", None) or []
    manifest_hash = getattr(toolset, "manifest_hash", None)
    print(f"CONEXIÓN OK. tools={len(tools)} manifest_hash={manifest_hash}")
    for t in tools[:10]:
        print(f"  - {getattr(t, 'name', t)}")

asyncio.run(main())
''', encoding="utf-8")

venv_python = REPO / "cayu-app/.venv/bin/python"
if not venv_python.exists():
    print(f"ERROR: no existe {venv_python}")
    sys.exit(1)

print(f"\nEjecutando prueba con: {venv_python}")
result = subprocess.run([str(venv_python), str(probe_script)], capture_output=True, text=True)
print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr)
sys.exit(result.returncode)
