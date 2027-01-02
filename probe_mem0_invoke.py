import os
#!/usr/bin/env python3
"""
Prueba de invocación real de una herramienta Mem0 desde un agente CAYU.
Usa ScriptedModelProvider (cayu.evals) para forzar la llamada a
mcp__Mem0__add_memory sin depender de un modelo real.
Uso:
    cd /home/arki/SCC-CAYU/cayu-app
    uv run --no-sync python ../probe_mem0_invoke.py
"""
import asyncio, sys
from cayu import AgentSpec, CayuApp, Message, RunRequest, run_to_completion
from cayu.mcp import McpServerSpec, connect_mcp_toolset
from cayu.evals import ScriptedModelProvider
from cayu.providers import ModelStreamEvent

KEY = os.environ.get("MEM0_API_KEY", "").strip()
if not KEY:
    raise RuntimeError("MEM0_API_KEY no está configurada")

spec = McpServerSpec(
    name="Mem0",
    connection_id="mem0",
    url="https://mcp.mem0.ai/mcp/",
    headers={
        "Authorization": f"Token {KEY}",
        "Accept": "application/json, text/event-stream",
    },
)

async def main():
    print("1. Conectando MCP Mem0...")
    toolset = await connect_mcp_toolset(spec)
    tools = toolset.tools
    print(f"   tools={len(tools)} manifest_hash={toolset.manifest_hash}")

    add_tool = next((t for t in tools if "add_memory" in getattr(t, "name", "")), None)
    if not add_tool:
        print("ERROR: no se encontró add_memory en el toolset")
        await toolset.close()
        sys.exit(1)
    print(f"   herramienta objetivo: {add_tool.name}")

    print("2. Construyendo ScriptedModelProvider...")
    script = [
        [
            ModelStreamEvent.tool_call(
                name=add_tool.name,
                arguments={"messages": [{"role": "user", "content": "test from CAYU probe"}]},
            ),
            ModelStreamEvent.completed({"finish_reason": "tool_calls"}),
        ],
        [
            ModelStreamEvent.text_delta("Memoria añadida."),
            ModelStreamEvent.completed({"finish_reason": "stop"}),
        ],
    ]
    provider = ScriptedModelProvider(script)

    app = CayuApp()
    app.register_provider(provider, default=True)

    # CORRECCIÓN: tools va en register_agent, NO en AgentSpec
    app.register_agent(
        AgentSpec(name="mem0_probe", model="scripted-model"),
        tools=tools,
    )

    print("3. Ejecutando agente...")
    outcome = await run_to_completion(app, RunRequest(
        agent_name="mem0_probe",
        messages=[Message.text("user", "Añade una memoria de prueba.")],
    ))

    print(f"   ok={outcome.ok} status={outcome.status}")
    if outcome.ok:
        print(f"   final_text={outcome.final_text}")
    else:
        print(f"   error={outcome.error}")

    await toolset.close()

asyncio.run(main())
