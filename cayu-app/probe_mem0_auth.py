#!/usr/bin/env python3
import asyncio, sys
from cayu.mcp import HttpMcpClient, McpServerSpec, connect_mcp_toolset
from cayu.vaults import LocalEnvVault, SecretRef

async def main():
    vault = LocalEnvVault({"mem0_api_key": "MEM0_API_KEY"})
    spec = McpServerSpec(
        name="Mem0", connection_id="mem0", url="https://mcp.mem0.ai/mcp/",
        secret_headers={"Authorization": SecretRef(name="mem0_api_key")},
    )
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

if __name__ == "__main__":
    asyncio.run(main())
