#!/usr/bin/env python3
"""
Auditoría de Preparación para el Grupo A (Integración Parcial).
NO modifica nada. Solo verifica si los pre-requisitos existen en el sistema local
y genera una guía de verificación E2E.
"""
import os
import subprocess
from pathlib import Path

REPO = Path.cwd()

# Grupo A: Capacidades con evidencia local parcial según el inventario
GRUPO_A = {
    "Claude-mem": {
        "type": "mcp_local",
        "check": "curl -s -m 2 http://localhost:37700/health || echo 'Puerto 37700 no responde o servicio apagado'"
    },
    "Superpowers": {
        "type": "plugin_opencode",
        "check": "grep -r 'superpowers' ~/.config/opencode/ 2>/dev/null || echo 'No encontrado en config global de OpenCode'"
    },
    "SkillSpector": {
        "type": "cli",
        "check": "which skillspector || echo 'Binario no encontrado en PATH'"
    },
    "AgentShield": {
        "type": "cli_mcp",
        "check": "which agentshield || echo 'Binario no encontrado en PATH'"
    },
    "ECC": {
        "type": "plugin_harness",
        "check": "ls -la .git/modules/ 2>/dev/null | grep -i ecc || echo 'Submódulo ECC no encontrado en el repo'"
    }
}

print("🔍 AUDITORÍA DE PREPARACIÓN: GRUPO A (Integración Parcial)")
print("=" * 75)

report = ["# 🛡️ Informe de Verificación E2E: Grupo A", ""]
report.append("Este informe muestra el estado real de los pre-requisitos locales.")
report.append("Para considerar una capacidad 'integrada', debes ejecutar el comando de prueba y obtener un resultado exitoso.\n")

for name, info in GRUPO_A.items():
    print(f"\n📦 {name} ({info['type']})")
    report.append(f"## {name}")
    
    # Ejecutar el check de forma segura
    result = subprocess.run(info['check'], shell=True, capture_output=True, text=True)
    output = result.stdout.strip()
    
    if "no encontrado" in output.lower() or "no responde" in output.lower() or result.returncode != 0:
        print(f"   ⚠️  Estado: PRE-REQUISITO FALTANTE o NO VERIFICADO")
        print(f"   🔍 Detalle: {output}")
        report.append(f"- **Estado**: ⚠️ Pre-requisito faltante o no verificado")
    else:
        print(f"   ✅ Estado: PRE-REQUISITO LOCAL PRESENTE")
        print(f"   🔍 Detalle: {output}")
        report.append(f"- **Estado**: ✅ Pre-requisito local presente")
    
    report.append(f"- **Mecanismo de integración**: {info['type']}")
    report.append(f"- **Comando de verificación usado**: `{info['check']}`")
    report.append("- **Próximo paso humano**: Iniciar OpenCode/CAYU y verificar que la herramienta aparece en el listado de capacidades disponibles.")
    report.append("")

# Guardar reporte
report_path = REPO / "docs/VERIFICACION_GRUPO_A.md"
report_path.parent.mkdir(parents=True, exist_ok=True)
report_path.write_text("\n".join(report), encoding="utf-8")

print("\n" + "=" * 75)
print(f"✅ Auditoría completada. Revisa el informe generado en:")
print(f"   📄 {report_path.absolute()}")
print("\n📌 SIGUIENTE PASO (Tu trabajo de integración real):")
print("1. Abre el informe `docs/VERIFICACION_GRUPO_A.md`.")
print("2. Para cada capacidad con '✅', inicia OpenCode o CAYU y verifica que la herramienta se carga.")
print("3. Para cada capacidad con '⚠️', tu tarea es instalar el binario, corregir el PATH o activar el servicio.")
print("4. Una vez que una funcione E2E, actualizamos la matriz de conexión y pasamos a verificar la siguiente.")
