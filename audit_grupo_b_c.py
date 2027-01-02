#!/usr/bin/env python3
"""
Auditoría de Preparación para el Grupo B y C (Resto de Capacidades).
NO modifica nada. Solo verifica si los pre-requisitos existen en el sistema local 
y genera una guía de verificación E2E.
"""
import os
import subprocess
from pathlib import Path

REPO = Path.cwd()

# Grupo B y C: Resto de capacidades según el inventario
GRUPO_B_C = {
    # --- MCP y Plugins ---
    "Ruflo": {
        "type": "mcp_local",
        "check": "npx ruflo@latest --version 2>/dev/null || echo 'npx ruflo no disponible o falló'"
    },
    "Mem0": {
        "type": "mcp_remoto",
        "check": "env | grep -q MEM0_API_KEY && echo 'Variable MEM0_API_KEY configurada' || echo 'Variable de entorno no configurada'"
    },
    "OpenViking": {
        "type": "plugin_opencode",
        "check": "grep -i 'openviking' ~/.config/opencode/opencode.json 2>/dev/null || echo 'No encontrado en config global de OpenCode'"
    },
    "AgentMesh AI": {
        "type": "mcp_remoto",
        "check": "grep -i 'agentmesh' ~/.config/opencode/opencode.json 2>/dev/null || echo 'No encontrado en config global de OpenCode'"
    },
    "TencentDB Agent Memory": {
        "type": "mcp_proxy",
        "check": "grep -i 'tencent' ~/.config/opencode/opencode.json 2>/dev/null || echo 'No encontrado en config global de OpenCode'"
    },
    "Hindsight": {
        "type": "mcp_api",
        "check": "which hindsight || grep -i 'hindsight' ~/.config/opencode/opencode.json 2>/dev/null || echo 'No encontrado en PATH ni en config'"
    },
    "Memanto": {
        "type": "mcp_local",
        "check": "which memanto || grep -i 'memanto' ~/.config/opencode/opencode.json 2>/dev/null || echo 'No encontrado en PATH ni en config'"
    },
    
    # --- CLI y Harness ---
    "Coder Eval": {
        "type": "harness_cli",
        "check": "which coder-eval || echo 'Binario no encontrado en PATH'"
    },
    "AgentBench": {
        "type": "harness_cli",
        "check": "which agentbench || echo 'Binario no encontrado en PATH (Nota: identidad upstream ambigua)'"
    },
    "Forge Orchestrator": {
        "type": "cli",
        "check": "which forge || echo 'Binario no encontrado en PATH'"
    },
    "Animus Forge": {
        "type": "cli",
        "check": "which animus || echo 'Binario no encontrado en PATH'"
    },
    "Tigerless Agent Memory": {
        "type": "cli_mcp",
        "check": "which tigerless || echo 'Binario no encontrado en PATH'"
    },
    "Beads": {
        "type": "cli",
        "check": "which beads || echo 'Binario no encontrado en PATH'"
    },
    "Agent Browser": {
        "type": "cli",
        "check": "which agent-browser || which playwright || echo 'Binario no encontrado en PATH'"
    },

    # --- SDK / Python ---
    "ToolBrain": {
        "type": "sdk_python",
        "check": "python3 -c 'import toolbrain; print(\"OK\")' 2>/dev/null || echo 'Paquete Python no instalado o no importable'"
    },
    "TraceBrain": {
        "type": "sdk_python",
        "check": "python3 -c 'import tracebrain; print(\"OK\")' 2>/dev/null || echo 'Paquete Python no instalado o no importable'"
    },
    "Kallam AgentRuntime": {
        "type": "sdk_python",
        "check": "python3 -c 'import kallam; print(\"OK\")' 2>/dev/null || echo 'Paquete Python no instalado o no importable'"
    },

    # --- Infraestructura / Docker ---
    "Langfuse": {
        "type": "docker_containers",
        "check": "docker ps --filter 'name=langfuse' --format '{{.Names}}' 2>/dev/null | grep -q . && echo 'Contenedores Langfuse activos' || echo 'Contenedores no activos o Docker no disponible'"
    }
}

print("🔍 AUDITORÍA DE PREPARACIÓN: GRUPO B y C (Resto de Capacidades)")
print("=" * 75)

report = ["# 🛡️ Informe de Verificación E2E: Grupo B y C", ""]
report.append("Este informe muestra el estado real de los pre-requisitos locales para el resto de capacidades.")
report.append("Para considerar una capacidad 'integrada', debes resolver los pre-requisitos faltantes y verificar su carga en OpenCode/CAYU.\n")

for name, info in GRUPO_B_C.items():
    print(f"\n📦 {name} ({info['type']})")
    report.append(f"## {name}")
    
    # Ejecutar el check de forma segura
    result = subprocess.run(info['check'], shell=True, capture_output=True, text=True)
    output = result.stdout.strip()
    
    if "no encontrado" in output.lower() or "no disponible" in output.lower() or "no configurada" in output.lower() or result.returncode != 0:
        print(f"   ⚠️  Estado: PRE-REQUISITO FALTANTE o NO VERIFICADO")
        print(f"   🔍 Detalle: {output}")
        report.append(f"- **Estado**: ⚠️ Pre-requisito faltante o no verificado")
    else:
        print(f"   ✅ Estado: PRE-REQUISITO LOCAL PRESENTE")
        print(f"   🔍 Detalle: {output}")
        report.append(f"- **Estado**: ✅ Pre-requisito local presente")
    
    report.append(f"- **Mecanismo de integración esperado**: {info['type']}")
    report.append(f"- **Comando de verificación usado**: `{info['check']}`")
    report.append("- **Próximo paso humano**: Si está ✅, verifica que OpenCode/CAYU lo descubre. Si está ⚠️, instala el binario, paquete o corrige la configuración.")
    report.append("")

# Guardar reporte
report_path = REPO / "docs/VERIFICACION_GRUPO_B_C.md"
report_path.parent.mkdir(parents=True, exist_ok=True)
report_path.write_text("\n".join(report), encoding="utf-8")

print("\n" + "=" * 75)
print(f"✅ Auditoría completada. Revisa el informe generado en:")
print(f"   📄 {report_path.absolute()}")
print("\n📌 SIGUIENTE PASO (Tu trabajo de integración real):")
print("1. Abre el informe `docs/VERIFICACION_GRUPO_B_C.md`.")
print("2. Prioriza las que marquen '✅' para verificar su carga real en OpenCode/CAYU.")
print("3. Para las '⚠️', tu tarea es instalar el componente (ej: `pip install toolbrain`, `npm install`, o agregar al PATH).")
print("4. Una vez que una funcione E2E, actualizamos la matriz de conexión y celebramos un avance real.")
