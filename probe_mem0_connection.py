#!/usr/bin/env python3
"""
Prueba de conexión MCP a Mem0 usando CAYU 0.28.0.
NO registra agentes. NO modifica CAYU. Solo intenta conectar y reporta.
Uso:
    cd /home/arki/SCC-CAYU/cayu-app
    uv run --no-sync python ../probe_mem0_connection.py
"""
import asyncio, sys

try:
    from cayu.mcp import McpServerSpec, connect_mcp_toolset
except Exception as e:
    print(f"ERROR importando CAYU MCP: {e}")
    sys.exit(1)

spec = McpServerSpec(
    name="Mem0",
    connection_id="mem0",
    transport="http",
    url="https://mcp.mem0.ai/mcp",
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
