#!/usr/bin/env python3
"""
Verificación E2E del Lote 2: AgentShield, Beads, Memanto, Hindsight.
Aplica los patrones probados (CLI smoke test o verificación de config MCP).
NO modifica nada. Solo verifica si el binario o la URL/config responden.
"""
import subprocess
import sys
from pathlib import Path

print("🚀 VERIFICACIÓN E2E: LOTE 2 (AgentShield, Beads, Memanto, Hindsight)")
print("=" * 80)

tools_to_check = [
    {
        "name": "AgentShield",
        "type": "CLI / MCP Local",
        "primary_cmd": ["agentshield", "--version"],
        "fallback_cmd": "which agentshield",
        "hint": "Instalar el binario de AgentShield y asegurar que esté en el PATH."
    },
    {
        "name": "Beads",
        "type": "CLI",
        "primary_cmd": ["beads", "--version"],
        "fallback_cmd": "which beads",
        "hint": "Instalar el binario de Beads y asegurar que esté en el PATH."
    },
    {
        "name": "Memanto",
        "type": "MCP Local / CLI",
        "primary_cmd": ["memanto", "--help"],
        "fallback_cmd": "which memanto || grep -i 'memanto' ~/.config/opencode/opencode.json",
        "hint": "Instalar Memanto (ej. npm/pip) o verificar su entrada en opencode.json."
    },
    {
        "name": "Hindsight",
        "type": "MCP Remoto / API",
        "primary_cmd": ["hindsight", "--version"],
        "fallback_cmd": "grep -i 'hindsight' ~/.config/opencode/opencode.json",
        "hint": "Configurar la URL del servidor MCP de Hindsight en opencode.json o instalar su CLI."
    }
]

results = {"ready": [], "missing": []}

for tool in tools_to_check:
    print(f"\n📦 {tool['name']} ({tool['type']})")
    
    # 1. Intentar ejecutar el comando principal (smoke test)
    try:
        result = subprocess.run(tool["primary_cmd"], capture_output=True, text=True, timeout=5)
        if result.returncode == 0 or "usage" in (result.stdout + result.stderr).lower() or "version" in (result.stdout + result.stderr).lower():
            print(f"   ✅ ÉXITO: El comando responde correctamente.")
            print(f"   🔍 Salida: {(result.stdout or result.stderr).split(chr(10))[0].strip()}")
            results["ready"].append(tool["name"])
            continue
    except FileNotFoundError:
        pass # Esperado si no está en PATH, pasamos al fallback
    except subprocess.TimeoutExpired:
        print(f"   ⚠️ TIMEOUT: El comando se colgó (>5s).")
        results["missing"].append(tool["name"])
        continue
    except Exception as e:
        print(f"   ⚠️ ERROR INESPERADO: {e}")
        results["missing"].append(tool["name"])
        continue

    # 2. Si falla, ejecutar el comando de respaldo para dar contexto
    try:
        fallback_result = subprocess.run(tool["fallback_cmd"], shell=True, capture_output=True, text=True, timeout=5)
        output = fallback_result.stdout.strip()
        if output and "no encontrado" not in output.lower():
            print(f"   ⚠️ PARCIAL: El binario no respondió, pero se encontró rastro:")
            print(f"   🔍 Detalle: {output}")
            print(f"   💡 ACCIÓN: {tool['hint']}")
        else:
            print(f"   ❌ FALTANTE: No se encontró el binario ni la configuración.")
            print(f"   💡 ACCIÓN: {tool['hint']}")
        results["missing"].append(tool["name"])
    except Exception as e:
        print(f"   ❌ FALTANTE: Error al verificar respaldo: {e}")
        results["missing"].append(tool["name"])

print("\n" + "=" * 80)
print("📊 RESUMEN DEL LOTE 2:")
print(f"   ✅ Listos para integración E2E con CAYU: {len(results['ready'])} ({', '.join(results['ready']) if results['ready'] else 'Ninguno'})")
print(f"   ⚠️ Requieren instalación/configuración previa: {len(results['missing'])} ({', '.join(results['missing']) if results['missing'] else 'Ninguno'})")

if results['ready']:
    print("\n🎯 PRÓXIMO PASO INMEDIATO:")
    print("Para las herramientas '✅', podemos generar ahora mismo el script de conexión CAYU (McpServerSpec o Tool nativa).")
else:
    print("\n🎯 PRÓXIMO PASO INMEDIATO:")
    print("Instala los componentes faltantes (ej. 'npm install -g <paquete>' o 'pip install <paquete>') y vuelve a ejecutar este script.")
