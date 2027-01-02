#!/usr/bin/env python3
"""
CAYU Core Auto-Sync & Health Validator
Objetivo: Mantener el repositorio principal de SCC-CAYU actualizado, con dependencias frescas y validado.
"""
import os
import subprocess
from pathlib import Path
from datetime import datetime

LOG_FILE = Path.home() / "SCC-CAYU" / "docs" / "daily_update_log.md"
CAYU_DIR = Path.home() / "SCC-CAYU"
CAYU_APP_DIR = CAYU_DIR / "cayu-app"
TARGET_BRANCH = os.environ.get("CAYU_TARGET_BRANCH", "feat/p1-p10-world-class-foundation")

def log_action(message):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"- **[{timestamp}]** [CORE] {message}\n")

def run_command(cmd, cwd=None):
    try:
        result = subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True)
        return True, result.stdout.strip()
    except subprocess.CalledProcessError as e:
        return False, e.stderr.strip()

def main():
    print("🔄 Iniciando CAYU Core Auto-Sync & Health Validator...")
    log_action("🔄 Inicio de sincronización y validación del core SCC-CAYU.")
    
    os.chdir(CAYU_DIR)
    
    # 1. Verificar estado del árbol de trabajo
    success, status = run_command(["git", "status", "--porcelain"])
    if not success:
        log_action("❌ Error verificando estado de git.")
        return
        
    if status.strip():
        print("   ⚠️ Árbol de trabajo sucio. Omitiendo pull automático para no sobrescribir cambios locales.")
        log_action("⚠️ Árbol de trabajo sucio. Pull automático omitido por seguridad.")
    else:
        print("   ✅ Árbol de trabajo limpio. Sincronizando con remoto...")
        # 2. Fetch y Rebase
        success, out = run_command(["git", "fetch", "origin"])
        if success:
            success, out = run_command(["git", "pull", "--rebase", "origin", TARGET_BRANCH])
            if success:
                print("   ✅ Core actualizado con éxito desde el remoto.")
                log_action(f"✅ Core actualizado con éxito desde {TARGET_BRANCH}.")
            else:
                print(f"   ⚠️ Conflicto o error en rebase: {out}")
                log_action(f"⚠️ Fallo en pull --rebase: {out}")
                run_command(["git", "rebase", "--abort"]) # Seguridad: abortar si falla
        else:
            log_action(f"❌ Error en git fetch: {out}")

    # 3. Actualizar dependencias del core con uv
    print("   ⚙️ Actualizando dependencias del core con uv...")
    success, out = run_command(["uv", "pip", "install", "--upgrade", "-e", "."], cwd=str(CAYU_APP_DIR))
    if success:
        print("   ✅ Dependencias del core actualizadas.")
        log_action("✅ Dependencias del core actualizadas con uv.")
    else:
        print(f"   ⚠️ Aviso en actualización de dependencias: {out}")
        log_action(f"⚠️ Aviso en actualización de dependencias: {out}")

    # 4. Validación de Salud Básica (Health Check)
    print("   🩺 Ejecutando validación de salud básica...")
    # Ejemplo: verificar que los módulos principales de cayu-app se puedan importar o que la sintaxis sea válida
    success, out = run_command(["python3", "-m", "py_compile", "cayu-app/main.py"]) # Ajusta a un archivo real de tu core
    if success:
        print("   ✅ Validación de salud del core: APROBADA.")
        log_action("✅ Validación de salud del core: APROBADA (sintaxis OK).")
    else:
        print(f"   ❌ Validación de salud fallida: {out}")
        log_action(f"❌ Validación de salud fallida: {out}")

    print("\n🎉 Sincronización del Core completada. Revisa docs/daily_update_log.md.")

if __name__ == "__main__":
    main()
