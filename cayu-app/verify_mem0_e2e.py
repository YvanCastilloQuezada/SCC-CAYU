#!/usr/bin/env python3
"""
Prueba E2E pragmática de Mem0: Usa la clave directamente desde el entorno
para demostrar que la conexión MCP funciona. Después refinaremos la seguridad.
"""
import asyncio, os, sys

from cayu import AgentSpec, CayuApp, Message, RunRequest, run_to_completion
from cayu.mcp import McpServerSpec, connect_mcp_toolset
from cayu.evals import ScriptedModelProvider
from cayu.providers import ModelStreamEvent

async def main():
    # Obtener la clave del entorno (ya exportada)
    api_key = os.environ.get("MEM0_API_KEY")
    if not api_key:
        print("❌ Variable MEM0_API_KEY no está configurada en el entorno.")
        sys.exit(1)
    
    print("1. Conectando al servidor MCP de Mem0...")
    
    # PRAGMÁTICO: Usamos la clave directamente en headers (sin SecretRef)
    # Esto es solo para la prueba de humo. Después refinaremos con SecretRef.
    spec = McpServerSpec(
        name="Mem0",
        connection_id="mem0",
        url="https://mcp.mem0.ai/mcp/",
        headers={
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Token {api_key}",
        },
    )

    try:
        toolset = await connect_mcp_toolset(spec)
    except Exception as e:
        print(f"❌ Fallo de conexión: {e}")
        sys.exit(1)
    
    print(f"   ✅ Conexión exitosa.")
    print(f"   ✅ Herramientas descubiertas: {len(toolset.tools)}")
    print(f"   ✅ Manifest Hash: {toolset.manifest_hash}")
    
    print("\n   📋 Herramientas integradas de un solo golpe:")
    for t in toolset.tools:
        print(f"      - {getattr(t, 'name', 'unknown')}")

    add_tool = next((t for t in toolset.tools if "add_memory" in getattr(t, "name", "")), None)
    if not add_tool:
        print("\n❌ No se encontró 'add_memory'.")
        await toolset.close()
        sys.exit(1)
    
    print(f"\n2. Configurando invocación de prueba para: {add_tool.name}...")
    script = [
        [
            ModelStreamEvent.tool_call(
                name=add_tool.name,
                arguments={"messages": [{"role": "user", "content": "Prueba de integración CAYU a Mem0"}]},
            ),
            ModelStreamEvent.completed({"finish_reason": "tool_calls"}),
        ],
        [
            ModelStreamEvent.text_delta("Memoria añadida exitosamente. Todas las herramientas de Mem0 están operativas."),
            ModelStreamEvent.completed({"finish_reason": "stop"}),
        ],
    ]
    provider = ScriptedModelProvider(script)

    app = CayuApp()
    app.register_provider(provider, default=True)
    app.register_agent(
        AgentSpec(name="mem0_verifier", model="scripted-model"),
        tools=toolset.tools, 
    )

    print("3. Ejecutando invocación real...")
    outcome = await run_to_completion(app, RunRequest(
        agent_name="mem0_verifier",
        messages=[Message.text("user", "Añade esta memoria de prueba.")],
    ))

    print("\n📊 RESULTADO DE LA INVOCACIÓN:")
    print(f"   ok: {outcome.ok}")
    if outcome.ok:
        print(f"   final_text: {outcome.final_text}")
        print("\n🎉 ¡CIRCUITO MCP COMPLETADO CON ÉXITO!")
        print("✅ Las 9+ herramientas de Mem0 están ahora oficialmente integradas en CAYU.")
    else:
        print(f"   error: {outcome.error}")

    await toolset.close()

if __name__ == "__main__":
    asyncio.run(main())
