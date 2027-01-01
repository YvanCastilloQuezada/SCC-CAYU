#!/usr/bin/env python3
import asyncio, sys
from cayu.mcp import McpServerSpec, connect_mcp_toolset

async def main():
    spec = McpServerSpec(name="Mem0", connection_id="mem0", url="https://mcp.mem0.ai/mcp/")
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

if __name__ == "__main__":
    asyncio.run(main())
