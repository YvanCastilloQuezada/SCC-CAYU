#!/usr/bin/env python3
"""
Verifica si una clave API de Mem0 es válida usando curl directo.
Uso:
    export MEM0_API_KEY="m0-tu-clave-nueva"
    python3 verify_mem0_key.py
"""
import os, sys, subprocess

KEY = os.environ.get("MEM0_API_KEY", "").strip()
if not KEY:
    print("ERROR: MEM0_API_KEY no está exportada.")
    sys.exit(1)

if not KEY.startswith("m0-"):
    print(f"ADVERTENCIA: la clave no empieza con 'm0-': {KEY[:10]}...")

URL = "https://mcp.mem0.ai/mcp/"

# Probar con Token <key> (formato oficial)
cmd = [
    "curl", "-s", "-w", "\nHTTP_CODE:%{http_code}",
    "-X", "POST", URL,
    "-H", f"Authorization: Token {KEY}",
    "-H", "Content-Type: application/json",
    "-d", '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}'
]
result = subprocess.run(cmd, capture_output=True, text=True)
print("Respuesta del servidor:")
print(result.stdout[:500])
print("\nHTTP Code:", result.stdout.split("HTTP_CODE:")[-1].strip() if "HTTP_CODE:" in result.stdout else "desconocido")

if "401" in result.stdout:
    print("\n>>> La clave sigue siendo rechazada (401).")
    print(">>> Verifica en https://app.mem0.ai/dashboard/api-keys que la clave existe y está activa.")
elif "200" in result.stdout:
    print("\n>>> Clave VÁLIDA. El servidor Mem0 aceptó la autenticación.")
else:
    print("\n>>> Respuesta inesperada. Revisa el cuerpo de la respuesta arriba.")
