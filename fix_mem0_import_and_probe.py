#!/usr/bin/env python3
"""
Corrige el import de HttpMcpClient y LocalEnvVault en el probe de Mem0
y ejecuta la prueba de conexión con CAYU 0.28.0.
Requiere: MEM0_API_KEY exportada en la shell.
Uso:
    cd /home/arki/SCC-CAYU
    export MEM0_API_KEY="m0-tu-api-key"
    python3 fix_mem0_import_and_probe.py
"""
from pathlib import Path
import sys, os, subprocess

REPO = Path.cwd()

if not os.environ.get("MEM0_API_KEY"):
    print("ERROR: MEM0_API_KEY no está exportada.")
    print("Ejecuta: export MEM0_API_KEY='m0-tu-api-key'")
    sys.exit(1)

probe_script = REPO / "cayu-app/probe_mem0_auth.py"
probe_script.write_text('''#!/usr/bin/env python3
import asyncio, sys
from cayu.mcp import HttpMcpClient, McpServerSpec, connect_mcp_toolset
from cayu.vaults import LocalEnvVault, SecretRef

vault = LocalEnvVault({"mem0_api_key": "MEM0_API_KEY"})

spec = McpServerSpec(
    name="Mem0",
    connection_id="mem0",
    url="https://mcp.mem0.ai/mcp/",
    secret_headers={"Authorization": SecretRef(name="mem0_api_key")},
)

async def main():
    print(f"Intentando conectar MCP con auth: {spec.name} -> {spec.url}")
    try:
        toolset = await connect_mcp_toolset(
            spec,
            client=HttpMcpClient(secret_resolver=vault),
        )
    except Exception as e:
        print(f"CONEXIÓN FALLÓ: {type(e).__name__}: {e}")
        sys.exit(2)

    tools = getattr(toolset, "tools", None) or []
    manifest_hash = getattr(toolset, "manifest_hash", None)
    print(f"CONEXIÓN OK. tools={len(tools)} manifest_hash={manifest_hash}")
    for t in tools[:10]:
        print(f"  - {getattr(t, 'name', t)}")
    await toolset.close()

asyncio.run(main())
''', encoding="utf-8")

venv_python = REPO / "cayu-app/.venv/bin/python"
if not venv_python.exists():
    print(f"ERROR: no existe {venv_python}")
    sys.exit(1)

print(f"Ejecutando prueba con: {venv_python}")
result = subprocess.run([str(venv_python), str(probe_script)], capture_output=True, text=True)
print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr)
sys.exit(result.returncode)
