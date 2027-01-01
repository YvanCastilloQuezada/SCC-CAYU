#!/usr/bin/env python3
import asyncio, sys
from cayu.mcp import McpServerSpec, connect_mcp_toolset

spec = McpServerSpec(
    name="Mem0",
    connection_id="mem0",
    url="https://mcp.mem0.ai/mcp/",
    headers={
        "Authorization": "Token m0-1YgURg5UhPZ6IYyr8vzsEdWRiK1iYGXybdUFALXV",
        "Accept": "application/json, text/event-stream",
    },
)

async def main():
    print("Conectando a Mem0 con header Accept...")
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
    await toolset.close()

asyncio.run(main())
