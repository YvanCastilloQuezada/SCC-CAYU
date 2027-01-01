#!/usr/bin/env python3
"""
Diagnóstico del header Authorization que acepta Mem0 MCP.
Prueba 3 formatos con curl y luego ejecuta el probe de CAYU con el que funcione.
Requiere: MEM0_API_KEY exportada (solo la clave, sin prefijo).
Uso:
    cd /home/arki/SCC-CAYU
    export MEM0_API_KEY="m0-tu-api-key-real"
    python3 diagnose_mem0_auth.py
"""
import os, sys, subprocess
from pathlib import Path

REPO = Path.cwd()
KEY = os.environ.get("MEM0_API_KEY", "")

if not KEY:
    print("ERROR: MEM0_API_KEY no está exportada.")
    sys.exit(1)

# Limpiar prefijo si el usuario lo incluyó
if KEY.startswith("Token "):
    KEY = KEY[6:]
    print("Nota: se eliminó el prefijo 'Token ' de MEM0_API_KEY")
if KEY.startswith("Bearer "):
    KEY = KEY[7:]
    print("Nota: se eliminó el prefijo 'Bearer ' de MEM0_API_KEY")

URL = "https://mcp.mem0.ai/mcp/"

def test_curl(auth_value, label):
    print(f"\n--- Probando {label}: Authorization: {auth_value[:30]}... ---")
    cmd = [
        "curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
        "-X", "POST", URL,
        "-H", f"Authorization: {auth_value}",
        "-H", "Content-Type: application/json",
        "-d", '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}'
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    code = result.stdout.strip()
    print(f"HTTP {code}")
    return code

# Probar formatos
codes = {}
codes["plain"] = test_curl(KEY, "API key plana (sin prefijo)")
codes["token"] = test_curl(f"Token {KEY}", "Token <key>")
codes["bearer"] = test_curl(f"Bearer {KEY}", "Bearer <key>")

# Elegir el que no sea 401
working = None
for fmt, code in codes.items():
    if code != "401":
        working = fmt
        break

if not working:
    print("\nNingún formato funcionó. Verifica que la API key sea válida y esté activa.")
    print("Obtén una nueva en: https://app.mem0.ai/dashboard/api-keys")
    sys.exit(2)

print(f"\n=== Formato que funciona: {working} ===")

# Generar probe de CAYU usando headers literal (no secret_headers)
# para evitar que CAYU reescriba el valor.
probe = REPO / "cayu-app/probe_mem0_final.py"
if working == "token":
    auth_header = f"Token {KEY}"
elif working == "bearer":
    auth_header = f"Bearer {KEY}"
else:
    auth_header = KEY

probe.write_text(f'''#!/usr/bin/env python3
import asyncio, sys
from cayu.mcp import McpServerSpec, connect_mcp_toolset

# Usamos headers literal (no secret_headers) para que CAYU no reescriba el valor.
spec = McpServerSpec(
    name="Mem0",
    connection_id="mem0",
    url="https://mcp.mem0.ai/mcp/",
    headers={{"Authorization": "{auth_header}"}},
)

async def main():
    print("Conectando a Mem0 con header literal...")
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
