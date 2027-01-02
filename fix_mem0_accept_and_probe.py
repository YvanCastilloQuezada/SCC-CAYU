#!/usr/bin/env python3
"""
Añade el header Accept requerido por el servidor MCP de Mem0
y prueba la conexión con CAYU 0.28.0.
Uso:
    cd /home/arki/SCC-CAYU
    python3 fix_mem0_accept_and_probe.py
"""
from pathlib import Path
import os
import sys, subprocess

REPO = Path.cwd()
KEY = os.environ.get("MEM0_API_KEY", "").strip()
if not KEY:
    raise RuntimeError("MEM0_API_KEY no está configurada")

probe = REPO / "cayu-app/probe_mem0_accept.py"
probe.write_text(f'''#!/usr/bin/env python3
import asyncio, sys
from cayu.mcp import McpServerSpec, connect_mcp_toolset

spec = McpServerSpec(
    name="Mem0",
    connection_id="mem0",
    url="https://mcp.mem0.ai/mcp/",
    headers={{
        "Authorization": "Token {KEY}",
        "Accept": "application/json, text/event-stream",
    }},
)

async def main():
    print("Conectando a Mem0 con header Accept...")
    try:
        toolset = await connect_mcp_toolset(spec)
    except Exception as e:
        print(f"CONEXIÓN FALLÓ: {{type(e).__name__}}: {{e}}")
        sys.exit(2)

    tools = getattr(toolset, "tools", None) or []
    manifest_hash = getattr(toolset, "manifest_hash", None)
    print(f"CONEXIÓN OK. tools={{len(tools)}} manifest_hash={{manifest_hash}}")
    for t in tools[:10]:
        print(f"  - {{getattr(t, 'name', t)}}")
    await toolset.close()

asyncio.run(main())
''', encoding="utf-8")

venv_python = REPO / "cayu-app/.venv/bin/python"
result = subprocess.run([str(venv_python), str(probe)], capture_output=True, text=True)
print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr)
