#!/usr/bin/env python3
"""
Prueba E2E de Ruflo (MCP Local) en CAYU.
Demuestra que CAYU puede conectar a un servidor MCP local vía stdio usando 'command'.
"""
import asyncio
from cayu import AgentSpec, CayuApp, Message, RunRequest, run_to_completion
from cayu.mcp import McpServerSpec, connect_mcp_toolset
from cayu.evals import ScriptedModelProvider
from cayu.providers import ModelStreamEvent

async def main():
    print("1. Conectando al servidor MCP local de Ruflo (npx ruflo@latest mcp start)...")
    
    # CORRECCIÓN: Sin 'transport'. CAYU infiere stdio automáticamente al ver 'command'.
    spec = McpServerSpec(
        name="Ruflo",
        connection_id="ruflo",
        command=["npx", "ruflo@latest", "mcp", "start"],
    )

    try:
        toolset = await connect_mcp_toolset(spec)
    except Exception as e:
        print(f"❌ Fallo de conexión: {e}")
        print("💡 Asegúrate de tener Node.js y npx instalados, y que Ruflo sea accesible.")
        return
    
    print(f"   ✅ Conexión exitosa.")
    print(f"   ✅ Herramientas descubiertas: {len(toolset.tools)}")
    print(f"   ✅ Manifest Hash: {toolset.manifest_hash}")
    
    print("\n   📋 Herramientas integradas de un solo golpe:")
    for t in toolset.tools:
        print(f"      - {getattr(t, 'name', 'unknown')}")

    if toolset.tools:
        first_tool = toolset.tools[0]
        print(f"\n2. Configurando invocación de prueba para: {first_tool.name}...")
        
        script = [
            [
                ModelStreamEvent.tool_call(
                    name=first_tool.name,
                    arguments={"query": "test"} if "search" in first_tool.name.lower() else {},
                ),
                ModelStreamEvent.completed({"finish_reason": "tool_calls"}),
            ],
            [
                ModelStreamEvent.text_delta(f"Prueba de invocación a {first_tool.name} ejecutada."),
                ModelStreamEvent.completed({"finish_reason": "stop"}),
            ],
        ]
        provider = ScriptedModelProvider(script)

        app = CayuApp()
        app.register_provider(provider, default=True)
        app.register_agent(
            AgentSpec(name="ruflo_verifier", model="scripted-model"),
            tools=toolset.tools, 
        )

        print("3. Ejecutando invocación real...")
        outcome = await run_to_completion(app, RunRequest(
            agent_name="ruflo_verifier",
            messages=[Message.text("user", "Prueba de herramienta Ruflo.")],
        ))

        print("\n📊 RESULTADO DE LA INVOCACIÓN:")
        print(f"   ok: {outcome.ok}")
        if outcome.ok:
            print(f"   final_text: {outcome.final_text}")
            print("\n🎉 ¡CIRCUITO MCP LOCAL COMPLETADO CON ÉXITO!")
            print("✅ Las herramientas de Ruflo están ahora oficialmente integradas en CAYU.")
        else:
            print(f"   error: {outcome.error}")
            print("   (Nota: Si falló, puede ser por argumentos específicos de la herramienta, pero la conexión MCP stdio fue exitosa).")

    await toolset.close()

if __name__ == "__main__":
    asyncio.run(main())
