#!/usr/bin/env python3
"""
Corrige el bloque Mem0 en generated_capabilities.py para incluir
secret_headers con SecretRef, y prueba la conexión MCP usando
HttpMcpClient + LocalEnvVault.
Requiere: variable de entorno MEM0_API_KEY exportada en la shell.
Uso:
    cd /home/arki/SCC-CAYU
    export MEM0_API_KEY="m0-tu-api-key"
    python3 fix_mem0_auth_and_probe.py
"""
from pathlib import Path
import re, sys, os, subprocess

REPO = Path.cwd()
TARGET = REPO / "cayu-app/integrations/generated_capabilities.py"

if not TARGET.exists():
    print(f"ERROR: no existe {TARGET}")
    sys.exit(1)

if not os.environ.get("MEM0_API_KEY"):
    print("ERROR: MEM0_API_KEY no está exportada en esta shell.")
    print("Ejecuta: export MEM0_API_KEY='m0-tu-api-key'")
    sys.exit(1)

txt = TARGET.read_text(encoding="utf-8", errors="replace")

# Bloque corregido con secret_headers
new_block = '''    "mem0": McpServerSpec(
        name="Mem0",
        connection_id="mem0",
        url="https://mcp.mem0.ai/mcp/",
        secret_headers={"Authorization": SecretRef(name="mem0_api_key")},
    ),'''

pattern = re.compile(r'    "mem0": McpServerSpec\(.*?\),', re.DOTALL)
if not pattern.search(txt):
    print("ERROR: no se encontró bloque mem0")
    sys.exit(1)

new_txt = pattern.sub(new_block, txt, count=1)
TARGET.write_text(new_txt, encoding="utf-8")
print("Mem0 corregido: url con barra final + secret_headers Authorization")

# Ejecutar prueba con el Python del .venv
probe_script = REPO / "cayu-app/probe_mem0_auth.py"
probe_script.write_text('''#!/usr/bin/env python3
import asyncio, sys, os
from cayu import HttpMcpClient, LocalEnvVault, McpServerSpec, SecretRef, connect_mcp_toolset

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

print(f"\nEjecutando prueba con: {venv_python}")
result = subprocess.run([str(venv_python), str(probe_script)], capture_output=True, text=True)
print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr)
sys.exit(result.returncode)
