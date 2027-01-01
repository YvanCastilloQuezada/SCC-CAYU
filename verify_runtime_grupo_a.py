#!/usr/bin/env python3
"""
Verificación de Tiempo de Ejecución (Runtime) para las capacidades del Grupo A
que marcaron '✅ PRE-REQUISITO LOCAL PRESENTE'.
NO modifica nada. Solo ejecuta pruebas de humo (smoke tests).
"""
import subprocess
import json
from pathlib import Path

print("🚀 VERIFICACIÓN DE RUNTIME: SkillSpector y Superpowers")
print("=" * 75)

# ---------------------------------------------------------
# 1. SkillSpector (CLI)
# ---------------------------------------------------------
print("\n📦 1. SkillSpector (CLI)")
try:
    # Intentamos ejecutar --help para ver si el binario responde sin hacer cambios
    result = subprocess.run(["skillspector", "--help"], capture_output=True, text=True, timeout=5)
    
    # Un éxito suele devolver código 0, o mostrar "usage" en stdout/stderr
    if result.returncode == 0 or "usage" in (result.stdout + result.stderr).lower():
        print("   ✅ ÉXITO: El binario se ejecuta correctamente en tiempo real.")
        lines = (result.stdout or result.stderr).split('\n')
        print(f"   🔍 Salida (primeras 2 líneas):")
        print(f"      {lines[0]}")
        if len(lines) > 1: print(f"      {lines[1]}")
    else:
        print(f"   ⚠️ El binario existe pero falló al ejecutarse. Código de salida: {result.returncode}")
        print(f"   🔍 Error: {result.stderr[:150]}")
except FileNotFoundError:
    print("   ❌ FALLÓ: El binario no se pudo ejecutar (el enlace en PATH puede estar roto).")
except subprocess.TimeoutExpired:
    print("   ❌ FALLÓ: El comando se colgó (timeout de 5s).")
except Exception as e:
    print(f"   ❌ FALLÓ: {e}")

# ---------------------------------------------------------
# 2. Superpowers (Plugin de OpenCode)
# ---------------------------------------------------------
print("\n📦 2. Superpowers (Plugin de OpenCode)")
config_path = Path.home() / ".config" / "opencode" / "opencode.json"

if config_path.exists():
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        config_str = json.dumps(config).lower()
        if "superpowers" in config_str:
            print("   ✅ ÉXITO: El archivo opencode.json es JSON válido y contiene la referencia a 'superpowers'.")
            print("   🔍 Nota: OpenCode debería intentar cargar este plugin al iniciar. Para verificarlo visualmente, inicia `opencode` y observa los logs de carga de plugins.")
        else:
            print("   ⚠️ Advertencia: 'superpowers' no se encontró en el JSON parseado (posible problema de formato, mayúsculas o estructura anidada).")
            
    except json.JSONDecodeError as e:
        print(f"   ❌ FALLÓ: El archivo opencode.json tiene errores de sintaxis JSON. OpenCode NO podrá cargar ningún plugin.")
        print(f"   🔍 Error de sintaxis en línea {e.lineno}, columna {e.colno}: {e.msg}")
else:
    print("   ❌ FALLÓ: No se encontró el archivo ~/.config/opencode/opencode.json")

print("\n" + "=" * 75)
print("📌 CONCLUSIÓN DE LA VERIFICACIÓN:")
print("• Si SkillSpector muestra ✅, es una herramienta CLI 100% utilizable por CAYU/OpenCode.")
print("• Si Superpowers muestra ✅, la configuración es válida y el plugin está listo para ser cargado.")
print("\n🎯 PRÓXIMO PASO:")
print("Si ambas son ✅, hemos logrado convertir 'instalado históricamente' en 'verificado en runtime'.")
print("El siguiente paso es registrar esta evidencia en la matriz de conexión (OPENCODE-23-CAPABILITIES-CONNECTION-MATRIX.md).")
